#!/usr/bin/env python3
"""Exact row readback and analytical checks in disposable SQL Server."""
import argparse,collections,csv,datetime as dt,hashlib,json,os,secrets,subprocess,time
from pathlib import Path
from decimal import Decimal as D
from normalize_mimit import SID,FIELDS,PROV,REPORT,digest,req,js,months
PROVT=dict(zip(PROV,['varchar(64)','char(64)','nvarchar(500)','datetime2(0)','datetime2(0)']))
REPORTT=dict(zip(REPORT,['varchar(64)','char(64)','char(6)','varchar(48)','char(64)','nvarchar(1000)','nvarchar(1000)','varchar(14)','nvarchar(64)','int']))
FACTT=dict(zip(FIELDS,['varchar(64)','char(64)','varchar(160)','char(6)','char(6)','int','varchar(40)','varchar(24)','varchar(16)','varchar(32)','varchar(24)','varchar(32)','nvarchar(96)','decimal(19,6)','decimal(19,6)','varchar(48)','nvarchar(1000)']))
DDL001='d8f7917a8c18a14b456273b6415e251076daae023ea291641eed1089be7f64e7'
REF_PATH='01-data-collection/fuel-market/mase-monthly-prices/processed/fuel_prices_monthly_all.csv'
REF_BLOB='0bba4a43ce576f79089c01663062ef964eb9dd72'
def cmd(*a,env=None):
 r=subprocess.run(a,capture_output=True,text=True,encoding='utf8',errors='replace',env=env);req(r.returncode==0,' '.join(a[:3])+': '+r.stderr);return r.stdout.strip()
def rows(p):
 with p.open(encoding='utf8',newline='') as f:return list(csv.DictReader(f))
def typed(r,fields):
 out={}
 for k,t in fields.items():
  v=r[k]
  if t=='int':v=int(v) if v!='' else None
  elif t.startswith('decimal'):v=D(v) if v!='' else None
  elif t.startswith('datetime'):v=dt.datetime.fromisoformat(v) if v else None
  elif 'char' in t:
   width=int(t.split('(')[1].split(')')[0]);req((len(v.encode('utf-16le'))//2 if t.startswith('n') else len(v.encode('ascii')))<=width,'width '+k)
  out[k]=v
 return out
def enc(v):
 if isinstance(v,D):return format(v,'f')
 if isinstance(v,dt.datetime):return v.isoformat()
 raise TypeError(type(v).__name__)
def load(c,conn,table,fields,keys,rr):
 columns=','.join('['+k+']' for k in fields);rr=[typed(r,fields) for r in rr];ix=[list(fields).index(k) for k in keys];expected={tuple(r[k] for k in keys):tuple(r.values()) for r in rr};req(len(expected)==len(rr),'duplicate physical key');schema=','.join(f'[{k}] {t} \'$.{k}\'' for k,t in fields.items());join=' AND '.join(f't.[{k}]=s.[{k}]' for k in keys);counts=[]
 for i in (1,2):
  before=c.execute('SELECT COUNT_BIG(*) FROM '+table).fetchone()[0]
  for j in range(0,len(rr),300):
   q=f'INSERT INTO {table} ({columns}) SELECT {",".join("s.["+k+"]" for k in fields)} FROM OPENJSON(CAST(? AS nvarchar(max))) WITH ({schema}) s WHERE NOT EXISTS(SELECT 1 FROM {table} t WHERE {join})'
   c.execute(q,json.dumps(rr[j:j+300],ensure_ascii=False,default=enc))
  got={tuple(r[k] for k in ix):tuple(r) for r in c.execute('SELECT '+columns+' FROM '+table)};req(got==expected,'exact field readback '+table);added=len(got)-before;req(added==(len(rr) if i==1 else 0),'idempotency');counts.append(added);conn.commit()
 print('SQL_LOAD_PASS',table,counts,flush=True);return {'first_load':counts[0],'second_load':counts[1],'exact_all_fields_verified_twice':True}
def preflight(a):
 p=a.data;contract=json.loads(a.contract.read_text(encoding='utf8'));req(all(digest(p/n)==h for n,h in contract['exports'].items()),'frozen export hash mismatch')
 s=rows(p/'mimit_snapshots.csv');d=rows(p/'mimit_report_metadata.csv');f=rows(p/'mimit_observations.csv');req([len(s),len(d),len(f)]==[14,14,4143],'counts')
 req(len({r['snapshot_sha256'] for r in s})==14 and {r['source_snapshot_sha256'] for r in d}=={r['snapshot_sha256'] for r in s}=={r['source_snapshot_sha256'] for r in f},'snapshot lineage')
 req(len({(r['source_snapshot_sha256'],r['locator']) for r in f})==len(f),'physical keys');req(all(r['source_id']==SID for r in s+d+f),'source ID')
 for rr,fields in ((s,PROVT),(d,REPORTT),(f,FACTT)):
  for r in rr:typed(r,fields)
 req(sorted(r['report_month'] for r in d)==months('202508','202609'),'report months');req(collections.Counter(r['acquisition_kind'] for r in d)=={'official_live':9,'archived_capture_identity_unverified':5},'acquisition mix')
 report={r['source_snapshot_sha256']:r['report_month'] for r in d};req(all(report[r['source_snapshot_sha256']]==r['report_month'] and r['observation_month']<=r['report_month'] and D(r['value'])>=0 and isinstance(json.loads(r['source_coordinates']),dict) for r in f),'row domains')
 req(collections.Counter(r['method'] for r in f)=={'printed_text':144,'printed_image_label':186,'raster_estimate':372,'vector_estimate':3441},'method census')
 key=lambda r:tuple(r[k] for k in ('source_id','observation_month','metric','charging_class','operator_group','tariff_basis','unit'))
 def latest(rr,exact=False):
  v={}
  for r in rr:
   k=key(r);order=lambda x:(x['report_month'],x['method']=='printed_text' if exact else False,x['locator'],x['source_snapshot_sha256'])
   if k not in v or order(r)>order(v[k]):v[k]=r
  return list(v.values())
 views={'wds.v_mimit_charging_exact_prices':latest([r for r in f if r['metric']=='mean_price' and r['method'] in ('printed_text','printed_image_label')],True),'wds.v_mimit_charging_estimates':latest([r for r in f if r['method'].endswith('_estimate')]),'wds.v_mimit_charging_headlines':[r for r in f if r['page_no']=='8' and r['method']=='printed_text'],'wds.v_mimit_charging_survey':[r for r in f if r['page_no']=='2' and r['method']=='printed_text']}
 req([len(v) for v in views.values()]==[166,667,70,74],'view counts');q=json.loads((p/'qa_summary.json').read_text(encoding='utf8'));req(q['archive_members_verified']==22 and q['pages']==126 and len(q['page8_vector_checks'])==84 and q['page8_vector_over_tolerance']==0 and q['pun_replica_pairs']==227 and not q['pun_replica_over_tolerance'] and q['raster_extrema_checks']==186 and not q['raster_extrema_outside_allowance'] and not q['exact_cross_edition_differences'],'QA gate')
 print('MIMIT_PREFLIGHT_PASS',len(s),len(d),len(f),[len(v) for v in views.values()],flush=True);return s,d,f,views,contract

def extend_october(a,s,d,f,views):
 p=a.october_dir; pins={'october_observations.csv': '8304325b33741887bb499bead472aa89f30278b04870fd59e6ab455292ed3b8e', 'october_reports.csv': '80221ac232b2d4cf9fae3994e45a330d3ff69a5f961ab651e3ffe9ec9c0578cb', 'october_snapshots.csv': '7dff4beadcdc5363ac50a41f7156a3919c23acad9ced493990386aa8488398fd'}; req(all(digest(p/n)==h for n,h in pins.items()),'October export pins')
 ss,dd,ff=[rows(p/n) for n in ('october_snapshots.csv','october_reports.csv','october_observations.csv')]
 req([len(ss),len(dd),len(ff)]==[1,1,45],'October counts');req(ss[0]['snapshot_sha256']==dd[0]['source_snapshot_sha256']=='d640bfdde3d76478e4ccc7608298b64cdb608b09179b90ca1baaefb618e2ec01' and all(x['source_snapshot_sha256']=='d640bfdde3d76478e4ccc7608298b64cdb608b09179b90ca1baaefb618e2ec01' and x['report_month']==x['observation_month']=='202610' for x in ff),'October lineage')
 req('d640bfdde3d76478e4ccc7608298b64cdb608b09179b90ca1baaefb618e2ec01' not in {x['snapshot_sha256'] for x in s},'snapshot collision')
 for rr,fields in ((ss,PROVT),(dd,REPORTT),(ff,FACTT)):
  for x in rr:typed(x,fields)
 key=lambda r:tuple(r[k] for k in ('source_id','observation_month','metric','charging_class','operator_group','tariff_basis','unit'))
 oldkeys={key(r) for r in f};req(not oldkeys.intersection(key(r) for r in ff),'semantic collision')
 def latest(rr,exact=False):
  v={}
  for r in rr:
   k=key(r);order=lambda x:(x['report_month'],x['method']=='printed_text' if exact else False,x['locator'],x['source_snapshot_sha256'])
   if k not in v or order(r)>order(v[k]):v[k]=r
  return list(v.values())
 s+=ss;d+=dd;f+=ff;req([len(s),len(d),len(f)]==[15,15,4188],'cumulative counts')
 views['wds.v_mimit_charging_exact_prices']+=latest([r for r in ff if r['metric']=='mean_price' and r['method'] in ('printed_text','printed_image_label')],True)
 views['wds.v_mimit_charging_estimates']+=latest([r for r in ff if r['method'].endswith('_estimate')])
 views['wds.v_mimit_charging_headlines'] += [r for r in ff if r['page_no']=='8' and r['method']=='printed_text']
 views['wds.v_mimit_charging_survey'] += [r for r in ff if r['page_no']=='2' and r['method']=='printed_text']
 req([len(v) for v in views.values()]==[174,696,75,79],'cumulative view counts')
 coverage=collections.defaultdict(set)
 for r in f:coverage[key(r)[2:]].add(r['observation_month'])
 req(sum(set(months('202411','202610'))<=v for v in coverage.values())==32,'24-month coverage')
 print('MIMIT_OCTOBER_PREFLIGHT_PASS',len(s),len(d),len(f),[len(v) for v in views.values()],flush=True)
 return dict(exports=pins,positions=45,month='202610',snapshot_sha256='d640bfdde3d76478e4ccc7608298b64cdb608b09179b90ca1baaefb618e2ec01',archive_sha256='49c09c81fcc36e3b800ab7b1068c5623bc775d543fa02ebfcb04c4112671adb5',target_series_24_months=32)

def main():
 p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True);p.add_argument('--contract',type=Path,required=True);p.add_argument('--repo',type=Path);p.add_argument('--ddl',type=Path);p.add_argument('--evidence',type=Path);p.add_argument('--preflight-only',action='store_true');p.add_argument('--october-dir',type=Path,required=True);a=p.parse_args();s,d,f,views,contract=preflight(a);october=extend_october(a,s,d,f,views)
 if a.preflight_only:return
 req(a.repo and a.ddl and a.evidence,'SQL arguments');ddl001=a.repo/'01-data-collection/database/schema/001_provenance.sql';norm=lambda p:hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest();req(norm(ddl001)==DDL001 and norm(a.ddl)==contract['ddl_044_sha256'],'DDL pin')
 ref=a.repo/REF_PATH;rb=ref.read_bytes().replace(b'\r\n',b'\n');req(hashlib.sha1(b'blob '+str(len(rb)).encode()+b'\0'+rb).hexdigest()==REF_BLOB,'MASE reference blob');mase=rows(ref);req(len(mase)==740,'MASE census');rr=[(r['date'][:7].replace('-',''),'GASOLINE' if r['fuel_type']=='petrol' else 'DIESEL',D(r['retail_price_eur_l'])) for r in mase if r['country_code']=='IT' and r['frequency']=='month' and r['service_mode']=='self_service' and r['fuel_type'] in ('petrol','diesel') and '2024-11'<=r['date'][:7]<='2026-10'];req(len(rr)==48 and len({x[:2] for x in rr})==48,'MASE reference pairs')
 import pyodbc
 req('ODBC Driver 18 for SQL Server' in pyodbc.drivers(),'ODBC18 required');req(cmd('docker','info','--format','{{.OSType}}')=='linux','Docker Linux required');name='wds-mimit-'+secrets.token_hex(5);pwd='Wds!Mimit9'+secrets.token_urlsafe(22);env=os.environ.copy();env['MSSQL_SA_PASSWORD']=pwd;image='mcr.microsoft.com/mssql/server:2022-latest';admin=conn=None;started=False
 try:
  cmd('docker','run','--rm','-d','--name',name,'-p','127.0.0.1::1433','-e','ACCEPT_EULA=Y','-e','MSSQL_PID=Developer','-e','MSSQL_SA_PASSWORD',image,env=env);started=True;port=cmd('docker','port',name,'1433/tcp').splitlines()[0].rsplit(':',1)[1]
  def connect(db,auto):return pyodbc.connect(f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};DATABASE={db};UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes',timeout=4,autocommit=auto)
  for _ in range(90):
   try:admin=connect('master',True);break
   except pyodbc.Error:time.sleep(2)
  req(admin is not None,'SQL startup');major,version,edition=admin.cursor().execute("SELECT CONVERT(int,SERVERPROPERTY('ProductMajorVersion')),CONVERT(nvarchar(100),SERVERPROPERTY('ProductVersion')),CONVERT(nvarchar(100),SERVERPROPERTY('Edition'))").fetchone();req(major==16 and 'Developer' in edition,'SQL version');admin.cursor().execute('CREATE DATABASE WDS_MIMIT_TEST');admin.close();admin=None;conn=connect('WDS_MIMIT_TEST',False);c=conn.cursor();c.execute('SET XACT_ABORT ON');c.execute('SET NOCOUNT ON')
  for path in (ddl001,a.ddl):
   for batch in path.read_text(encoding='utf8').split('\nGO\n'):
    if batch.strip():c.execute(batch)
  c.execute('INSERT INTO wds.data_sources(source_id,category,dataset_slug,official_url) VALUES (?,?,?,?)',SID,'electric-mobility','public-charging-costs','https://osservaprezzi.mise.gov.it/garante-per-la-sorveglianza-dei-prezzi/monitoraggi-2/carburanti/approfondimenti-mensili-ricarica-elettrica-per-autovetture');conn.commit()
  proof={}
  for table,fields,keys,data in [('wds.source_snapshots',PROVT,['source_id','snapshot_sha256'],s),('wds.mimit_charging_reports',REPORTT,['source_id','source_snapshot_sha256'],d),('wds.mimit_charging_observations',FACTT,['source_id','source_snapshot_sha256','locator'],f)]:proof[table]=load(c,conn,table,fields,keys,data)
  view_proof={};columns=','.join('['+k+']' for k in FACTT)
  for table,rr0 in views.items():
   expected={tuple(typed(r,FACTT).values()) for r in rr0};got={tuple(r) for r in c.execute('SELECT '+columns+' FROM '+table)};req(got==expected,'exact view '+table);view_proof[table]=len(got)
  # SQL checks independently reconstruct same-edition PUN and price comparisons.
  q="""SELECT COUNT_BIG(*),SUM(CASE WHEN ABS(v.value-h.value)>0.008 THEN 1 ELSE 0 END) FROM wds.mimit_charging_observations v JOIN wds.v_mimit_charging_headlines h ON h.source_snapshot_sha256=v.source_snapshot_sha256 AND h.observation_month=v.observation_month AND h.charging_class=CASE WHEN v.metric='pun_chart' THEN 'PUN' ELSE v.charging_class END WHERE v.page_no=6 AND v.observation_month=v.report_month"""
  n,bad=c.execute(q).fetchone();req((n,bad)==(90,0),'same-edition geometry reconciliation')
  n2,bad2=c.execute("SELECT COUNT_BIG(*),SUM(CASE WHEN n<>3 OR spread>0.006 THEN 1 ELSE 0 END) FROM (SELECT COUNT_BIG(*) n,MAX(value)-MIN(value) spread FROM wds.mimit_charging_observations WHERE metric='pun_chart' GROUP BY source_snapshot_sha256,observation_month) p").fetchone();req((n2,bad2)==(228,0),'PUN replicas')
  n3,bad3=c.execute("SELECT COUNT_BIG(*),SUM(CASE WHEN mn>av+0.02 OR mx<av-0.02 OR mn IS NULL OR mx IS NULL OR av IS NULL THEN 1 ELSE 0 END) FROM (SELECT MAX(CASE WHEN metric='min_price' THEN value END) mn,MAX(CASE WHEN metric='max_price' THEN value END) mx,MAX(CASE WHEN metric='mean_price' THEN value END) av FROM wds.mimit_charging_observations WHERE method IN ('printed_image_label','raster_estimate') GROUP BY source_snapshot_sha256,observation_month,charging_class,operator_group) p").fetchone();req((n3,bad3)==(192,0),'extrema check')
  # Reference comparison: cost per 100 km / MASE retail price = implied consumption. Not a test of exact equivalence.
  c.execute('CREATE TABLE #mase(observation_month char(6) COLLATE Latin1_General_100_BIN2 NOT NULL,charging_class varchar(24) COLLATE Latin1_General_100_BIN2 NOT NULL,price decimal(19,5) NOT NULL,PRIMARY KEY(observation_month,charging_class))');c.executemany('INSERT INTO #mase VALUES (?,?,?)',rr)
  pairs=[dict(zip(['month','fuel','mimit_cost_eur_100km','mase_eur_l','implied_l_100km'],[r[0],r[1],str(r[2]),str(r[3]),str(r[4])])) for r in c.execute("SELECT v.observation_month,v.charging_class,v.value,m.price,CAST(v.value/m.price AS decimal(19,6)) FROM wds.v_mimit_charging_estimates v JOIN #mase m ON m.observation_month=v.observation_month AND m.charging_class=v.charging_class WHERE v.metric='cost_per_100km' AND v.tariff_basis='self_service' ORDER BY v.observation_month,v.charging_class")];req(len(pairs)==48,'48 fuel pairs')
  ex={(r['observation_month'],r['charging_class']):D(r['value']) for r in views['wds.v_mimit_charging_estimates'] if r['metric']=='cost_per_100km' and r['charging_class'] in ('DIESEL','GASOLINE')};rf={(m,k):v for m,k,v in rr};req(all(D(x['mimit_cost_eur_100km'])==ex[(x['month'],x['fuel'])] and D(x['mase_eur_l'])==rf[(x['month'],x['fuel'])] and abs(D(x['implied_l_100km'])-ex[(x['month'],x['fuel'])]/rf[(x['month'],x['fuel'])])<=D('.000001') for x in pairs),'reference row equality');conn.commit()
  target=c.execute('SELECT TOP(1) source_snapshot_sha256,locator,value FROM wds.mimit_charging_observations ORDER BY source_snapshot_sha256,locator').fetchone();rejected=False
  try:c.execute('UPDATE wds.mimit_charging_observations SET value=-1 WHERE source_id=? AND source_snapshot_sha256=? AND locator=?',SID,target[0],target[1])
  except pyodbc.Error as e:rejected='CK_mimit_value' in str(e)
  finally:conn.rollback()
  req(rejected and c.execute('SELECT value FROM wds.mimit_charging_observations WHERE source_id=? AND source_snapshot_sha256=? AND locator=?',SID,target[0],target[1]).fetchone()[0]==target[2],'negative mutation rollback')
  result={'stage':'real SQL evidence; S09 review pending','server_version':version,'server_edition':edition,'docker_image_id':cmd('docker','image','inspect',image,'--format','{{.Id}}'),'tables':proof,'views':view_proof,'checks':{'same_edition_geometry_pairs':n,'geometry_outside_tolerance':bad,'pun_replica_groups':n2,'pun_replica_failures':bad2,'raster_extrema_groups':n3,'raster_extrema_failures':bad3,'mase_cross_source_pairs':len(pairs),'negative_mutation_rejected_and_rolled_back':True},'fuel_comparison':pairs,'contract_sha256':digest(a.contract),'exports':contract['exports'],'ddl_normalized_sha256':{'001_provenance.sql':norm(ddl001),'044_mimit_charging.sql':norm(a.ddl)},'runner_sha256':digest(Path(__file__)),'reference_git_blob':REF_BLOB,'persistent_database':False};result['october']=october;js(a.evidence,result);print('MIMIT_SQL_PASS',json.dumps({**result,'fuel_comparison':'48 pairs retained in evidence'}),flush=True)
 finally:
  if conn:conn.close()
  if admin:admin.close()
  if started:subprocess.run(['docker','rm','-f',name],capture_output=True)
if __name__=='__main__':main()
