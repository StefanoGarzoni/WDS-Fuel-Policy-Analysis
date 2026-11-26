"""Disposable SQL Server 2022 original data proof; never touches an existing DB."""
import collections,csv,datetime as dt,decimal,gzip,json,os,secrets,subprocess,time
from pathlib import Path
from prepare_electricity import HERE,RAW,SHA,SID,URL,COLS,parse,export,require,sha
ROOT=HERE.parents[2]
MASE=ROOT/'01-data-collection/fuel-market/mase-monthly-prices/processed/fuel_prices_monthly_all.csv'
DDL=ROOT/'01-data-collection/database/schema/001_provenance.sql'
FILES=[DDL,HERE/'electricity_prices.sql',HERE/'electricity_prices_view.sql']
def command(*args,env=None):
 p=subprocess.run(args,env=env,capture_output=True,text=True,encoding='utf8',errors='replace');require(p.returncode==0,f'{args[0]} {args[1]} failed: {p.stderr.strip()}');return p.stdout.strip()
def main():
 import pyodbc
 rows,qa=parse();data,qa=export(rows,qa);p=HERE/'processed';stored=(p/'electricity_prices_all.csv.gz').read_bytes();require(sha(gzip.decompress(stored))==qa['csv_sha256'],'stored CSV content mismatch');qa['gzip_sha256']=sha(stored);require(json.loads((p/'source_quality.json').read_text())==qa,'stored QA mismatch')
 mase_bytes=MASE.read_bytes().replace(b"\r\n",b"\n");require(hashlib_git_blob(mase_bytes)=='0bba4a43ce576f79089c01663062ef964eb9dd72','MASE certified CSV changed');mase=[]
 for r in csv.DictReader(mase_bytes.decode('utf-8-sig').splitlines()):
  require(r['country_code']=='IT' and r['frequency']=='month','MASE grain');mase.append((r['country_code'],dt.date.fromisoformat(r['date']),r['fuel_type'],decimal.Decimal(r['retail_price_eur_l'])))
 require(len(mase)==740 and len(set((r[0],r[1],r[2]) for r in mase))==740,'MASE census')
 def is_view(r):return r[2]=='S' and r[3]=='E7000' and r[5]=='KWH' and r[7]=='EUR' and r[6]=='I_TAX' and r[10]>=dt.date(2007,7,1) and r[4] in ('KWH_LT1000','KWH1000-2499','KWH2500-4999','KWH5000-14999','KWH_GE15000','TOT_KWH') and r[13] is not None
 view_expected={(r[0],r[1],r[8],r[9],r[10],r[4],r[6],r[12],r[13]) for r in rows if is_view(r)}
 el={(v[2],v[4]):v[8] for v in view_expected if v[2]=='IT' and v[5]=='KWH2500-4999'}
 joins={(g,d,f,v,el[(g,dt.date(d.year,1 if d.month<=6 else 7,1))]) for g,d,f,v in mase if (g,dt.date(d.year,1 if d.month<=6 else 7,1)) in el}
 require(joins,'no actual MASE overlap');print('PREFLIGHT PASS',len(rows),'cells,',len(view_expected),'view rows,',len(joins),'same-semester MASE pairs',flush=True)
 require('ODBC Driver 18 for SQL Server' in pyodbc.drivers(),'ODBC 18 missing');require(command('docker','info','--format','{{.OSType}}')=='linux','Linux Docker required')
 name='wds-elec-'+secrets.token_hex(5);pwd='Wds!A9'+secrets.token_urlsafe(24);env=os.environ.copy();env['MSSQL_SA_PASSWORD']=pwd;image='mcr.microsoft.com/mssql/server:2022-latest';conn=admin=None;started=False
 try:
  command('docker','run','--rm','-d','--name',name,'-p','127.0.0.1::1433','-e','ACCEPT_EULA=Y','-e','MSSQL_PID=Developer','-e','MSSQL_SA_PASSWORD',image,env=env);started=True
  port=command('docker','port',name,'1433/tcp').splitlines()[0].rsplit(':',1)[1]
  def connect(db,auto):return pyodbc.connect(f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};DATABASE={db};UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes',timeout=4,autocommit=auto)
  for i in range(90):
   try:admin=connect('master',True);break
   except pyodbc.Error:
    if i%10==0:print('Waiting for SQL Server...',flush=True)
    time.sleep(2)
  require(admin is not None,'SQL readiness timeout');major,version,edition=admin.cursor().execute("SELECT CONVERT(int,SERVERPROPERTY('ProductMajorVersion')),CONVERT(nvarchar(100),SERVERPROPERTY('ProductVersion')),CONVERT(nvarchar(100),SERVERPROPERTY('Edition'))").fetchone();require(major==16 and 'Developer' in edition,'Expected SQL Server 2022 Developer');admin.cursor().execute('CREATE DATABASE WDS_ELECTRICITY_TEST');admin.cursor().execute('ALTER DATABASE WDS_ELECTRICITY_TEST SET RECOVERY SIMPLE');admin.close();admin=None
  conn=connect('WDS_ELECTRICITY_TEST',False);cur=conn.cursor();cur.execute('SET ANSI_PADDING ON');cur.execute('SET XACT_ABORT ON')
  for file in FILES:
   print('Applying',file.name,flush=True);cur.execute(file.read_text(encoding='utf8'))
  cur.execute('INSERT INTO wds.data_sources (source_id,category,dataset_slug,official_url) VALUES (?,?,?,?)',SID,'electric-mobility','electricity-prices',URL)
  cur.execute('INSERT INTO wds.source_snapshots (source_id,snapshot_sha256,raw_file_path,retrieved_at,published_at) VALUES (?,?,?,NULL,NULL)',SID,SHA,str(RAW.relative_to(ROOT)).replace('\\','/'))
  conn.commit();expected=set(rows);require(len(expected)==len(rows),'source rows duplicate');fields=','.join('['+c+']' for c in COLS)
  def audit():
   actual={tuple(r) for r in cur.execute('SELECT '+fields+' FROM wds.electricity_prices WHERE source_id=? AND source_snapshot_sha256=?',SID,SHA)};require(actual==expected,f'full field mismatch expected={len(expected)} actual={len(actual)} missing={len(expected-actual)} extra={len(actual-expected)}');return len(actual)
  def load():
   count=cur.execute('SELECT COUNT_BIG(*) FROM wds.electricity_prices WHERE source_id=? AND source_snapshot_sha256=?',SID,SHA).fetchone()[0]
   if count:
    audit();return 0
   cur.fast_executemany=True
   sql='INSERT INTO wds.electricity_prices ('+fields+') VALUES ('+','.join('?' for _ in COLS)+')'
   # Explicit input sizes avoid ODBC inference from NULLs and preserve decimal scale.
   cur.setinputsizes([(pyodbc.SQL_VARCHAR,64,0),(pyodbc.SQL_CHAR,64,0),(pyodbc.SQL_VARCHAR,8,0),(pyodbc.SQL_VARCHAR,32,0),(pyodbc.SQL_VARCHAR,32,0),(pyodbc.SQL_VARCHAR,16,0),(pyodbc.SQL_VARCHAR,16,0),(pyodbc.SQL_VARCHAR,16,0),(pyodbc.SQL_VARCHAR,32,0),(pyodbc.SQL_CHAR,7,0),(pyodbc.SQL_TYPE_DATE,0,0),(pyodbc.SQL_VARCHAR,64,0),(pyodbc.SQL_VARCHAR,16,0),(pyodbc.SQL_DECIMAL,19,4),(pyodbc.SQL_INTEGER,0,0),(pyodbc.SQL_INTEGER,0,0)])
   for i in range(0,len(rows),10000):cur.executemany(sql,rows[i:i+10000])
   cur.fast_executemany=False;cur.setinputsizes([]);audit();return len(rows)
  first=load();conn.commit();second=load();conn.commit();require((first,second)==(239085,0),'load/idempotency');print('SQL LOAD PASS',first,second,flush=True)
  lineage=cur.execute('SELECT COUNT_BIG(*) FROM wds.electricity_prices e JOIN wds.source_snapshots s ON e.source_id=s.source_id AND e.source_snapshot_sha256=s.snapshot_sha256 JOIN wds.data_sources d ON d.source_id=s.source_id').fetchone()[0];require(lineage==len(rows),'lineage mismatch')
  actual_view={tuple(r) for r in cur.execute('SELECT source_id,source_snapshot_sha256,geo,period,period_start,consumption,tax,flag,price_eur_kwh FROM wds.v_household_electricity_eur_kwh')};require(actual_view==view_expected,'analytical view mismatch')
  cur.execute('CREATE TABLE #mase (geo VARCHAR(32) COLLATE Latin1_General_100_BIN2 NOT NULL, period_start DATE NOT NULL, fuel_type VARCHAR(16) NOT NULL, price DECIMAL(19,5) NOT NULL, PRIMARY KEY(geo,period_start,fuel_type))');cur.executemany('INSERT INTO #mase VALUES (?,?,?,?)',mase)
  actual_join={tuple(r) for r in cur.execute("SELECT m.geo,m.period_start,m.fuel_type,m.price,e.price_eur_kwh FROM #mase m JOIN wds.v_household_electricity_eur_kwh e ON e.geo=m.geo AND e.period_start=DATEFROMPARTS(YEAR(m.period_start),CASE WHEN MONTH(m.period_start)<=6 THEN 1 ELSE 7 END,1) AND e.consumption='KWH2500-4999'")};require(actual_join==joins,'MASE join mismatch');conn.commit()
  # Mutation of an existing genuine source cell must fail the idempotent loader's audit.
  cur.execute("UPDATE wds.electricity_prices SET value=value+0.0001 WHERE source_row=(SELECT MIN(source_row) FROM wds.electricity_prices WHERE value IS NOT NULL) AND source_column=(SELECT MIN(source_column) FROM wds.electricity_prices WHERE source_row=(SELECT MIN(source_row) FROM wds.electricity_prices WHERE value IS NOT NULL) AND value IS NOT NULL)")
  try:load()
  except ValueError as exc:require('full field mismatch' in str(exc),'unexpected mutation failure');conn.rollback()
  else:conn.rollback();raise ValueError('mutation not detected')
  audit();conn.commit();evidence={'stage':'real SQL integration evidence; independent S09 review pending','source_sha256':SHA,'csv_sha256':qa['csv_sha256'],'gzip_sha256':qa['gzip_sha256'],'git_base_commit':command('git','-C',str(ROOT),'rev-parse','HEAD'),'sql_server_version':version,'sql_server_edition':edition,'docker_image_id':command('docker','image','inspect',image,'--format','{{.Id}}'),'first_load':first,'second_load':second,'all_fields_verified_twice':True,'lineage_rows':lineage,'view_rows':len(actual_view),'mase_source_csv_sha256':sha(mase_bytes),'mase_monthly_input_rows':len(mase),'same_semester_mase_pairs':len(actual_join),'join_is_retrospective_not_forecasting':True,'mutation_detected_and_rolled_back':True,'persistent_database':False,'ddl_sha256':{f.name:sha(f.read_bytes()) for f in FILES},'script_sha256':{f.name:sha(f.read_bytes()) for f in (HERE/'prepare_electricity.py',Path(__file__))},'created_at_utc':dt.datetime.now(dt.timezone.utc).isoformat()};(p/'sql_integration_evidence.json').write_text(json.dumps(evidence,indent=2,sort_keys=True)+'\n',encoding='utf8');print('ELECTRICITY_SQL_PASS '+json.dumps(evidence,separators=(',',':')),flush=True)
 finally:
  if conn:conn.close()
  if admin:admin.close()
  if started:subprocess.run(['docker','rm','-f',name],capture_output=True)
def hashlib_git_blob(b):
 import hashlib
 return hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()
if __name__=='__main__':main()
