"""Real SQL Server 2022 disposable original-source proof; no existing DB touched."""
import collections,csv,datetime as dt,gzip,json,os,secrets,subprocess,time
from decimal import Decimal
from prepare_ember import HERE,ROOT,SID,URL,PINS,SC,FC,outputs,require,sha
MASE=ROOT/'01-data-collection/fuel-market/mase-monthly-prices/processed/fuel_prices_monthly_all.csv'
FILES=[ROOT/'01-data-collection/database/schema/001_provenance.sql',HERE/'ev_registrations.sql',HERE/'ev_fleet_impact.sql',HERE/'ev_registrations_view.sql']
def command(*args,env=None):
 p=subprocess.run(args,env=env,capture_output=True,text=True,encoding='utf8',errors='replace');require(p.returncode==0,f'{args[0]} {args[1]} failed: {p.stderr.strip()}');return p.stdout.strip()
def preflight():
 s,f,q,files=outputs();p=HERE/'processed';stored=json.loads((p/'source_quality.json').read_text(encoding='utf8'))
 for n,b in files.items():
  actual=(p/n).read_bytes();require(gzip.decompress(actual)==gzip.decompress(b),'export mismatch '+n);q['exports'][n]['gzip_sha256']=sha(actual)
 require(q==stored,'QA mismatch');mase_bytes=MASE.read_bytes().replace(b'\r\n',b'\n');require(sha(mase_bytes)=='2ee56b6032567a65d3535fef7a7ad0bfc2409c11d9d74d9939b364b2728714dd','certified MASE changed');mase=[(r['country_code'],dt.date.fromisoformat(r['date']),r['fuel_type'],Decimal(r['retail_price_eur_l'])) for r in csv.DictReader(mase_bytes.decode('utf8').splitlines())];require(len(mase)==740 and len({r[:3] for r in mase})==740,'MASE census')
 bykey={(r[3],r[6],r[8]):r for r in s};view={(r[0],r[1],r[3],r[4],r[5],r[27],r[10],bykey[(r[3],r[6],'All drivetrains')][10],r[13]) for r in s if r[7]=='Monthly' and r[8]=='Electric vehicle (BEV+PHEV)'};italy={r[5]:r for r in view if r[3]=='ITA'};joins={(g,d,fuel,p,italy[d][6],italy[d][7],italy[d][8]) for g,d,fuel,p in mase if g=='IT' and d in italy};latest={}
 for r in s:latest[r[3]]=max(latest.get(r[3],r[6]),r[6])
 require(len(view)==6355 and len(joins)>0 and all(latest[r[3]]==r[6] for r in f),'join census');print('PREFLIGHT PASS',len(s),'sales',len(f),'fleet',len(view),'view',len(joins),'MASE pairs',flush=True);return s,f,q,mase,view,joins,latest

def main():
 import pyodbc
 s,f,q,mase,view,joins,latest=preflight();require('ODBC Driver 18 for SQL Server' in pyodbc.drivers(),'ODBC 18 missing');require(command('docker','info','--format','{{.OSType}}')=='linux','Linux Docker required');name='wds-ember-'+secrets.token_hex(5);pwd='Wds!A9'+secrets.token_urlsafe(24);env=os.environ.copy();env['MSSQL_SA_PASSWORD']=pwd;image='mcr.microsoft.com/mssql/server:2022-latest';conn=admin=None;started=False
 try:
  command('docker','run','--rm','-d','--name',name,'-p','127.0.0.1::1433','-e','ACCEPT_EULA=Y','-e','MSSQL_PID=Developer','-e','MSSQL_SA_PASSWORD',image,env=env);started=True;port=command('docker','port',name,'1433/tcp').splitlines()[0].rsplit(':',1)[1]
  def connect(db,auto):return pyodbc.connect(f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};DATABASE={db};UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes',timeout=4,autocommit=auto)
  for i in range(90):
   try:admin=connect('master',True);break
   except pyodbc.Error:
    if i%10==0:print('Waiting for SQL Server...',flush=True)
    time.sleep(2)
  require(admin is not None,'SQL readiness timeout');major,version,edition=admin.cursor().execute("SELECT CONVERT(int,SERVERPROPERTY('ProductMajorVersion')),CONVERT(nvarchar(100),SERVERPROPERTY('ProductVersion')),CONVERT(nvarchar(100),SERVERPROPERTY('Edition'))").fetchone();require(major==16 and 'Developer' in edition,'Expected SQL Server 2022 Developer');admin.cursor().execute('CREATE DATABASE WDS_EMBER_TEST');admin.close();admin=None;conn=connect('WDS_EMBER_TEST',False);cur=conn.cursor();cur.execute('SET ANSI_PADDING ON; SET XACT_ABORT ON;')
  for file in FILES:print('Applying',file.name,flush=True);cur.execute(file.read_text(encoding='utf8'))
  cur.execute('INSERT INTO wds.data_sources (source_id,category,dataset_slug,official_url) VALUES (?,?,?,?)',SID,'electric-mobility','ev-registrations',URL)
  for n,h in PINS.items():cur.execute('INSERT INTO wds.source_snapshots (source_id,snapshot_sha256,raw_file_path,retrieved_at,published_at) VALUES (?,?,?,NULL,NULL)',SID,h,(HERE/'raw'/n).relative_to(ROOT).as_posix())
  conn.commit()
  def sizes(cols):
   ints={'source_row','registrations','yoy_change','ytd_registrations','rolling3_registrations','rolling12_registrations','fleet_vehicles'};dates={'source_date','period_start','latest_date'};bits={'is_aggregate','eu_member','oecd_member','g20_member','g7_member','asean_member'};decs={'yoy_pct','share_pct','ytd_share_pct','rolling3_share_pct','rolling12_share_pct','electricity_gwh_year','oil_kboe_year','oil_value_musd_year','brent_usd_bbl'};strings={'source_id':64,'source_snapshot_sha256':64,'area':100,'iso3':3,'area_type':32,'frequency':16,'drivetrain':80,'continent':50,'ember_region':80}
   return [(pyodbc.SQL_BIGINT,0,0) if c in ints else (pyodbc.SQL_TYPE_DATE,0,0) if c in dates else (pyodbc.SQL_BIT,0,0) if c in bits else (pyodbc.SQL_DECIMAL,19,2) if c in decs else (pyodbc.SQL_WVARCHAR,strings[c],0) for c in cols]
  tables=[('wds.ev_registrations',SC,s),('wds.ev_fleet_impact',FC,f)];proof={}
  def audit(table,cols,rows):
   fields=','.join('['+c+']' for c in cols);actual=[tuple(r) for r in cur.execute('SELECT '+fields+' FROM '+table+' WHERE source_id=? AND source_snapshot_sha256=?',SID,rows[0][1])];require(len(actual)==len(rows) and set(actual)==set(rows),'full field mismatch '+table);return len(actual)
  def load(table,cols,rows):
   count=cur.execute('SELECT COUNT_BIG(*) FROM '+table+' WHERE source_id=? AND source_snapshot_sha256=?',SID,rows[0][1]).fetchone()[0]
   if count:audit(table,cols,rows);return 0
   fields=','.join('['+c+']' for c in cols);cur.fast_executemany=True;cur.setinputsizes(sizes(cols));sql='INSERT INTO '+table+' ('+fields+') VALUES ('+','.join('?' for _ in cols)+')'
   for i in range(0,len(rows),5000):cur.executemany(sql,rows[i:i+5000])
   cur.fast_executemany=False;cur.setinputsizes([]);audit(table,cols,rows);return len(rows)
  for t,c,r in tables:
   first=load(t,c,r);conn.commit();second=load(t,c,r);conn.commit();require((first,second)==(len(r),0),'idempotence');lineage=cur.execute('SELECT COUNT_BIG(*) FROM '+t+' e JOIN wds.source_snapshots s ON s.source_id=e.source_id AND s.snapshot_sha256=e.source_snapshot_sha256 JOIN wds.data_sources d ON d.source_id=s.source_id').fetchone()[0];require(lineage==len(r),'lineage');proof[t]={'first_load':first,'second_load':second,'all_fields_verified_twice':True,'lineage_rows':lineage};print('SQL LOAD PASS',t,first,second,flush=True)
  actual=[tuple(r) for r in cur.execute('SELECT source_id,source_snapshot_sha256,area,iso3,area_type,period_start,ev_registrations,total_registrations,ev_share_pct FROM wds.v_ember_monthly_ev_share')];require(len(actual)==len(view) and set(actual)==view,'view mismatch')
  cur.execute('CREATE TABLE #mase (geo VARCHAR(2) NOT NULL, period_start DATE NOT NULL, fuel_type VARCHAR(16) NOT NULL, price DECIMAL(19,5) NOT NULL, PRIMARY KEY(geo,period_start,fuel_type))');cur.executemany('INSERT INTO #mase VALUES (?,?,?,?)',mase)
  actual_join=[tuple(r) for r in cur.execute("SELECT m.geo,m.period_start,m.fuel_type,m.price,e.ev_registrations,e.total_registrations,e.ev_share_pct FROM #mase m JOIN wds.v_ember_monthly_ev_share e ON e.iso3='ITA' AND m.geo='IT' AND e.period_start=m.period_start")];require(len(actual_join)==len(joins) and set(actual_join)==joins,'MASE join mismatch')
  actual_fleet=[tuple(r) for r in cur.execute('SELECT f.area,f.latest_date,MAX(e.source_date) FROM wds.ev_fleet_impact f JOIN wds.ev_registrations e ON f.source_id=e.source_id AND f.area=e.area AND f.area_type=e.area_type WHERE f.source_snapshot_sha256=? AND e.source_snapshot_sha256=? GROUP BY f.area,f.latest_date',PINS['monthly_ev_fleet_impact.csv'],PINS['monthly_ev_sales.csv'])];require(len(actual_fleet)==len(f) and set(actual_fleet)=={(r[3],r[6],latest[r[3]]) for r in f},'fleet latest-date link');conn.commit()
  for t,c,r in tables:
   field='registrations' if t.endswith('registrations') else 'fleet_vehicles';cur.execute('UPDATE '+t+' SET '+field+'='+field+'+1 WHERE source_row=2 AND source_snapshot_sha256=?',r[0][1]);require(cur.rowcount==1,'mutation rowcount')
   try:load(t,c,r)
   except ValueError as exc:require('full field mismatch' in str(exc),'unexpected mutation failure');conn.rollback()
   else:conn.rollback();raise ValueError('mutation undetected')
   audit(t,c,r);conn.commit();proof[t]['mutation_detected_and_rolled_back']=True
  evidence={'stage':'real SQL integration evidence; independent S09 review pending','source_sha256':PINS,'exports':q['exports'],'git_base_commit':command('git','-C',str(ROOT),'rev-parse','HEAD'),'sql_server_version':version,'sql_server_edition':edition,'docker_image_id':command('docker','image','inspect',image,'--format','{{.Id}}'),'tables':proof,'view_rows':len(actual),'fleet_latest_date_matches':len(actual_fleet),'mase_monthly_input_rows':len(mase),'same_month_mase_pairs':len(actual_join),'mase_source_csv_sha256':'2ee56b6032567a65d3535fef7a7ad0bfc2409c11d9d74d9939b364b2728714dd','join_is_retrospective_not_forecasting':True,'persistent_database':False,'ddl_sha256':{x.name:sha(x.read_bytes()) for x in FILES},'script_sha256':{x.name:sha(x.read_bytes()) for x in (HERE/'prepare_ember.py',HERE/'run_ember_sql_local.py')},'created_at_utc':dt.datetime.now(dt.timezone.utc).isoformat()};(HERE/'processed/sql_integration_evidence.json').write_text(json.dumps(evidence,indent=2,sort_keys=True)+'\n',encoding='utf8');print('EMBER_SQL_PASS '+json.dumps(evidence,separators=(',',':')),flush=True)
 finally:
  if conn:conn.close()
  if admin:admin.close()
  if started:subprocess.run(['docker','rm','-f',name],capture_output=True)
if __name__=='__main__':main()
