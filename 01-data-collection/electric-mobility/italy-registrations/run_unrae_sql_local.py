#!/usr/bin/env python3
"""Owner proof: replay original ZIPs, compare frozen outputs, test disposable real SQL Server 2022.
Only aggregate evidence and code go in Git; raw and complete derivatives remain local.
"""
import argparse,collections,csv,datetime as dt,hashlib,json,os,secrets,subprocess,sys,time
from decimal import Decimal
from pathlib import Path
from prepare_unrae import FIELDS,META_FIELDS,SID,URL,HERE,sha,require,file_hash,ARCHIVE_HASHES
ROOT=HERE.parents[2]
DDL=(ROOT/'01-data-collection/database/schema/001_provenance.sql',HERE/'unrae_registration_observations.sql',HERE/'unrae_registration_views.sql')
EMBER=ROOT/'01-data-collection/electric-mobility/ev-registrations/raw/monthly_ev_sales.csv'
MASE=ROOT/'01-data-collection/fuel-market/mase-monthly-prices/processed/fuel_prices_monthly_all.csv'
HASHES={'unrae_cells.csv':'d2fecd4fa8e7f860606a7c176780b1a3ff061fa1aec2588f3efb7f117c3a90a8','unrae_snapshots.csv':'87448c5a87fea620af12b9d03698f2d42bc39d6dd3c4434e3e76072f7a03355f'}
LABELS={'Elettriche (BEV)':'Battery electric','Ibride elettriche plug-in (PHEV+REx)':'Plug-in hybrid','Totale ECV (BEV+PHEV+REx)':'Electric vehicle (BEV+PHEV)'}
SCRIPTS=('profile_unrae.py','unrae_cells.py','unrae_annual.py','legacy_profile.py','historical_profile.py','check_source_cells.py','prepare_unrae.py','run_unrae_sql_local.py')
INTS={'page','row_no','column_no','report_year','comparison_year'};DATES={'period_start','period_end','report_month','published_date'}

def command(*args,env=None,check=True):
 p=subprocess.run(args,capture_output=True,text=True,encoding='utf8',errors='replace',env=env)
 if check and p.returncode:raise RuntimeError(f'{args[0]} {args[1]} failed: {p.stderr.strip()}')
 return p.stdout.strip()
def typed(row,fields):
 def val(k):
  v=row[k]
  if v=='':return None
  if k in INTS:return int(v)
  if k in DATES:return dt.date.fromisoformat(v)
  if k=='value':return Decimal(v)
  return v
 return tuple(val(k) for k in fields)
def read_rows(p,fields):
 require(file_hash(p)==HASHES[p.name],'normalized SHA mismatch '+p.name)
 with p.open(encoding='utf8',newline='') as f:
  rr=csv.DictReader(f);require(tuple(rr.fieldnames)==fields,'CSV header');return [dict(zip(fields,typed(r,fields))) for r in rr]
def load_expected(out,ember):
 facts=read_rows(out/'unrae_cells.csv',FIELDS);meta=read_rows(out/'unrae_snapshots.csv',META_FIELDS);require(len(facts)==50755 and len(meta)==199,'census')
 snapshots={r['snapshot_sha256']:r for r in meta};require(len(snapshots)==199 and {r['source_snapshot_sha256'] for r in facts}==set(snapshots),'snapshot mismatch');require(len({r['cell_id'] for r in facts})==len(facts),'cell duplicates')
 require(collections.Counter(r['cell_state'] for r in facts)=={'numeric':49541,'dash':469,'blank':744,'source_error':1},'cell state mismatch')
 require(collections.Counter(r['publication_date_status'] for r in meta)=={'official_article_unique':177,'not_verified':22},'date state mismatch')
 v=[]
 for r in facts:
  if r['family']=='indexed' and r['market_scope']=='whole_market_as_reported' and r['metric']=='monthly_count' and r['period_start']==r['report_month'] and r['cell_state']=='numeric':
   drv='All drivetrains' if r['role']=='market_total' else LABELS.get(r['label'])
   if drv:v.append((r['source_id'],r['source_snapshot_sha256'],r['cell_id'],r['page'],r['geo'],r['period_start'],r['report_month'],drv,r['value'],snapshots[r['source_snapshot_sha256']]['published_date'],r['quality_flag']))
 require(len(v)==464 and len(set(v))==464,'view census')
 require(file_hash(ember)=='3b118fc2f7c5c9016057d7a7d8b80378c2fc43cbf4ef13a87a4e1b77bf0dcad2','Ember original hash mismatch')
 e=[]
 with ember.open(encoding='utf-8-sig',newline='') as f:
  for r in csv.DictReader(f):
   if r['Area']=='Italy' and r['Date'].startswith('2026-') and r['Drivetrain'] in {*LABELS.values(),'All drivetrains'}:e.append((dt.date.fromisoformat(r['Date']),r['Drivetrain'],int(r['Registrations'])))
 v26=[x for x in v if x[5].year==2026];require(len(v26)==len(e)==40 and {(x[5],x[7],x[8]) for x in v26}==set(e),'Ember comparison mismatch');return facts,meta,v,e

def sql_test(facts,meta,expected_view,ember):
 import pyodbc
 require('ODBC Driver 18 for SQL Server' in pyodbc.drivers(),'ODBC Driver 18 missing');require(command('docker','info','--format','{{.OSType}}')=='linux','Linux Docker required')
 mase_bytes=MASE.read_bytes().replace(b'\r\n',b'\n');require(sha(mase_bytes)=='2ee56b6032567a65d3535fef7a7ad0bfc2409c11d9d74d9939b364b2728714dd','MASE CSV hash mismatch')
 mase=[(r['country_code'],dt.date.fromisoformat(r['date']),r['fuel_type'],Decimal(r['retail_price_eur_l'])) for r in csv.DictReader(mase_bytes.decode('utf8').splitlines())];require(len(mase)==740 and len({r[:3] for r in mase})==740,'MASE input census')
 expected_join={(x[2],x[5],x[7],x[8],m[2],m[3]) for x in expected_view if x[5].year==2026 for m in mase if (x[4],x[5])==m[:2]};require(expected_join,'MASE join empty')
 pwd='Wds!A9'+secrets.token_urlsafe(24);name='wds-unrae-'+secrets.token_hex(5);image='mcr.microsoft.com/mssql/server:2022-latest';env=os.environ.copy();env['MSSQL_SA_PASSWORD']=pwd;admin=conn=None;started=False
 try:
  command('docker','run','--rm','-d','--name',name,'-p','127.0.0.1::1433','-e','ACCEPT_EULA=Y','-e','MSSQL_PID=Developer','-e','MSSQL_SA_PASSWORD',image,env=env);started=True
  port=command('docker','port',name,'1433/tcp').splitlines()[0].rsplit(':',1)[1]
  def connect(db,auto):return pyodbc.connect(f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};DATABASE={db};UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes',timeout=4,autocommit=auto)
  for i in range(90):
   try:admin=connect('master',True);break
   except pyodbc.Error:
    if i%10==0:print('Waiting for SQL Server...',flush=True)
    time.sleep(2)
  require(admin is not None,'SQL startup timeout');major,version,edition=admin.cursor().execute("SELECT CONVERT(int,SERVERPROPERTY('ProductMajorVersion')),CONVERT(nvarchar(100),SERVERPROPERTY('ProductVersion')),CONVERT(nvarchar(100),SERVERPROPERTY('Edition'))").fetchone();require(major==16 and 'Developer' in edition,'Expected SQL Server 2022 Developer');admin.cursor().execute('CREATE DATABASE WDS_UNRAE_TEST');admin.close();admin=None
  conn=connect('WDS_UNRAE_TEST',False);c=conn.cursor();c.execute('SET XACT_ABORT ON');c.execute('SET ANSI_PADDING ON')
  for p in DDL:print('Applying',p.name,flush=True);c.execute(p.read_text(encoding='utf8'))
  c.execute('INSERT INTO wds.data_sources (source_id,category,dataset_slug,official_url) VALUES (?,?,?,?)',SID,'electric-mobility','italy-registrations',URL)
  prov=[]
  for r in meta:
   received=dt.datetime.fromisoformat(r['retrieved_at']).astimezone(dt.timezone.utc).replace(tzinfo=None,microsecond=0) if r['retrieved_at'] else None
   pub=dt.datetime.combine(r['published_date'],dt.time()) if r['published_date'] else None
   prov.append((SID,r['snapshot_sha256'],r['archive_name']+'!'+r['member_path'],received,pub))
  c.executemany('INSERT INTO wds.source_snapshots (source_id,snapshot_sha256,raw_file_path,retrieved_at,published_at) VALUES (?,?,?,?,?)',prov);conn.commit()
  require({tuple(r) for r in c.execute('SELECT source_id,snapshot_sha256,raw_file_path,retrieved_at,published_at FROM wds.source_snapshots')}==set(prov),'provenance mismatch')
  widths={'source_id':64,'source_snapshot_sha256':64,'snapshot_sha256':64,'cell_id':64,'archive_sha256':64,'archive_name':128,'member_path':160,'url':1000,'retrieved_at':40,'publication_date_status':40,'family':16,'table_key':64,'geo':2,'market_scope':40,'source_heading':255,'label':100,'role':32,'parent_label':100,'metric':64,'original_token':64,'cell_state':16,'bbox':128,'quality_flag':128}
  wide={'archive_name','member_path','url','source_heading','label','parent_label','original_token'}
  def sizes(fields):return [(pyodbc.SQL_INTEGER,0,0) if k in INTS else (pyodbc.SQL_TYPE_DATE,0,0) if k in DATES else (pyodbc.SQL_DECIMAL,19,4) if k=='value' else (pyodbc.SQL_WVARCHAR if k in wide else pyodbc.SQL_VARCHAR,widths[k],0) for k in fields]
  def audit(table,fields,expected):
   actual={tuple(r) for r in c.execute('SELECT '+','.join('['+k+']' for k in fields)+' FROM '+table)};require(actual==expected,'full field mismatch '+table+' '+str((len(actual),len(expected),len(expected-actual),len(actual-expected))));return len(actual)
  def load(table,fields,rows):
   expected={tuple(r[k] for k in fields) for r in rows};require(len(expected)==len(rows),'duplicate record')
   if c.execute('SELECT COUNT_BIG(*) FROM '+table).fetchone()[0]:audit(table,fields,expected);return 0
   c.fast_executemany=True;c.setinputsizes(sizes(fields));statement='INSERT INTO '+table+' ('+','.join('['+k+']' for k in fields)+') VALUES ('+','.join('?' for k in fields)+')';ordered=[tuple(r[k] for k in fields) for r in rows]
   for i in range(0,len(ordered),1000):c.executemany(statement,ordered[i:i+1000])
   c.fast_executemany=False;c.setinputsizes([]);audit(table,fields,expected);return len(rows)
  tables={}
  for table,fields,rows in [('wds.unrae_report_snapshots',META_FIELDS,meta),('wds.unrae_registration_observations',FIELDS,facts)]:
   n1=load(table,fields,rows);conn.commit();n2=load(table,fields,rows);conn.commit();require((n1,n2)==(len(rows),0),'idempotence');tables[table]={'first_load':n1,'second_load':n2,'all_fields_verified_twice':True};print('SQL LOAD PASS',table,n1,n2,flush=True)
  lineage=c.execute('SELECT COUNT_BIG(*) FROM wds.unrae_registration_observations o JOIN wds.unrae_report_snapshots r ON r.source_id=o.source_id AND r.snapshot_sha256=o.source_snapshot_sha256 JOIN wds.source_snapshots s ON s.source_id=r.source_id AND s.snapshot_sha256=r.snapshot_sha256 JOIN wds.data_sources d ON d.source_id=s.source_id').fetchone()[0];require(lineage==50755,'lineage mismatch')
  view_fields='source_id,source_snapshot_sha256,cell_id,page,geo,period_start,report_month,drivetrain,registrations,published_date,quality_flag';view={tuple(r) for r in c.execute('SELECT '+view_fields+' FROM wds.v_unrae_monthly_ev_counts')};require(view==set(expected_view),'SQL view mismatch')
  collations=dict(c.execute("SELECT name,collation_name FROM sys.columns WHERE object_id=OBJECT_ID(N'wds.v_unrae_monthly_ev_counts') AND name IN ('drivetrain','geo')").fetchall());require(collations=={'drivetrain':'Latin1_General_100_BIN2','geo':'Latin1_General_100_BIN2'},'view join collation mismatch '+str(collations));print('SQL COLLATION PASS',collations,flush=True)
  c.execute('CREATE TABLE #ember (period_start DATE NOT NULL, drivetrain NVARCHAR(80) COLLATE Latin1_General_100_BIN2 NOT NULL, registrations BIGINT NOT NULL, PRIMARY KEY(period_start,drivetrain))');c.executemany('INSERT INTO #ember VALUES (?,?,?)',ember)
  ev={tuple(r) for r in c.execute("SELECT v.period_start,v.drivetrain,v.registrations,e.registrations FROM wds.v_unrae_monthly_ev_counts v JOIN #ember e ON e.period_start=v.period_start AND e.drivetrain=v.drivetrain WHERE YEAR(v.period_start)=2026")};require(ev=={(d,k,n,n) for d,k,n in ember},'Ember SQL comparison')
  c.execute('CREATE TABLE #mase (geo CHAR(2) COLLATE Latin1_General_100_BIN2 NOT NULL, period_start DATE NOT NULL, fuel_type VARCHAR(16) NOT NULL, price DECIMAL(19,5) NOT NULL, PRIMARY KEY(geo,period_start,fuel_type))');c.executemany('INSERT INTO #mase VALUES (?,?,?,?)',mase)
  actual_join={tuple(r) for r in c.execute('SELECT v.cell_id,v.period_start,v.drivetrain,v.registrations,m.fuel_type,m.price FROM wds.v_unrae_monthly_ev_counts v JOIN #mase m ON m.geo=v.geo AND m.period_start=v.period_start WHERE YEAR(v.period_start)=2026')};require(actual_join==expected_join,'MASE SQL join mismatch');conn.commit()
  c.execute("UPDATE wds.unrae_registration_observations SET value=value+1 WHERE cell_id=(SELECT MIN(cell_id) FROM wds.unrae_registration_observations WHERE cell_state='numeric')")
  try:load('wds.unrae_registration_observations',FIELDS,facts)
  except ValueError as exc:require('full field mismatch' in str(exc),'unexpected mutation failure');conn.rollback()
  else:conn.rollback();raise ValueError('mutation not detected')
  audit('wds.unrae_registration_observations',FIELDS,{tuple(r[k] for k in FIELDS) for r in facts});conn.commit()
  return {'sql_server_version':version,'sql_server_edition':edition,'docker_image_id':command('docker','image','inspect',image,'--format','{{.Id}}'),'tables':tables,'lineage_rows':lineage,'view_rows':len(view),'view_join_collations':collations,'ember_2026_exact_matches':len(ev),'mase_monthly_input_rows':len(mase),'mase_2026_pairs':len(actual_join),'mase_source_csv_sha256':sha(mase_bytes),'mutation_detected_and_rolled_back':True,'persistent_database':False,'joins_retrospective_not_forecasting':True}
 finally:
  if conn:conn.close()
  if admin:admin.close()
  if started:subprocess.run(['docker','rm','-f',name],capture_output=True)

def validate_resume(archives,out):
 require(archives is not None and len(archives)==4,'four original archives required for resume')
 actual={p.name:file_hash(p) for p in archives};require(tuple(actual.values())==ARCHIVE_HASHES,'original archive SHA mismatch during resume')
 qa=json.loads((out/'normalization_qa.json').read_text(encoding='utf8'))
 require(qa['archives']==actual,'normalization archive lineage mismatch')
 require(qa['exports']=={n:{'rows':50755 if n=='unrae_cells.csv' else 199,'sha256':h} for n,h in HASHES.items()},'normalization QA export mismatch')
 require(qa['physical_review']['nonblank_token_matches']==50011 and qa['physical_review']['physical_word_reuse']==0,'physical QA mismatch')
 # The next load_expected call independently verifies both actual CSV SHA-256 values and exact cross-source data.
 print('RESUME ARCHIVES AND NORMALIZATION QA PASS',flush=True)

def main():
 p=argparse.ArgumentParser();p.add_argument('--archives',nargs=4,type=Path);p.add_argument('--out',type=Path,required=True);p.add_argument('--ember',type=Path,default=EMBER);p.add_argument('--preflight-only',action='store_true');p.add_argument('--use-normalized',action='store_true');a=p.parse_args()
 if not a.use_normalized:
  require(a.archives is not None,'archives required');require(not a.out.exists(),'output directory already exists');subprocess.run([sys.executable,str(HERE/'prepare_unrae.py'),'--archives',*map(str,a.archives),'--ember',str(a.ember),'--out',str(a.out)],check=True)
 else:validate_resume(a.archives,a.out)
 facts,meta,view,ember=load_expected(a.out,a.ember);print('PREFLIGHT PASS',len(facts),'cells',len(meta),'snapshots',len(view),'view rows',len(ember),'Ember matches',flush=True)
 if a.preflight_only:return
 proof=sql_test(facts,meta,view,ember);proof.update(stage='real SQL evidence; independent S09 review pending',created_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),git_base_commit=command('git','-C',str(ROOT),'rev-parse','HEAD'),normalization_mode='verified_previous_owner_replay' if a.use_normalized else 'fresh_original_archive_replay',archive_sha256={p.name:file_hash(p) for p in a.archives},exports=HASHES,ddl_sha256={p.name:file_hash(p) for p in DDL},script_sha256={n:file_hash(HERE/n) for n in SCRIPTS})
 q=HERE/'processed';q.mkdir(exist_ok=True);(q/'sql_integration_evidence.json').write_text(json.dumps(proof,indent=2,sort_keys=True)+'\n',encoding='utf8');print('UNRAE_SQL_PASS '+json.dumps(proof,separators=(',',':')),flush=True)
if __name__=='__main__':main()
