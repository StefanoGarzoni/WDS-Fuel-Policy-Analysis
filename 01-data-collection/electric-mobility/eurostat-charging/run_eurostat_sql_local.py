#!/usr/bin/env python3
"""Disposable SQL Server 2022: exact two-pass census, views, reconciliation, rollback."""
import argparse,csv,datetime as dt,decimal,hashlib,json,os,secrets,subprocess,time
from pathlib import Path
from normalize_eurostat import SID,RAW,CODES,FIELDS,ARCHIVE,require,digest,sha,normalize,write_json,read_original
D=decimal.Decimal
DDL={'001_provenance.sql':'d8f7917a8c18a14b456273b6415e251076daae023ea291641eed1089be7f64e7','042_eurostat_charging.sql':'7c0c0f762ac79cc12c92749f01680f491692f38f59c5801092a4e6a85cefbbc4'}
MOTUS_GIT_BLOB='cc9d3222c3c82a01c5e5c75fff48689eb4473b23'
URL='https://ec.europa.eu/eurostat/databrowser/product/page/road_if_rchev'
TABLE='wds.eurostat_charging_observations'
PROV=['source_id','snapshot_sha256','raw_file_path','retrieved_at','published_at']
TYPES={'source_id':'varchar(64)','source_snapshot_sha256':'char(64)','dataset_code':'varchar(32)','flat_index':'int','frequency':'varchar(8)','dimension_code':'varchar(16)','member_code':'varchar(64)','geo':'varchar(32)','observation_year':'int','unit':'varchar(16)','original_value':'varchar(64)','source_flag':'varchar(16)','cell_state':'varchar(32)','value':'decimal(38,12)','snapshot_sha256':'char(64)','raw_file_path':'nvarchar(500)','retrieved_at':'datetime2(0)','published_at':'datetime2(0)'}
def cmd(*args,env=None):
 r=subprocess.run(args,capture_output=True,text=True,encoding='utf8',errors='replace',env=env);require(r.returncode==0,' '.join(args[:2])+': '+r.stderr);return r.stdout.strip()
def typed(r,fields):
 out=[]
 for k in fields:
  v=r[k];t=TYPES[k]
  if t=='int':v=int(v)
  elif t.startswith('decimal'):v=D(v) if v!='' else None
  elif t.startswith('datetime'):v=dt.datetime.fromisoformat(v) if v else None
  elif 'char' in t:
   require(len(v.encode('utf-16le'))//2<=int(t.split('(')[1][:-1]) if t.startswith('n') else len(v.encode('ascii'))<=int(t.split('(')[1][:-1]),'width '+k)
  out.append(v)
 return tuple(out)
def load(c,conn,table,fields,keys,rows):
 columns=','.join('['+k+']' for k in fields);keyidx=[fields.index(k) for k in keys];rows=[typed(r,fields) for r in rows];expected={tuple(r[i] for i in keyidx):r for r in rows};require(len(expected)==len(rows),'duplicate key')
 schema=','.join(f'[{k}] {TYPES[k]} \'$.{k}\'' for k in fields);join=' AND '.join(f't.[{k}]=s.[{k}]' for k in keys);counts=[]
 for passno in (1,2):
  before=c.execute('SELECT COUNT_BIG(*) FROM '+table).fetchone()[0]
  for j in range(0,len(rows),300):
   values=[dict(zip(fields,r)) for r in rows[j:j+300]]
   q=f'INSERT INTO {table} ({columns}) SELECT {",".join("s.["+k+"]" for k in fields)} FROM OPENJSON(CAST(? AS nvarchar(max))) WITH ({schema}) s WHERE NOT EXISTS(SELECT 1 FROM {table} t WHERE {join})'
   c.execute(q,json.dumps(values,default=str,ensure_ascii=False))
  got={tuple(r[i] for i in keyidx):tuple(r) for r in c.execute('SELECT '+columns+' FROM '+table)};require(got==expected,'exact SQL field readback '+table);added=len(got)-before;require(added==(len(rows) if passno==1 else 0),'idempotency');counts.append(added);conn.commit()
 print('SQL_LOAD_PASS',table,counts,flush=True);return {'first_load':counts[0],'second_load':counts[1],'exact_all_fields_verified_twice':True}
def main():
 p=argparse.ArgumentParser();p.add_argument('--archive',type=Path,required=True);p.add_argument('--schema',type=Path,required=True);p.add_argument('--motus-evidence',type=Path,required=True);p.add_argument('--root',type=Path,default=Path(__file__).resolve().parent);p.add_argument('--preflight-only',action='store_true');a=p.parse_args();root=a.root;pr=root/'processed';freeze=json.loads((pr/'sql_candidate_manifest.json').read_bytes());require(freeze['archive_sha256']==ARCHIVE,'freeze archive');require(all(digest(root/n)==h for n,h in freeze['files'].items()),'candidate byte hash mismatch');require(digest(a.archive)==ARCHIVE,'archive hash mismatch')
 # Independently replay originals in a temporary folder; compare bytes without mutating candidate.
 import tempfile
 with tempfile.TemporaryDirectory() as td:
  t=Path(td);(t/'raw').mkdir();m=read_original(a.archive,t);normalize(t)
  for n in ('eurostat_charging_all.csv','source_quality.json','reconciliation.json'):
   require(digest(t/'processed'/n)==freeze['files']['processed/'+n],'independent replay '+n)
 with (pr/'eurostat_charging_all.csv').open(encoding='utf8',newline='') as f:rows=list(csv.DictReader(f))
 snaps=[]
 for rec in m['records']:
  if rec['path'] not in [f'raw/{n}.json' for n in CODES]:continue
  utc=dt.datetime.fromisoformat(rec['retrieved_utc']).astimezone(dt.timezone.utc).replace(tzinfo=None,microsecond=0).isoformat()
  snaps.append(dict(zip(PROV,[SID,rec['sha256'],'01-data-collection/electric-mobility/eurostat-charging/'+rec['path'],utc,''])))
 require(len(snaps)==2 and len(rows)==4270 and {x['source_snapshot_sha256'] for x in rows}=={x['snapshot_sha256'] for x in snaps},'snapshot census');require(all(x['source_id']==SID for x in rows),'source identity')
 for r in rows:typed(r,FIELDS)
 ddl=[a.schema/n for n in DDL];require(all(sha(x.read_bytes().replace(b'\r\n',b'\n'))==DDL[x.name] for x in ddl),'DDL hash mismatch')
 b=a.motus_evidence.read_bytes().replace(b'\r\n',b'\n');require(hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==MOTUS_GIT_BLOB,'Motus certified evidence blob mismatch');motus=json.loads(b);reference={r['year']:r for r in motus['annual_comparison']};require(set(reference)==set(range(2020,2026)),'reference years')
 expected_checks={(r['rule'],r['geo'],r['year'],D(r['reported']),D(r['calculated'])) for r in json.loads((pr/'reconciliation.json').read_bytes())};require(len(expected_checks)==479,'comparison count');expected_view={(r['dataset_code'],r['geo'],int(r['observation_year']),D(r['value']),r['source_flag'],int(r['flat_index']),r['source_snapshot_sha256']) for r in rows if r['cell_state']=='numeric' and r['unit']=='NR' and (r['dataset_code'],r['member_code']) in ((CODES[0],'RCHRG_PNT'),(CODES[1],'TOTAL'))};require(len(expected_view)==316,'view census')
 italy={y:v for code,g,y,v,flag,i,h in expected_view if code==CODES[0] and g=='IT'};require(italy=={2024:D(51347),2025:D(66501)},'Italy census');print('EUROSTAT_PREFLIGHT_PASS',len(snaps),len(rows),len(expected_view),len(expected_checks),flush=True)
 if a.preflight_only:return
 import pyodbc
 require('ODBC Driver 18 for SQL Server' in pyodbc.drivers(),'ODBC 18 missing');require(cmd('docker','info','--format','{{.OSType}}')=='linux','Docker Linux required');name='wds-eurostat-'+secrets.token_hex(5);pwd='Wds!Eurostat9'+secrets.token_urlsafe(22);env=os.environ.copy();env['MSSQL_SA_PASSWORD']=pwd;image='mcr.microsoft.com/mssql/server:2022-latest';admin=conn=None;started=False
 try:
  cmd('docker','run','--rm','-d','--name',name,'-p','127.0.0.1::1433','-e','ACCEPT_EULA=Y','-e','MSSQL_PID=Developer','-e','MSSQL_SA_PASSWORD',image,env=env);started=True;port=cmd('docker','port',name,'1433/tcp').splitlines()[0].rsplit(':',1)[1]
  def connect(db,auto):return pyodbc.connect(f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};DATABASE={db};UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes',timeout=4,autocommit=auto)
  for _ in range(90):
   try:admin=connect('master',True);break
   except pyodbc.Error:time.sleep(2)
  require(admin is not None,'SQL startup timeout');major,version,edition=admin.cursor().execute("SELECT CONVERT(int,SERVERPROPERTY('ProductMajorVersion')),CONVERT(nvarchar(100),SERVERPROPERTY('ProductVersion')),CONVERT(nvarchar(100),SERVERPROPERTY('Edition'))").fetchone();require(major==16 and 'Developer' in edition,'SQL Server version');admin.cursor().execute('CREATE DATABASE WDS_EUROSTAT_TEST');admin.close();admin=None;conn=connect('WDS_EUROSTAT_TEST',False);c=conn.cursor();c.execute('SET XACT_ABORT ON');c.execute('SET NOCOUNT ON')
  for path in ddl:
   for batch in path.read_text(encoding='utf8').split('\nGO\n'):
    if batch.strip():c.execute(batch)
  c.execute('INSERT INTO wds.data_sources(source_id,category,dataset_slug,official_url) VALUES (?,?,?,?)',SID,'electric-mobility','eurostat-charging',URL);conn.commit()
  proof={'wds.source_snapshots':load(c,conn,'wds.source_snapshots',PROV,['source_id','snapshot_sha256'],snaps),TABLE:load(c,conn,TABLE,FIELDS,['source_id','source_snapshot_sha256','dataset_code','flat_index'],rows)}
  got={tuple(r) for r in c.execute('SELECT dataset_code,geo,observation_year,value,source_flag,flat_index,source_snapshot_sha256 FROM wds.v_eurostat_charging_annual_points')};require(got==expected_view,'SQL view exact equality');require(c.execute('SELECT COUNT(*) FROM wds.v_eurostat_charging_annual_points WHERE observation_date<>DATEFROMPARTS(observation_year,12,31)').fetchone()[0]==0,'reference date')
  checks=set()
  for target,parts in [('TOTAL',['AC','DC']),('AC',['AC_KW_LT7P4','AC_KW_LE7P4-LE22','AC_KW_GT22']),('DC',['DC_KW_LT50','DC_KW_LE50-LT150','DC_KW_LE150-LT350','DC_KW_GE350'])]:
   placeholders=','.join('?' for _ in parts)
   q=f"SELECT a.geo,a.observation_year,a.value,SUM(b.value) FROM {TABLE} a JOIN {TABLE} b ON a.source_id=b.source_id AND a.source_snapshot_sha256=b.source_snapshot_sha256 AND a.dataset_code=b.dataset_code AND a.geo=b.geo AND a.observation_year=b.observation_year AND a.unit=b.unit WHERE a.dataset_code='road_if_rchevpow' AND a.member_code=? AND a.value IS NOT NULL AND b.member_code IN ({placeholders}) AND b.value IS NOT NULL GROUP BY a.geo,a.observation_year,a.value HAVING COUNT(*)=?"
   checks|={(target,*tuple(r)) for r in c.execute(q,target,*parts,len(parts))}
  checks|={('cross_table_total',*tuple(r)) for r in c.execute("SELECT a.geo,a.observation_year,a.value,b.value FROM wds.v_eurostat_charging_annual_points a JOIN wds.v_eurostat_charging_annual_points b ON a.geo=b.geo AND a.observation_year=b.observation_year WHERE a.dataset_code='road_if_rchev' AND b.dataset_code='road_if_rchevpow'")};require(checks==expected_checks,'SQL reconciliation equality')
  c.execute('CREATE TABLE #external(year int PRIMARY KEY,motus_installed bigint,eafo_afir_points bigint,ember_bev_registrations bigint)');c.executemany('INSERT INTO #external VALUES (?,?,?,?)',[(y,r['motus_installed'],r['eafo_afir_points'],r['ember_bev_registrations']) for y,r in reference.items()]);pairs={tuple(r) for r in c.execute("SELECT e.year,v.value,e.motus_installed,e.eafo_afir_points,e.ember_bev_registrations FROM #external e JOIN wds.v_eurostat_charging_annual_points v ON e.year=v.observation_year WHERE v.dataset_code='road_if_rchev' AND v.geo='IT'")};require(pairs=={(y,v,reference[y]['motus_installed'],reference[y]['eafo_afir_points'],reference[y]['ember_bev_registrations']) for y,v in italy.items()},'cross-source comparison');conn.commit()
  target=c.execute(f"SELECT TOP(1) source_snapshot_sha256,dataset_code,flat_index,value FROM {TABLE} WHERE value IS NOT NULL ORDER BY dataset_code,flat_index").fetchone();rejected=False
  try:c.execute(f"UPDATE {TABLE} SET value=-1,original_value='-1' WHERE source_id=? AND source_snapshot_sha256=? AND dataset_code=? AND flat_index=?",SID,*target[:3])
  except pyodbc.Error as e:rejected='CK_eurostat_charging_sign' in str(e)
  finally:conn.rollback()
  require(rejected and c.execute(f'SELECT value FROM {TABLE} WHERE source_id=? AND source_snapshot_sha256=? AND dataset_code=? AND flat_index=?',SID,*target[:3]).fetchone()[0]==target[3],'negative rollback')
  result={'stage':'real SQL evidence; S09 review pending','server_version':version,'server_edition':edition,'docker_image_id':cmd('docker','image','inspect',image,'--format','{{.Id}}'),'tables':proof,'checks':{'exact_view_positions':len(got),'reconciliation_pairs':len(checks),'reconciliation_mismatches_preserved':sum(r[3]!=r[4] for r in checks),'annual_cross_source_pairs':len(pairs),'negative_mutation_rejected_and_rolled_back':True},'annual_comparison':[dict(zip(['year','eurostat_points','motus_installed','eafo_afir_points','ember_bev_registrations'],[r[0],str(r[1]),*r[2:]])) for r in sorted(pairs)],'archive_sha256':ARCHIVE,'candidate_manifest_sha256':digest(pr/'sql_candidate_manifest.json'),'ddl_normalized_sha256':DDL,'motus_evidence_git_blob':MOTUS_GIT_BLOB,'runner_sha256':digest(Path(__file__)),'persistent_database':False}
  write_json(pr/'sql_integration_evidence.json',result);print('EUROSTAT_SQL_PASS',json.dumps(result),flush=True)
 finally:
  if conn:conn.close()
  if admin:admin.close()
  if started:subprocess.run(['docker','rm','-f',name],capture_output=True)
if __name__=='__main__':main()
