#!/usr/bin/env python3
"""Validate frozen ACI exports on disposable SQL Server 2022. Does not re-extract original files."""
import argparse,collections,re,csv,datetime as dt,gzip,hashlib,json,os,secrets,subprocess,time,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
SID='ELECTRIC_MOBILITY__ACI_FLEET';ISTAT=SID+'_ISTAT_COMPARISON'
def asset(name):
 local=HERE/name
 if local.is_file():return local
 root=HERE.parents[2]/'01-data-collection'
 return root/('electric-mobility/ev-registrations/raw' if name=='monthly_ev_sales.csv' else 'database/schema')/name
def require(ok,msg):
 if not ok:raise RuntimeError(msg)
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def command(*args,env=None):
 p=subprocess.run(args,capture_output=True,text=True,encoding='utf8',errors='replace',env=env);require(p.returncode==0,f'{args[0]} {args[1]} failed: {p.stderr.strip()}');return p.stdout.strip()
def records(path):
 op=gzip.open if path.suffix=='.gz' else open
 with op(path,'rt',encoding='utf8',newline='') as f:
  yield from csv.DictReader(f)
def sha(s):return hashlib.sha256(s.encode('utf-16le')).hexdigest()
SHEETS={'sheet_id':'char(64)','source_id':'varchar(64)','source_snapshot_sha256':'char(64)','member_path':'nvarchar(500)','member_sha256':'char(64)','sheet_name':'nvarchar(128)','family':'varchar(32)','edition_or_stock_year':'int','format':'varchar(8)','row_count':'bigint','cell_count':'bigint','row_hash_chain':'char(64)'}
ROWS={'sheet_id':'char(64)','row_no':'int','cells_json':'nvarchar(max)','payload_sha256':'char(64)'}
MATRIX={'sheet_id':'char(64)','row_no':'int','header_row':'int','matrix_family':'varchar(40)','raw_context_json':'nvarchar(max)','measures_json':'nvarchar(max)','measure_count':'int','numeric_count':'int','residual':'bigint','partial_check':'bit','row_sha256':'char(64)'}
FACT={'source_id':'varchar(64)','source_snapshot_sha256':'char(64)','fact_id':'char(64)','source_sheet_id':'char(64)','source_row_no':'int','source_column_no':'int','period_start_year':'int','period_end_year':'int','geography_level':'varchar(32)','geography_code':'nvarchar(100)','geography_label':'nvarchar(256)','vehicle_category':'nvarchar(256)','fuel_label':'nvarchar(256)','stock_basis':'varchar(64)','metric':'varchar(64)','unit':'varchar(64)','cell_state':'varchar(32)','original_value':'nvarchar(256)','value':'bigint','quality_flag':'varchar(128)','source_locator':'nvarchar(500)'}
META={'source_id':'varchar(64)','snapshot_sha256':'char(64)','archive_sha256':'char(64)','archive_name':'nvarchar(128)','raw_file_path':'nvarchar(500)','url':'nvarchar(1000)','retrieved_utc':'varchar(40)'}
PROV={'source_id':'varchar(64)','snapshot_sha256':'char(64)','raw_file_path':'nvarchar(500)','retrieved_at':'datetime2(0)','published_at':'datetime2(0)'}
def typed(r,fields):
 result={}
 for k,t in fields.items():
  require(k in r,'missing field '+k);v=r[k]
  if v is None or v=='':result[k]=None
  elif t in ('int','bigint','bit'):
   n=int(v);lim={'int':(-2**31,2**31-1),'bigint':(-2**63,2**63-1),'bit':(0,1)}[t];require(lim[0]<=n<=lim[1],'integer overflow '+k);result[k]=n
  else:
   m=re.fullmatch(r'(n?varchar|char)\((\d+)\)',t)
   if m:
    width=len(v.encode('utf-16le'))//2 if t.startswith('n') else len(v.encode('ascii'));require(width<=int(m[2]),'field overflow '+k)
   result[k]=v
 return result
def batches(it,fields,n=2000):
 batch=[]
 for r in it:
  batch.append(typed(r,fields))
  if len(batch)==n:yield batch;batch=[]
 if batch:yield batch

def load(c,conn,table,fields,keys,factory,expected):
 # A bounded OPENJSON batch, exact byte-level comparison of every string, no truncation accepted.
 # Second pass really submits every record and inserts only absent keys.
 cols=','.join('['+k+']' for k in fields);join=' AND '.join(f't.[{k}]=s.[{k}]' for k in keys)
 schema=','.join(f'[{k}] {t} \'$.{k}\'' for k,t in fields.items())
 def projection(alias):
  return ','.join(f'CONVERT(varbinary(max),{alias}.[{k}])' if 'char' in t else f'{alias}.[{k}]' for k,t in fields.items())
 c.execute('DROP TABLE IF EXISTS #aci_batch');c.execute('SELECT TOP (0) '+cols+' INTO #aci_batch FROM '+table)
 q=f'''SET NOCOUNT ON; DELETE FROM #aci_batch;
 INSERT INTO #aci_batch ({cols}) SELECT {cols} FROM OPENJSON(CAST(? AS nvarchar(max))) WITH ({schema});
 INSERT INTO {table} ({cols}) SELECT {','.join('s.['+k+']' for k in fields)} FROM #aci_batch s WHERE NOT EXISTS (SELECT 1 FROM {table} t WHERE {join});
 DECLARE @added bigint=@@ROWCOUNT;
 IF EXISTS (SELECT {projection('s')} FROM #aci_batch s EXCEPT SELECT {projection('t')} FROM {table} t JOIN #aci_batch s ON {join}) THROW 51000,'ACI exact-row mismatch',1;
 SELECT @added;'''
 result=[]
 for pass_no in (1,2):
  added=seen=0
  for batch in batches(factory(),fields):
   c.execute(q,json.dumps(batch,ensure_ascii=False,separators=(',',':')));added+=int(c.fetchone()[0]);seen+=len(batch);conn.commit()
   if seen%100000==0 or seen==expected:print('SQL_PROGRESS',table,pass_no,seen,flush=True)
  require(seen==expected,'input census '+table);require(added==(expected if pass_no==1 else 0),'idempotency '+table);result.append(added)
  require(c.execute('SELECT COUNT_BIG(*) FROM '+table).fetchone()[0]==expected,'SQL table census '+table)
 print('SQL_LOAD_PASS',table,result,flush=True);return {'first_load':result[0],'second_load':result[1],'exact_all_fields_verified_twice':True}
def main():
 p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True);p.add_argument('--archives',nargs=3,type=Path,required=True);p.add_argument('--evidence',type=Path,required=True);p.add_argument('--preflight-only',action='store_true');a=p.parse_args();d=a.data
 manifest=json.loads((d/'manifest.json').read_text(encoding='utf8'));require(manifest['stage']=='S06 frozen SQL candidate','stage');
 ddl=[asset(n) for n in ('001_provenance.sql','037_aci_vehicle_fleet.sql','038_aci_vehicle_fleet_views.sql')]
 for n,h in manifest['runner_files'].items():require(digest(asset(n))==h,'runner hash mismatch '+n)
 require(len(a.archives)==3,'archive count');actual={x.name:digest(x) for x in a.archives};require(actual==manifest['archives'],'original archive hashes differ')
 for n,h in manifest['exports'].items():require(digest(d/n)==h,'export hash mismatch '+n)
 counts=manifest['counts'];sheets=list(records(d/'aci_sheets.csv'));meta=list(records(d/'aci_snapshots_final.csv'));facts=list(records(d/'aci_vehicle_fleet_final.csv'));require(len(sheets)==counts['sheets'] and len(meta)==counts['snapshots'] and len(facts)==counts['facts'],'metadata/fact census')
 require(len({r['sheet_id'] for r in sheets})==len(sheets),'duplicate sheets');require(sum(int(r['row_count']) for r in sheets)==counts['source_rows'] and sum(int(r['cell_count']) for r in sheets)==counts['source_cells'],'sheet census')
 for r in sheets:r['source_id']=SID
 prov=[]
 for r in meta:
  received=dt.datetime.fromisoformat(r['retrieved_utc']).astimezone(dt.timezone.utc).replace(tzinfo=None,microsecond=0).isoformat() if r['retrieved_utc'] else None
  prov.append({'source_id':r['source_id'],'snapshot_sha256':r['snapshot_sha256'],'raw_file_path':r['archive_name']+'!'+r['raw_file_path'],'retrieved_at':received,'published_at':None})
 for data,fields in [(sheets,SHEETS),(meta,META),(facts,FACT),(prov,PROV)]:
  for r in data:typed(r,fields)
 expected={(int(r['period_start_year']),int(r['value'])) for r in facts if r['stock_basis']=='owner' and r['geography_level']=='national' and r['vehicle_category'].strip().upper()=='AUTOVETTURE' and r['fuel_label'].strip().upper()=='TOTALE' and r['cell_state']=='numeric'}
 hist={(int(r['period_start_year']),int(r['value'])) for r in facts if r['stock_basis']=='historical_as_reported' and r['geography_level']=='national' and r['vehicle_category']=='AUTOVETTURE' and r['cell_state']=='numeric'}
 require(len(expected)==24 and len(expected&hist)==10,'local national stock comparison');e=asset('monthly_ev_sales.csv');require(digest(e)==manifest['ember_sha256'],'Ember comparison hash');flows=collections.defaultdict(int);months=collections.defaultdict(set)
 for r in records(e):
  if r['Area']=='Italy' and r['Drivetrain']=='All drivetrains' and r['Date'][:4] in {str(y) for y in range(2019,2026)}:
   y=int(r['Date'][:4]);require(r['Date'] not in months[y],'duplicate Ember month');months[y].add(r['Date']);flows[y]+=int(r['Registrations'])
 require(len(flows)==7 and all(len(v)==12 for v in months.values()),'Ember annual flow completeness')
 print('ACI_PREFLIGHT_PASS',json.dumps(counts),flush=True)
 if a.preflight_only:return
 import pyodbc
 require('ODBC Driver 18 for SQL Server' in pyodbc.drivers(),'ODBC Driver 18 missing');require(command('docker','info','--format','{{.OSType}}')=='linux','Linux Docker required')
 pwd='Wds!Aci9'+secrets.token_urlsafe(22);name='wds-aci-'+secrets.token_hex(5);image='mcr.microsoft.com/mssql/server:2022-latest';env=os.environ.copy();env['MSSQL_SA_PASSWORD']=pwd;admin=conn=None;started=False
 try:
  command('docker','run','--rm','-d','--name',name,'-p','127.0.0.1::1433','-e','ACCEPT_EULA=Y','-e','MSSQL_PID=Developer','-e','MSSQL_SA_PASSWORD',image,env=env);started=True
  port=command('docker','port',name,'1433/tcp').splitlines()[0].rsplit(':',1)[1]
  def connect(db,auto):return pyodbc.connect(f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};DATABASE={db};UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes',timeout=4,autocommit=auto)
  for i in range(90):
   try:admin=connect('master',True);break
   except pyodbc.Error:
    if i%10==0:print('Waiting for SQL Server...',flush=True)
    time.sleep(2)
  require(admin is not None,'SQL startup timeout');major,version,edition=admin.cursor().execute("SELECT CONVERT(int,SERVERPROPERTY('ProductMajorVersion')),CONVERT(nvarchar(100),SERVERPROPERTY('ProductVersion')),CONVERT(nvarchar(100),SERVERPROPERTY('Edition'))").fetchone();require(major==16 and 'Developer' in edition,'SQL Server 2022 Developer required');admin.cursor().execute('CREATE DATABASE WDS_ACI_TEST');admin.close();admin=None
  conn=connect('WDS_ACI_TEST',False);c=conn.cursor();c.execute('SET XACT_ABORT ON');c.execute('SET NOCOUNT ON');conn.commit()
  for path in ddl:
   for batch in path.read_text(encoding='utf8').split('\nGO\n'):
    if batch.strip():c.execute(batch)
  c.executemany('INSERT INTO wds.data_sources(source_id,category,dataset_slug,official_url) VALUES (?,?,?,?)',[(SID,'electric-mobility','aci-fleet','https://aci.gov.it/attivita-e-progetti/studi-e-ricerche/autoritratto/'),(ISTAT,'electric-mobility','aci-fleet/gap-recovery/istat-tax-paid','https://www.istat.it/it/files/2011/03/sommariostatistichestoriche1926-1985_pp201-300.pdf')]);conn.commit()
  spec=[('wds.source_snapshots',PROV,['source_id','snapshot_sha256'],lambda:iter(prov),len(prov)),('wds.aci_snapshot_metadata',META,['source_id','snapshot_sha256'],lambda:iter(meta),len(meta)),('wds.aci_source_sheets',SHEETS,['sheet_id'],lambda:iter(sheets),len(sheets)),('wds.aci_source_rows',ROWS,['sheet_id','row_no'],lambda:records(d/'aci_source_rows.csv.gz'),counts['source_rows']),('wds.aci_stock_matrix_rows',MATRIX,['sheet_id','row_no'],lambda:records(d/'aci_matrix_rows.csv.gz'),counts['matrix_rows']),('wds.vehicle_fleet',FACT,['source_id','fact_id'],lambda:iter(facts),len(facts))]
  proof={table:load(c,conn,table,fields,keys,fac,n) for table,fields,keys,fac,n in spec}
  checks={}
  checks['source_cells']=c.execute('SELECT COUNT_BIG(*) FROM wds.v_aci_source_cells').fetchone()[0];require(checks['source_cells']==counts['source_cells'],'source cell view census')
  checks['matrix_cells']=c.execute('SELECT COUNT_BIG(*) FROM wds.v_aci_fleet_matrix_cells').fetchone()[0];require(checks['matrix_cells']==counts['matrix_cells'],'matrix view census')
  checks['fact_lineage']=c.execute('SELECT COUNT_BIG(*) FROM wds.vehicle_fleet f JOIN wds.source_snapshots s ON f.source_id=s.source_id AND f.source_snapshot_sha256=s.snapshot_sha256').fetchone()[0];require(checks['fact_lineage']==len(facts),'fact lineage')
  checks['sheet_lineage_mismatch']=c.execute('SELECT COUNT_BIG(*) FROM wds.vehicle_fleet f JOIN wds.aci_source_sheets s ON f.source_sheet_id=s.sheet_id WHERE f.source_id<>s.source_id OR f.source_snapshot_sha256<>s.source_snapshot_sha256').fetchone()[0];require(checks['sheet_lineage_mismatch']==0,'fact sheet lineage')
  checks['source_row_payload_mismatch']=c.execute("SELECT COUNT_BIG(*) FROM wds.aci_source_rows WHERE payload_sha256<>LOWER(CONVERT(char(64),HASHBYTES('SHA2_256',CONVERT(varbinary(max),cells_json)),2))").fetchone()[0];require(checks['source_row_payload_mismatch']==0,'source row hash')
  checks['matrix_counts_mismatch']=c.execute('SELECT COUNT_BIG(*) FROM wds.aci_stock_matrix_rows m CROSS APPLY (SELECT COUNT(*) AS n,COUNT(TRY_CONVERT(bigint,JSON_VALUE(j.value,\'$[3]\'))) AS nn FROM OPENJSON(m.measures_json) j) q WHERE q.n<>m.measure_count OR q.nn<>m.numeric_count').fetchone()[0];require(checks['matrix_counts_mismatch']==0,'matrix numeric count')
  expected={(int(r['period_start_year']),int(r['value'])) for r in facts if r['stock_basis']=='owner' and r['geography_level']=='national' and r['vehicle_category'].strip().upper()=='AUTOVETTURE' and r['fuel_label'].strip().upper()=='TOTALE' and r['cell_state']=='numeric'}
  got={tuple(r) for r in c.execute("SELECT observation_year,vehicle_count FROM wds.v_aci_national_passenger_stock WHERE stock_basis='owner' AND UPPER(LTRIM(RTRIM(fuel_label)))='TOTALE'")};require(got==expected and len(got)==24,'national analytical totals')
  hist={(int(r['period_start_year']),int(r['value'])) for r in facts if r['stock_basis']=='historical_as_reported' and r['geography_level']=='national' and r['vehicle_category']=='AUTOVETTURE' and r['cell_state']=='numeric'}
  checks['overlapping_historical_owner_totals']=len(got&hist);require(checks['overlapping_historical_owner_totals']==10,'historical cross-check')
  # Separate stock and flow grains: cross-provider retrospective join, no equality claim.
  c.execute('CREATE TABLE #ember_annual(year int PRIMARY KEY,registrations bigint NOT NULL)');c.executemany('INSERT INTO #ember_annual VALUES (?,?)',list(flows.items()));join_rows={tuple(r) for r in c.execute("SELECT v.observation_year,v.vehicle_count,e.registrations FROM wds.v_aci_national_passenger_stock v JOIN #ember_annual e ON v.observation_year=e.year WHERE v.stock_basis='owner' AND UPPER(LTRIM(RTRIM(v.fuel_label)))='TOTALE'")};expected_join={(y,n,flows[y]) for y,n in expected if y in flows};require(join_rows==expected_join and len(join_rows)==7,'Ember stock/flow join');checks['ember_annual_stock_flow_pairs']=len(join_rows);conn.commit()
  # Test constraint enforcement and rollback on the actual server, not a synthetic mock.
  target=c.execute("SELECT TOP(1) source_id,fact_id,value FROM wds.vehicle_fleet WHERE cell_state='numeric' ORDER BY fact_id").fetchone()
  try:c.execute('UPDATE wds.vehicle_fleet SET value=-1 WHERE source_id=? AND fact_id=?',target[0],target[1]);conn.rollback();raise RuntimeError('invalid negative accepted')
  except pyodbc.Error:conn.rollback()
  require(c.execute('SELECT value FROM wds.vehicle_fleet WHERE source_id=? AND fact_id=?',target[0],target[1]).fetchone()[0]==target[2],'rollback mismatch');checks['negative_mutation_rejected_and_rolled_back']=True
  result={'stage':'real SQL evidence; independent S09 review pending','server_version':version,'server_edition':edition,'docker_image_id':command('docker','image','inspect',image,'--format','{{.Id}}'),'tables':proof,'checks':checks,'exports':manifest['exports'],'archives':actual,'ddl_sha256':{x.name:digest(x) for x in ddl},'runner_sha256':digest(Path(__file__)),'metadata_snapshot_count':len(meta),'persistent_database':False,'stock_flow_join_retrospective':True,'created_utc':dt.datetime.now(dt.timezone.utc).isoformat()};a.evidence.parent.mkdir(parents=True,exist_ok=True);a.evidence.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print('ACI_SQL_PASS',json.dumps(result,separators=(',',':')),flush=True)
 finally:
  if conn:conn.close()
  if admin:admin.close()
  if started:subprocess.run(['docker','rm','-f',name],capture_output=True)
if __name__=='__main__':main()
