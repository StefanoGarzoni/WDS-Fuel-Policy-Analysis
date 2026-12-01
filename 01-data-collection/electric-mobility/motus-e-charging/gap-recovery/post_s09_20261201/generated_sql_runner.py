#!/usr/bin/env python3
"""Load frozen Motus-E candidate twice on disposable SQL Server 2022."""
from motus_post_s09 import extend,sql_extra
import argparse,collections,csv,datetime as dt,decimal,hashlib,json,os,secrets,subprocess,time,zipfile
from pathlib import Path
D=decimal.Decimal
SID='ELECTRIC_MOBILITY__MOTUS_E_CHARGING'
DDL={'001_provenance.sql':'d8f7917a8c18a14b456273b6415e251076daae023ea291641eed1089be7f64e7','039_charging_infrastructure.sql':'ee13c56c9d9b21921186e6d31f07611bef4675a95933894fb9f7239dbc6bff3f','041_motus_workbook_native.sql':'939a001df172ea4ec5644c40041e8edc3fe88c9d1ea3f075aca11b0cc63fb9c7'}
EMBER='3b118fc2f7c5c9016057d7a7d8b80378c2fc43cbf4ef13a87a4e1b77bf0dcad2'
EAFO='c088074432fb917063e5751dd4e758cf7d0ed12e463742a7e6ab9bfe2b44632e'
PROV={'source_id':'varchar(64)','snapshot_sha256':'char(64)','raw_file_path':'nvarchar(500)','retrieved_at':'datetime2(0)','published_at':'datetime2(0)'}
DOC={'source_id':'varchar(64)','document_id':'char(64)','snapshot_sha256':'char(64)','archive_sha256':'char(64)','archive_name':'nvarchar(128)','object_path':'nvarchar(500)','source_url':'nvarchar(2000)','page_key':'nvarchar(128)','page_sha256':'varchar(64)','page_url':'nvarchar(2000)','retrieved_utc':'varchar(40)','family':'nvarchar(128)','file_geography':'nvarchar(128)','header_present':'bit','data_rows':'int','columns':'int'}
FACT={'source_id':'varchar(64)','document_id':'char(64)','source_snapshot_sha256':'char(64)','row_no':'int','column_no':'int','geography':'nvarchar(128)','original_row_label':'nvarchar(256)','period_label':'nvarchar(128)','frequency':'varchar(64)','metric':'varchar(96)','unit':'varchar(64)','regime':'nvarchar(128)','original_header':'nvarchar(256)','series_label':'nvarchar(256)','original_value':'nvarchar(256)','cell_state':'varchar(32)','value':'decimal(20,4)','quality_flag':'varchar(256)'}
RAW={'source_id':'varchar(64)','document_id':'char(64)','source_snapshot_sha256':'char(64)','row_no':'int','column_no':'int','cell_json':'nvarchar(max)','exact_numeric_value':'decimal(38,20)'}
KEY=['source_id','document_id','row_no','column_no']
def require(ok,msg):
 if not ok:raise ValueError(msg)
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):
 with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def cmd(*args,env=None):
 r=subprocess.run(args,capture_output=True,text=True,encoding='utf8',errors='replace',env=env);require(r.returncode==0,' '.join(args[:2])+': '+r.stderr);return r.stdout.strip()
def typed(r,fields):
 result={}
 for k,t in fields.items():
  v=r[k]
  if t in ('int','bit'):v=int(v)
  elif t.startswith('decimal'):v=D(v) if v!='' else None
  elif t.startswith('datetime'):v=dt.datetime.fromisoformat(v) if v else None
  elif 'char' in t and '(max)' not in t:
   width=int(t.split('(')[1].split(')')[0]);require((len(v.encode('utf-16le'))//2 if t.startswith('n') else len(v.encode('ascii')))<=width,'width '+k)
  result[k]=v
 return result
def jsonval(x):
 if isinstance(x,D):return format(x,'f')
 if isinstance(x,dt.datetime):return x.isoformat()
 raise TypeError(type(x).__name__)
def load(c,conn,table,fields,keys,rows):
 columns=','.join('['+k+']' for k in fields);rows=[typed(r,fields) for r in rows];expected={tuple(r[k] for k in keys):tuple(r.values()) for r in rows};require(len(expected)==len(rows),'duplicate '+table)
 schema=','.join(f'[{k}] {t} \'$.{k}\'' for k,t in fields.items());join=' AND '.join(f't.[{k}]=s.[{k}]' for k in keys);counts=[]
 for passno in (1,2):
  before=c.execute('SELECT COUNT_BIG(*) FROM '+table).fetchone()[0]
  for j in range(0,len(rows),300):
   q=f'INSERT INTO {table} ({columns}) SELECT {",".join("s.["+k+"]" for k in fields)} FROM OPENJSON(CAST(? AS nvarchar(max))) WITH ({schema}) s WHERE NOT EXISTS(SELECT 1 FROM {table} t WHERE {join})'
   c.execute(q,json.dumps(rows[j:j+300],ensure_ascii=False,default=jsonval))
  got={tuple(r[list(fields).index(k)] for k in keys):tuple(r) for r in c.execute('SELECT '+columns+' FROM '+table)};require(got==expected,'exact fields '+table);added=len(got)-before;require(added==(len(rows) if passno==1 else 0),'idempotency '+table);counts.append(added);conn.commit()
 print('SQL_LOAD_PASS',table,counts,flush=True);return {'first_load':counts[0],'second_load':counts[1],'exact_all_fields_verified_twice':True}
def main():
 p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True);p.add_argument('--archives',nargs=2,type=Path,required=True);p.add_argument('--schema',type=Path);p.add_argument('--ember',type=Path,required=True);p.add_argument('--evidence',type=Path);p.add_argument('--preflight-only',action='store_true');p.add_argument('--post-package',type=Path,required=True);p.add_argument('--post-output',type=Path,required=True);a=p.parse_args();d=a.data;m=json.loads((d/'manifest.json').read_text(encoding='utf8'));require(m['stage']=='S06 candidate; real SQL pending','stage');actual={p.name:digest(p) for p in a.archives};require(actual==m['archives'],'archive hash mismatch');refs=0;hashes=set()
 for p in a.archives:
  with zipfile.ZipFile(p) as z:
   require(z.testzip() is None,'archive CRC')
   for r in json.loads(z.read('manifest.json'))['references']:
    b=z.read(r['path']);require(len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256'],'original object mismatch');refs+=1;hashes.add(r['sha256'])
 require(refs==359 and len(hashes)==326,'original census');require(all(digest(d/n)==h for n,h in m['export_sha256'].items()),'export hash mismatch');require(digest(a.ember)==EMBER,'Ember hash');require(digest(d/'eafo_italy_recharging_points_afir.csv')==EAFO,'EAFO hash')
 snaps=read(d/'motus_snapshots.csv');docs=read(d/'motus_documents.csv');facts=read(d/'motus_observations.csv');raw=read(d/'motus_workbook_cells.csv');heads=read(d/'motus_annual_headlines.csv');require((len(snaps),len(docs),len(facts),len(raw),len(heads))==(326,192,1657,1207,7),'export census');require({x['snapshot_sha256'] for x in snaps}==hashes,'snapshot census');di={x['document_id']:x for x in docs};key=lambda x:(x['document_id'],int(x['row_no']),int(x['column_no']));fi={key(x):x for x in facts};ri={key(x):x for x in raw};require(len(di)==len(docs) and len(fi)==len(facts) and len(ri)==len(raw),'unique keys');require(all(x['source_id']==SID for x in snaps+docs+facts+raw),'source id');require(all(x['source_snapshot_sha256']==di[x['document_id']]['snapshot_sha256'] for x in facts+raw),'lineage')
 exact={}
 for k,x in fi.items():
  if di[x['document_id']]['family']=='motus_workbook':
   if x['cell_state']=='numeric':
    native=ri[k];token=json.loads(native['cell_json'])['decoded'];require(token==x['original_value'] and D(token)==D(native['exact_numeric_value']),'workbook token mismatch');exact[k]=D(token)
   else:exact[k]=None
  else:exact[k]=D(x['value']) if x['value'] else None
 require(sum(bool(x['exact_numeric_value']) for x in raw)==762 and sum(x['cell_state']=='blank' for x in facts)==30,'native/blank counts')
 for rows,fields in [(snaps,PROV),(docs,DOC),(facts,FACT),(raw,RAW)]:
  for r in rows:typed(r,fields)
 annual={int(r['period'][:4]):int(r['value']) for r in heads if r['period'].endswith('-12')};require(len(annual)==6 and all(D(fi[key(r)]['value'])==D(r['value']) for r in heads),'annual headline lineage');eafo={int(r['QUARTER'][:4]):int(r['AC'])+int(r['DC']) for r in read(d/'eafo_italy_recharging_points_afir.csv') if r['QUARTER'].endswith('Q4') and int(r['QUARTER'][:4]) in annual};flows=collections.defaultdict(int);months=collections.defaultdict(set)
 for r in read(a.ember):
  if r['Area']=='Italy' and r['Drivetrain']=='Battery electric' and int(r['Date'][:4]) in annual:
   y=int(r['Date'][:4]);require(r['Date'] not in months[y],'duplicate Ember month');months[y].add(r['Date']);flows[y]+=int(r['Registrations'])
 require(len(eafo)==len(flows)==6 and all(len(v)==12 for v in months.values()),'comparison census');print('MOTUS_PREFLIGHT_PASS',len(snaps),len(docs),len(facts),len(raw),len(exact),flush=True)
 post_proof=extend(a,snaps,docs,facts,raw,exact)
 if a.preflight_only:return
 require(a.schema and a.evidence,'schema and evidence required');ddl=[a.schema/n for n in DDL];require(all(x.is_file() and hashlib.sha256(x.read_bytes().replace(b'\r\n',b'\n')).hexdigest()==DDL[x.name] for x in ddl),'DDL hash mismatch')
 import pyodbc
 require('ODBC Driver 18 for SQL Server' in pyodbc.drivers(),'ODBC 18 missing');require(cmd('docker','info','--format','{{.OSType}}')=='linux','Docker Linux required');name='wds-motus-'+secrets.token_hex(5);pwd='Wds!Motus9'+secrets.token_urlsafe(22);env=os.environ.copy();env['MSSQL_SA_PASSWORD']=pwd;image='mcr.microsoft.com/mssql/server:2022-latest';admin=conn=None;started=False
 try:
  cmd('docker','run','--rm','-d','--name',name,'-p','127.0.0.1::1433','-e','ACCEPT_EULA=Y','-e','MSSQL_PID=Developer','-e','MSSQL_SA_PASSWORD',image,env=env);started=True;port=cmd('docker','port',name,'1433/tcp').splitlines()[0].rsplit(':',1)[1]
  def connect(db,auto):return pyodbc.connect(f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};DATABASE={db};UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes',timeout=4,autocommit=auto)
  for _ in range(90):
   try:admin=connect('master',True);break
   except pyodbc.Error:time.sleep(2)
  require(admin is not None,'SQL startup timeout');major,version,edition=admin.cursor().execute("SELECT CONVERT(int,SERVERPROPERTY('ProductMajorVersion')),CONVERT(nvarchar(100),SERVERPROPERTY('ProductVersion')),CONVERT(nvarchar(100),SERVERPROPERTY('Edition'))").fetchone();require(major==16 and 'Developer' in edition,'SQL Server version');admin.cursor().execute('CREATE DATABASE WDS_MOTUS_TEST');admin.close();admin=None;conn=connect('WDS_MOTUS_TEST',False);c=conn.cursor();c.execute('SET XACT_ABORT ON');c.execute('SET NOCOUNT ON')
  for path in ddl:
   for batch in path.read_text(encoding='utf8').split('\nGO\n'):
    if batch.strip():c.execute(batch)
  c.execute('INSERT INTO wds.data_sources(source_id,category,dataset_slug,official_url) VALUES (?,?,?,?)',SID,'electric-mobility','motus-e-charging','https://www.motus-e.org/');conn.commit()
  specs=[('wds.source_snapshots',PROV,['source_id','snapshot_sha256'],snaps),('wds.charging_source_documents',DOC,['source_id','document_id'],docs),('wds.charging_infrastructure',FACT,KEY,facts),('wds.motus_workbook_cells',RAW,KEY,raw)];proof={t:load(c,conn,t,f,k,r) for t,f,k,r in specs}
  got={(r[0],r[1],r[2]):r[3] for r in c.execute('SELECT document_id,row_no,column_no,exact_value FROM wds.v_motus_charging_observations_exact')};require(got==exact,'exact native view mismatch');sql_extra(c,conn,facts,post_proof)
  c.execute('CREATE TABLE #head(year int PRIMARY KEY,document_id char(64) COLLATE Latin1_General_100_BIN2,row_no int,column_no int)');c.executemany('INSERT INTO #head VALUES (?,?,?,?)',[(int(r['period'][:4]),r['document_id'],int(r['row_no']),int(r['column_no'])) for r in heads if r['period'].endswith('-12')]);c.execute('CREATE TABLE #external(year int PRIMARY KEY,eafo_points bigint,ember_bev_registrations bigint)');c.executemany('INSERT INTO #external VALUES (?,?,?)',[(y,eafo[y],flows[y]) for y in sorted(annual)]);pairs={tuple(r) for r in c.execute('SELECT h.year,v.exact_value,e.eafo_points,e.ember_bev_registrations FROM #head h JOIN wds.v_motus_charging_observations_exact v ON h.document_id=v.document_id AND h.row_no=v.row_no AND h.column_no=v.column_no JOIN #external e ON h.year=e.year')};require(pairs=={(y,D(annual[y]),eafo[y],flows[y]) for y in annual},'cross-source join');conn.commit()
  target=c.execute("SELECT TOP(1) document_id,row_no,column_no,value FROM wds.charging_infrastructure WHERE metric='installed_public_points' AND value IS NOT NULL ORDER BY document_id,row_no,column_no").fetchone();rejected=False
  try:c.execute('UPDATE wds.charging_infrastructure SET value=-1 WHERE source_id=? AND document_id=? AND row_no=? AND column_no=?',SID,*target[:3])
  except pyodbc.Error as e:rejected='CK_charging_infrastructure_sign' in str(e)
  finally:conn.rollback()
  require(rejected and c.execute('SELECT value FROM wds.charging_infrastructure WHERE source_id=? AND document_id=? AND row_no=? AND column_no=?',SID,*target[:3]).fetchone()[0]==target[3],'negative constraint rollback')
  result={'stage':'real SQL evidence; S09 review pending','server_version':version,'server_edition':edition,'docker_image_id':cmd('docker','image','inspect',image,'--format','{{.Id}}'),'tables':proof,'checks':{'exact_view_positions':len(got),'native_exact_numeric_positions':762,'annual_cross_source_pairs':len(pairs),'negative_mutation_rejected_and_rolled_back':True},'annual_comparison':[dict(year=y,motus_installed=annual[y],eafo_afir_points=eafo[y],ember_bev_registrations=flows[y]) for y in sorted(annual)],'archives':actual,'exports':m['export_sha256'],'ddl_sha256':{x.name:digest(x) for x in ddl},'ddl_normalized_sha256':DDL,'runner_sha256':digest(Path(__file__)),'manifest_sha256':digest(d/'manifest.json'),'eafo_reference_sha256':EAFO,'ember_sha256':EMBER,'persistent_database':False};result['post_s09']=post_proof;a.evidence.parent.mkdir(parents=True,exist_ok=True);a.evidence.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print('MOTUS_SQL_PASS',json.dumps(result),flush=True)
 finally:
  if conn:conn.close()
  if admin:admin.close()
  if started:subprocess.run(['docker','rm','-f',name],capture_output=True)
if __name__=='__main__':main()
