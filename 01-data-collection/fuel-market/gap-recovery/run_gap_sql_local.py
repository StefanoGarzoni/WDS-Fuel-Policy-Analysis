#!/usr/bin/env python3
"""Verify base+recovery on disposable real SQL Server 2022. No Actions or persistent DB."""
import argparse,calendar,collections,csv,datetime as dt,gzip,hashlib,io,json,os,secrets,subprocess,sys,time,zipfile
from decimal import Decimal
from pathlib import Path
SHA=lambda b:hashlib.sha256(b).hexdigest()
ARCHIVE_SHA='2013a6f03188f42d2a62b604a70cf8e4695ac36c90823f8656c90d7dd72c3375'
BASE_SHA='ce236d714fa0d67cfba20f9ceb2441bced85a74dade049cc093a8ec0056fbc9d'
ARCHIVE_COMMIT='9cdd2804edeac8c4aa2e7a49238c847a6254ae41'
NEWCOLS=('observation_id','source_id','source_snapshot_sha256','source_archive_sha256','dataset','series','product','market','service','network','measure_basis','delivery_basis','frequency','period_start','period_end','unit','value','original_unit','original_text','original_label','source_path','source_url','report_label','publication_vintage','pdf_page','locator')
GROUPCOLS=('source_id','series','product','market','service','network','measure_basis','delivery_basis','frequency','period_start','period_end','unit')
EXPORTS={'figisc_historical_observations.csv.gz':(3016,'9686bb867128f50326f0c4df6dcaa31114ee93bb6725d1e69d01412faad4779a'),'recovered_wholesale.csv.gz':(3233,'71a49a78884ff2e5c3eb9a903d5a242804535f8a1908363f8ca2ee40878d2fe9'),'recovered_margin.csv.gz':(3898,'c3303b109707d26b891ef23c2a159fc26a624530262289327500cd87249523a7')}
FUEL=Path('01-data-collection/fuel-market'); REC=FUEL/'gap-recovery'/'recovery_20261125';DDL=Path('01-data-collection/database/schema')
SIDS={'wholesale':'FUEL_MARKET__REFINED_WHOLESALE','margin':'FUEL_MARKET__RETAIL_MARGINS'}
NAMES=['001_provenance.sql','026_reported_fuel_market_observations.sql','027_reported_fuel_market_views.sql','028_reported_fuel_market_recovery.sql','029_reported_fuel_market_recovery_views.sql']

def require(ok,msg):
 if not ok:raise ValueError(msg)
def command(*args,env=None,check=True):
 p=subprocess.run(args,env=env,text=True,encoding='utf8',errors='replace',capture_output=True)
 if check and p.returncode:raise RuntimeError(f'{args[0]} {args[1]} failed: {p.stderr.strip()}')
 return p

def normalize_national(r):
 r['network']='not_specified';r['delivery_basis']='CIF' if r['dataset']=='wholesale' else 'not_applicable'
 r['measure_basis']='CIF MED; source grade unspecified' if r['dataset']=='wholesale' else 'published gross distribution margin' if r['series']=='FIGISC_MONTHLY_GROSS_MARGIN' else 'published industrial residual';r['publication_vintage']=r['report_label']

def original_num(s):return Decimal(s.replace('.','').replace(',','.')) if ',' in s else Decimal(s)
def valid_period(r):
 a,b=r['period_start'],r['period_end'];g=r['frequency'];return a.day==1 and b.day==calendar.monthrange(b.year,b.month)[1] and ((g=='M' and a.year==b.year and a.month==b.month) or (g=='Y' and a.year==b.year and a.month==1 and b.month==12) or (g=='PARTIAL_Y' and a.year==b.year and a.month==1 and b.month<12) or (g=='Q' and a.year==b.year and a.month in (1,4,7,10) and b.month==a.month+2))

def preflight_recovery(archive,folder):
 with archive.open('rb') as f:require(hashlib.file_digest(f,'sha256').hexdigest()==ARCHIVE_SHA,'Recovery archive SHA mismatch')
 with zipfile.ZipFile(archive) as z:
  require(z.testzip() is None,'ZIP CRC failure'); checks=dict((p,h) for h,p in (s.split('  ',1) for s in z.read('SHA256SUMS.txt').decode().splitlines()));require(len(checks)==189 and set(checks)==set(z.namelist())-{'SHA256SUMS.txt'},'Recovery checksum inventory mismatch')
  require(all(SHA(z.read(p))==h for p,h in checks.items()),'Recovery internal SHA mismatch');manifest=json.loads(z.read('manifest.json'));require(manifest['base_archive_sha256']==BASE_SHA,'Base archive identity mismatch')
  fs=[(j['id'],f) for j in manifest['jobs'] for f in j['files']];require(len(fs)==188,'Manifest member count mismatch');meta={f['sha256']:(job,f) for job,f in fs if f['kind']=='pdf'};require(len(meta)==145,'PDF inventory mismatch')
  for _,f in fs:require(f['relative_path'] in checks and checks[f['relative_path']]==f['sha256'] and z.getinfo(f['relative_path']).file_size==f['size_bytes'],'Manifest source mismatch')
 rows=[];hashes={};ids=set();cells=set()
 for name,(expected,sha) in EXPORTS.items():
  b=(folder/name).read_bytes();require(SHA(b)==sha,'Candidate export SHA mismatch '+name);raw=gzip.decompress(b);rr=list(csv.DictReader(io.StringIO(raw.decode('utf8'))));require(len(rr)==expected,'Candidate count mismatch');hashes[name]={'rows':len(rr),'gzip_sha256':SHA(b),'csv_sha256':SHA(raw)}
  for r in rr:
   sh=r['source_sha256'];require(sh in meta,'Source not in original archive');job,m=meta[sh];require((job,m['relative_path'],m['final_url'])==(r['report_label'],r['source_path'],r['source_url']),'Source provenance mismatch')
   require(r['source_id']==SIDS[r['dataset']],'Dataset ID mismatch');val=original_num(r['original_text']);require(Decimal(r['value'])==(val/1000 if r['original_unit']=='EUR/klt' else val),'Original value conversion mismatch');require((r['original_unit'],r['unit'])==('EUR/klt','EUR/L') or r['original_unit']==r['unit'],'Original unit conversion mismatch')
   page=int(r['pdf_page']);cell=(sh,page,r['locator']);require(page>0 and cell not in cells and r['observation_id'] not in ids,'Source cell duplicate or invalid');cells.add(cell);ids.add(r['observation_id'])
   if name.startswith('figisc'):
    # Earlier national extractor hashes its exact original key and period token.
    token=r['locator'].split(':')[-2];key=[sh,page,r['locator'],r['series'],r['product'],token,r['original_unit']];digest=SHA(json.dumps(key,separators=(',',':')).encode());normalize_national(r)
   else:
    key=[sh,page,r['locator'],r['series'],r['product'],r['period_start'],r['period_end'],r['unit'],r['service'],r['network'],r['measure_basis'],r['delivery_basis']];digest=SHA(json.dumps(key,ensure_ascii=False,separators=(',',':')).encode())
   require(digest==r['observation_id'],'Observation ID mismatch');r.update(source_snapshot_sha256=sh,source_archive_sha256=ARCHIVE_SHA,pdf_page=page,value=Decimal(r['value']),period_start=dt.date.fromisoformat(r['period_start']),period_end=dt.date.fromisoformat(r['period_end']));require(valid_period(r),'Invalid period');rows.append(r)
 require(len(rows)==10147 and collections.Counter(r['dataset'] for r in rows)=={'wholesale':5495,'margin':4652},'Recovery totals mismatch');require(len({(r['source_id'],r['source_snapshot_sha256']) for r in rows})==153,'Recovery source snapshot count mismatch')
 return rows,{h:f for h,(_,f) in meta.items()},hashes

def base_extended(r):
 a=dict(r);s=r['series'];a.update(network='not_specified',measure_basis='CIF MED 10ppm' if s.startswith('MIMIT_') and s.endswith('_CIF_MED') else 'gross theoretical distribution' if s.startswith('MIMIT_') and s.endswith('_THEORETICAL_MARGIN') else 'not_specified',delivery_basis='CIF' if s.startswith('MIMIT_') and s.endswith('_CIF_MED') else 'not_applicable' if r['dataset']=='margin' else 'not_specified',source_archive_sha256=BASE_SHA,publication_vintage=r['report_label'],original_unit=None)
 return a

def expected_groups(rows):
 groups=collections.defaultdict(list)
 for r in rows:groups[tuple(r[k] for k in GROUPCOLS)].append(r['value'])
 return {k+(len(v),min(v),max(v),min(v) if min(v)==max(v) else None) for k,v in groups.items()}
PAIR={'MIMIT_MONTHLY_CIF_MED':'MIMIT_MONTHLY_THEORETICAL_MARGIN','FIGISC_MONTHLY_CIF_MED_COMPONENT':'FIGISC_MONTHLY_GROSS_MARGIN','FIGISC_ANNUAL_CIF_MED_COMPONENT':'FIGISC_ANNUAL_INDUSTRIAL_MARGIN'}
def expected_pairs(rows):
 keys=('source_snapshot_sha256','product','period_start','period_end','frequency','service','network','unit');m=collections.defaultdict(list)
 for r in rows:
  if r['series'] in PAIR.values():m[(r['series'],)+tuple(r[k] for k in keys)].append(r)
 result=set()
 for q in rows:
  if q['series'] not in PAIR or q['unit']!='EUR/L':continue
  for r in m[(PAIR[q['series']],)+tuple(q[k] for k in keys)]:result.add((q['observation_id'],r['observation_id'],q['source_snapshot_sha256'],q['product'],q['period_start'],q['period_end'],q['series'],r['series'],q['value'],r['value']))
 return result

def run_sql(root,base,base_meta,base_cols,new,meta):
 import pyodbc
 require('ODBC Driver 18 for SQL Server' in pyodbc.drivers(),'ODBC 18 missing');require(command('docker','info','--format','{{.OSType}}').stdout.strip()=='linux','Linux Docker required')
 name='wds-gap-'+secrets.token_hex(5);password='Wds!A9'+secrets.token_urlsafe(24);env=os.environ.copy();env['MSSQL_SA_PASSWORD']=password;image='mcr.microsoft.com/mssql/server:2022-latest';conn=admin=None
 try:
  p=command('docker','run','--rm','-d','--name',name,'-p','127.0.0.1::1433','-e','ACCEPT_EULA=Y','-e','MSSQL_PID=Developer','-e','MSSQL_SA_PASSWORD',image,env=env,check=False)
  if p.returncode:raise RuntimeError('Docker start failed: '+p.stderr.replace(password,'[REDACTED]'))
  port=command('docker','port',name,'1433/tcp').stdout.strip().splitlines()[0].rsplit(':',1)[1]
  def connect(db,auto):return pyodbc.connect(f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};DATABASE={db};UID=sa;PWD={password};Encrypt=yes;TrustServerCertificate=yes',timeout=4,autocommit=auto)
  for i in range(60):
   try:admin=connect('master',True);break
   except pyodbc.Error:
    if i%10==0:print('Waiting for SQL Server readiness...',flush=True)
    time.sleep(2)
  require(admin is not None,'SQL readiness timeout');major,version,edition=admin.cursor().execute("SELECT CONVERT(int,SERVERPROPERTY('ProductMajorVersion')),CONVERT(nvarchar(100),SERVERPROPERTY('ProductVersion')),CONVERT(nvarchar(100),SERVERPROPERTY('Edition'))").fetchone();require(major==16 and 'Developer' in edition,'Expected SQL Server 2022 Developer');admin.cursor().execute('CREATE DATABASE WDS_GAP_TEST');admin.cursor().execute('ALTER DATABASE WDS_GAP_TEST SET RECOVERY SIMPLE');admin.close();admin=None
  conn=connect('WDS_GAP_TEST',False);cur=conn.cursor();cur.execute('SET NOCOUNT OFF')
  for n in NAMES:
   print('Applying DDL: '+n,flush=True)
   try:cur.execute((root/DDL/n).read_text(encoding='utf8'))
   except pyodbc.Error as exc:raise RuntimeError('DDL failed: '+n+' — '+str(exc)) from exc
  # Check the exact collation contract, not a database-wide collation workaround.
  units=dict(cur.execute("SELECT name,collation_name FROM sys.columns WHERE object_id=OBJECT_ID(N'wds.reported_fuel_market_recovery_observations') AND name IN ('unit','original_unit')").fetchall())
  require(units=={'unit':'Latin1_General_100_BIN2','original_unit':'Latin1_General_100_BIN2'},'Recovery unit collation mismatch')
  print('DDL PASS: recovery units use matching binary collation',flush=True)
  for ds,sid in SIDS.items():cur.execute('INSERT INTO wds.data_sources(source_id,category,dataset_slug,official_url) VALUES (?,?,?,?)',sid,'fuel-market','refined-wholesale' if ds=='wholesale' else 'retail-margins','https://osservaprezzi.mise.gov.it/garante-per-la-sorveglianza-dei-prezzi/monitoraggi-2/carburanti/relazione-trimestrale-carburanti')
  snaps={(r['source_id'],r['source_snapshot_sha256']) for r in base+new};require(len(snaps)==202,'Unexpected combined snapshot count');allmeta={**base_meta,**meta}
  for sid,h in sorted(snaps):
   f=allmeta[h];cur.execute('INSERT INTO wds.source_snapshots(source_id,snapshot_sha256,raw_file_path,retrieved_at,published_at) VALUES (?,?,?,?,NULL)',sid,h,f['relative_path'],dt.datetime.fromisoformat(f['retrieved_at_utc']).replace(tzinfo=None))
  conn.commit();tables=[('wds.reported_fuel_market_observations',base_cols,base,'#base'),('wds.reported_fuel_market_recovery_observations',NEWCOLS,new,'#recovery')];proof={}
  def verify(table,cols,rr):
   c=','.join(f'[{x}]' for x in cols);got=[tuple(x) for x in cur.execute(f'SELECT {c} FROM {table}').fetchall()];require(len(got)==len(rr) and set(got)=={tuple(r[k] for k in cols) for r in rr},'All-field mismatch '+table)
  for table,cols,rr,stage in tables:
   c=','.join(f'[{x}]' for x in cols);params=','.join('?' for _ in cols);cur.execute(f'SELECT TOP(0) {c} INTO {stage} FROM {table}');cur.executemany(f'INSERT INTO {stage} ({c}) VALUES ({params})',[tuple(r[k] for k in cols) for r in rr]);conn.commit();require(cur.execute(f'SELECT COUNT(*) FROM {stage}').fetchone()[0]==len(rr),'Staging mismatch')
   def load():
    before=cur.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0];cur.execute(f'INSERT INTO {table} ({c}) SELECT '+','.join(f's.[{k}]' for k in cols)+f' FROM {stage} s WHERE NOT EXISTS(SELECT 1 FROM {table} t WHERE t.observation_id=s.observation_id)');after=cur.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0];conn.commit();return after-before
   first=load();verify(table,cols,rr);second=load();verify(table,cols,rr);require(first==len(rr) and second==0,'Idempotency failure');proof[table]={'first_load':first,'second_load':second,'all_fields_verified_twice':True};print(f'{table}: {first:,} first inserts, {second} second inserts',flush=True)
  # Verify unified projection, every semantic group and exact same-report pair, with source snapshot lineage.
  combined=[base_extended(r) for r in base]+new;ucols=NEWCOLS+('corpus',);expected={tuple(r[k] for k in NEWCOLS)+(('base' if r['source_archive_sha256']==BASE_SHA else 'recovery'),) for r in combined};got=[tuple(x) for x in cur.execute('SELECT '+','.join(f'[{x}]' for x in ucols)+' FROM wds.v_fuel_market_all_reported').fetchall()];require(len(got)==len(combined) and set(got)==expected,'Unified view full-field mismatch')
  gg=expected_groups(combined);actual={tuple(x) for x in cur.execute('SELECT '+','.join(f'[{x}]' for x in GROUPCOLS)+',evidence_count,minimum_reported_value,maximum_reported_value,agreed_value FROM wds.v_fuel_market_all_series').fetchall()};require(gg==actual,'Unified series groups mismatch');pairs=expected_pairs(new);pactual={tuple(x) for x in cur.execute('SELECT quote_id,margin_id,source_snapshot_sha256,product,period_start,period_end,quote_series,margin_series,quote_eur_l,margin_eur_l FROM wds.v_recovery_report_components').fetchall()};require(pairs==pactual,'Recovery same-report join mismatch')
  matched=cur.execute('SELECT COUNT(*) FROM wds.v_fuel_market_all_reported o JOIN wds.source_snapshots s ON o.source_id=s.source_id AND o.source_snapshot_sha256=s.snapshot_sha256 AND o.source_path=s.raw_file_path').fetchone()[0];require(matched==len(combined),'Source lineage mismatch')
  cur.execute('UPDATE wds.reported_fuel_market_recovery_observations SET value=value+0.01 WHERE observation_id=?',new[0]['observation_id']);detected=False
  try:verify(tables[1][0],NEWCOLS,new)
  except ValueError:detected=True
  conn.rollback();verify(tables[1][0],NEWCOLS,new);require(detected,'Mutation not detected')
  return dict(sql_server_version=version,sql_server_edition=edition,sql_server_major_version=major,docker_image_id=command('docker','inspect','--format','{{.Image}}',name).stdout.strip(),tables=proof,combined_rows=len(combined),source_lineage_rows=matched,source_snapshots=len(snaps),series_groups=len(gg),conflicting_groups=sum(x[-1] is None for x in gg),same_report_recovery_pairs=len(pairs),unified_view_all_fields=True,mutation_detected_and_rolled_back=True,ddl_sha256={n:SHA((root/DDL/n).read_bytes()) for n in NAMES},persistent_database=False)
 finally:
  if conn is not None:conn.close()
  if admin is not None:admin.close()
  command('docker','rm','-f',name,check=False)

def main():
 p=argparse.ArgumentParser();p.add_argument('--archive',type=Path,default=Path.home()/'WDS_CIF_MED_GAP_RECOVERY.zip');p.add_argument('--base-archive',type=Path,default=Path.home()/'WDS_CIF_MED_SOURCE_HANDOFF.zip');p.add_argument('--out',type=Path,default=Path.home()/'WDS_CIF_GAP_SQL_EVIDENCE.json');p.add_argument('--repo-root',type=Path,default=Path(__file__).resolve().parents[3]);p.add_argument('--preflight-only',action='store_true');a=p.parse_args();root=a.repo_root.resolve()
 if not a.preflight_only:require(not a.out.exists(),'Evidence exists; preserve or specify --out')
 new,meta,hashes=preflight_recovery(a.archive,root/REC);print(f'RECOVERY PREFLIGHT PASS: {len(new):,} rows, {len(expected_groups(new)):,} groups, {len(expected_pairs(new)):,} same-report pairs',flush=True)
 sys.path.insert(0,str(root/FUEL/'refined-wholesale'));from run_cif_sql_local import preflight,COLS
 base,base_meta,base_hashes=preflight(root,a.base_archive);require(not set(base_meta)&set(meta),'Source archive overlap requires reconciliation');require(len(base)==3875 and len({r['observation_id'] for r in base+new})==14022,'Combined observation ID mismatch')
 comb=[base_extended(r) for r in base]+new;groups=expected_groups(comb);print(f'COMBINED PREFLIGHT PASS: {len(comb):,} rows, {len(groups):,} groups, {sum(x[-1] is None for x in groups)} conflicting groups',flush=True)
 if a.preflight_only:return
 sql=run_sql(root,base,base_meta,COLS,new,meta);result=dict(stage='real SQL integration evidence; independent S09 review pending',created_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'),git_commit=command('git','-C',str(root),'rev-parse','HEAD').stdout.strip(),archive_commit=ARCHIVE_COMMIT,recovery_archive_sha256=ARCHIVE_SHA,base_archive_sha256=BASE_SHA,recovery_exports=hashes,base_exports=base_hashes,sql=sql)
 a.out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print('GAP_SQL_PASS '+json.dumps(result,separators=(',',':')),flush=True);print('Evidence: '+str(a.out))
if __name__=='__main__':main()
