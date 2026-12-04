#!/usr/bin/env python3
"""One owner gate: remote original readback, pinned replay, isolated SQL Server 2022 and evidence."""
import argparse,csv,datetime as dt,hashlib,importlib.util,json,os,re,shutil,subprocess,sys,time,traceback,uuid,zipfile
from decimal import Decimal
from pathlib import Path
REPO='StefanoGarzoni/WDS-Fuel-Policy-Analysis'
MAIN='d173156968dd85803712bc2b99265874a11e0c21'
D='01-data-collection/socioeconomic-demand/fuel-consumption/'
DB='01-data-collection/database/'
PRICE='01-data-collection/fuel-market/mase-monthly-prices/'
TAG='cat4-mase-r8-delta-20261204'
R4TAG='cat4-mase-r4-primary-20261203'
R4COMMIT='d16c1cec18204aa78f5393e0f63efdae692b0b36'
R4={'WDS_MASE_SISEN_ORIGINALS_R4.zip':'592180ed57d29d61080f99513378ebb86c2eba46b6844152db8395520bfb5059','WDS_MASE_PRIMARY_CANDIDATE_R4.zip':'ee0ff0e7a109b1c9b71f9de84146fcc0dd39478a90b85f227ca07b0ee571a996'}
DELTA={'WDS_CAT4_MASE_R7_GAPS_20261204-113740_EVIDENCE.zip':'abc0e4b2b5c6f1e7b984385ab1c8d5b0373e899042f99540c4e6ac60efbb7b3d','WDS_MASE_ISTAT_COMPARISON_R9.zip':'2f179b82289006848b0c47812dc52b4c8673d6cbad663695e1386f3c5983994a'}
IMAGE='mcr.microsoft.com/mssql/server:2022-latest'

def check(ok,msg):
 if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(p,data):p.write_text(json.dumps(data,ensure_ascii=False,indent=2,sort_keys=True,default=str)+'\n',encoding='utf-8')
def capture(*args):return subprocess.check_output(list(map(str,args)),stderr=subprocess.PIPE).decode('utf-8').strip()
def run(*args,env=None):subprocess.run(list(map(str,args)),check=True,env=env)
def materialize(repo,ref,path,root):
 spec=ref+':'+path;b=subprocess.check_output(['git','-C',str(repo),'cat-file','blob',spec]);h=capture('git','-C',repo,'rev-parse',spec);check(hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==h,'Git blob SHA '+path)
 dest=root/path;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b);check(dest.read_bytes()==b,'Git readback '+path);return dest

def mod(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def release(repo,tag,ref,pins,folder,upload=None):
 if upload is not None:
  tags=capture('gh','api',f'repos/{REPO}/releases?per_page=100','--paginate','--jq','.[].tag_name').splitlines()
  if tag not in tags:
   # Never attach our assets to an existing unrelated tag.
   refs=capture('git','-C',repo,'ls-remote','--tags','origin','refs/tags/'+tag,'refs/tags/'+tag+'^{}').splitlines()
   if refs:check((next((x for x in refs if x.endswith('^{}')),refs[0])).split()[0]==ref,'existing tag mismatch')
   run('gh','release','create',tag,'--repo',REPO,'--target',ref,'--title','Category 4 MASE R9: source delta and Istat comparison','--notes','Academic noncommercial comparison scope; original bytes and source attribution. SQL certification tracked separately.')
 refs=capture('git','-C',repo,'ls-remote','--tags','origin','refs/tags/'+tag,'refs/tags/'+tag+'^{}').splitlines();check(refs and (next((x for x in refs if x.endswith('^{}')),refs[0])).split()[0]==ref,'release tag mismatch '+tag)
 def metadata():return json.loads(capture('gh','api',f'repos/{REPO}/releases/tags/{tag}'))
 info=metadata();check(not info['draft'],'draft release')
 if upload is not None:
  for n,h in pins.items():
   src=upload/n;check(digest(src)==h,'upload SHA '+n)
   ex=[x for x in info['assets'] if x['name']==n]
   if not ex:run('gh','release','upload',tag,src,'--repo',REPO)
   else:check(len(ex)==1 and ex[0]['size']==src.stat().st_size and ex[0]['state']=='uploaded' and ex[0].get('digest')=='sha256:'+h,'existing asset mismatch '+n)
  info=metadata()
 folder.mkdir(parents=True,exist_ok=True);out=[]
 for n,h in pins.items():
  ex=[x for x in info['assets'] if x['name']==n];check(len(ex)==1 and ex[0]['state']=='uploaded' and ex[0].get('digest')=='sha256:'+h,'remote metadata '+n)
  dst=folder/n
  if not dst.exists():run('gh','release','download',tag,'--repo',REPO,'--pattern',n,'--dir',folder)
  check(digest(dst)==h and dst.stat().st_size==ex[0]['size'],'remote readback '+n)
  out.append({'name':n,'id':ex[0]['id'],'size_bytes':ex[0]['size'],'sha256':h})
  print('REMOTE_ASSET_PASS',n,flush=True)
 return {'release_id':info['id'],'tag':tag,'target':ref,'assets':out}

def verify_replay_file(p,h):
 if not p.is_file():return False
 if digest(p)==h:return True
 # Only generated QA JSON may have platform-specific line endings.
 if p.name not in ('legacy_qa.json','qa.json'):return False
 raw=p.read_bytes();canonical=raw.replace(b'\r\n',b'\n')
 if canonical==raw or b'\r' in canonical or sha(canonical)!=h:return False
 json.loads(canonical.decode('utf-8'))
 temp=p.with_name(p.name+'.lf.tmp');temp.write_bytes(canonical);temp.replace(p)
 check(digest(p)==h,'Canonical JSON readback '+str(p))
 print('QA_LINE_ENDINGS_CANONICALIZED',p.name,'raw_sha256='+sha(raw),'canonical_sha256='+h,flush=True)
 return True

def step(script,folder,args,pins):
 if folder.exists():
  if all(verify_replay_file(folder/n,h) for n,h in pins.items()):print('REUSE_VERIFIED',folder.name,flush=True);return
  raise RuntimeError('Partial or different output: preserve and rename '+str(folder)+' before retry')
 run(sys.executable,'-B',script,*args,'--out',folder)
 for n,h in pins.items():check(verify_replay_file(folder/n,h),'Replay hash mismatch '+folder.name+'/'+n)
 print('REPLAY_PASS',folder.name,flush=True)

def sql_gate(a,code,work,evidence,combined,istat):
 import pyodbc
 check('ODBC Driver 18 for SQL Server' in pyodbc.drivers(),'ODBC Driver 18 missing')
 info=capture('docker','info','--format','{{.OSType}} {{.MemTotal}}').split();check(info[0]=='linux' and int(info[1])>=3*1024**3,'Docker Linux with >=3 GiB required')
 r=subprocess.run(['docker','image','inspect',IMAGE,'--format','{{.Id}}'],capture_output=True,text=True)
 if r.returncode:run('docker','pull',IMAGE)
 image=capture('docker','image','inspect',IMAGE,'--format','{{.Id}}');check(re.fullmatch('sha256:[0-9a-f]{64}',image),'image ID')
 suffix=uuid.uuid4().hex[:12];name='wds-mase-r9-'+suffix;database='WDS_build_mase_r9_'+suffix;password='Aa9!'+uuid.uuid4().hex;cid=None
 env=dict(os.environ,MSSQL_SA_PASSWORD=password)
 try:
  cid=capture_env(env,'docker','run','-d','--name',name,'--label','wds.mase.r9='+suffix,'--publish','127.0.0.1::1433','--memory','3g','--env','ACCEPT_EULA=Y','--env','MSSQL_PID=Developer','--env','MSSQL_SA_PASSWORD','--env','MSSQL_MEMORY_LIMIT_MB=2048',image)
  check(re.fullmatch('[0-9a-f]{64}',cid),'container ID')
  port=capture('docker','port',cid,'1433/tcp').splitlines()[0].rsplit(':',1)[1];check(port.isdigit(),'SQL port')
  base='DRIVER={ODBC Driver 18 for SQL Server};SERVER=127.0.0.1,'+port+';UID=sa;PWD='+password+';Encrypt=yes;TrustServerCertificate=yes;DATABASE='
  for _ in range(90):
   try:
    with pyodbc.connect(base+'master',timeout=3,autocommit=True) as c:
     ver=c.cursor().execute("SELECT CONVERT(int,SERVERPROPERTY('ProductMajorVersion')),CONVERT(varchar(40),SERVERPROPERTY('ProductVersion'))").fetchone();check(ver[0]==16,'SQL Server version')
    break
   except pyodbc.Error:time.sleep(2)
  else:raise RuntimeError('SQL Server startup timeout')
  save(evidence/'environment.json',{'image':image,'server_version':ver[1],'docker_memory_bytes':int(info[1]),'container_name':name,'database':database,'python':sys.version,'pyodbc':pyodbc.version})
  init=mod('schema_bootstrap',code/DB/'initialize_schema.py');commit,entries=init.plan(a.repo,MAIN);check(commit==MAIN and len(entries)==68,'canonical migration census')
  draft=code/D/'sql/fuel_demand_draft.sql';raw=draft.read_bytes();batches=init.split_batches(raw.decode('utf-8'));entries.append(({'path':D+'sql/fuel_demand_draft.sql','sha256':sha(raw),'batches':len(batches)},batches))
  schema=init.apply(entries,database,base+'master');save(evidence/'schema.json',{'main_commit':MAIN,'branch_commit':a.ref,'migrations':[x[0] for x in entries],**schema})
  with pyodbc.connect(base+'master',autocommit=True,timeout=15) as c:c.cursor().execute('ALTER DATABASE ['+database+'] SET RECOVERY SIMPLE')
  conn=pyodbc.connect(base+database,autocommit=False,timeout=20)
  try:
   price=mod('mase_price_canonical',code/PRICE/'load_canonical_sqlserver.py');wanted,report=price.validated_rows();cur=conn.cursor();price.apply(cur,wanted);conn.commit();before=price.verify(cur,wanted);conn.commit();save(evidence/'prices_before.json',before)
   loader=mod('mase_loader',code/D/'load_mase_r9.py');result=loader.run(conn,combined,istat);save(evidence/'sql.json',result)
   after=price.verify(conn.cursor(),wanted);check(before==after,'existing price scope changed')
   with (combined/'core_map.csv').open(encoding='utf-8',newline='') as f:core={r['fact_value_id']:r for r in csv.DictReader(f) if r['family']=='annual_consumption' and '2019-01-01'<=r['month']<='2025-12-01' and r['product'] in ('petrol_auto_total','diesel_motors')}
   expected={}
   with (combined/'facts.csv').open(encoding='utf-8',newline='') as f:
    for r in csv.DictReader(f):
     if r['fact_value_id'] in core:
      c=core[r['fact_value_id']];expected[(c['month'],'petrol' if c['product']=='petrol_auto_total' else 'diesel')]=Decimal(r['value'])*Decimal(c['conversion_multiplier'])
   prices={(r[3].isoformat(),r[5]):r[9] for r in wanted if '2019-01-01'<=r[3].isoformat()<='2025-12-01'}
   rows=conn.cursor().execute("""SELECT d.[month],p.fuel_type,d.value_tonnes,p.retail_price_eur_l FROM wds.v_fuel_demand_core_monthly d JOIN wds.v_fuel_prices_monthly p ON p.period_start=d.[month] AND p.fuel_type COLLATE DATABASE_DEFAULT=(CASE d.product WHEN 'petrol_auto_total' THEN 'petrol' WHEN 'diesel_motors' THEN 'diesel' END) COLLATE DATABASE_DEFAULT WHERE d.family='annual_consumption' AND d.[month]>='2019-01-01' AND d.[month]<'2026-01-01' AND p.source_id='MASE_MONTHLY_FUEL_PRICES' AND p.country_code='IT' AND p.service_mode='self_service' AND p.fuel_grade='source_defined'""").fetchall()
   actual={(r[0].isoformat(),r[1]):(Decimal(r[2]),Decimal(r[3])) for r in rows};check(len(rows)==len(actual)==len(expected)==len(prices)==168 and actual=={k:(v,prices[k]) for k,v in expected.items()},'real price-demand join')
   save(evidence/'join.json',{'status':'PASS','rows':168,'before':before,'after':after,'scope':'Italy 2019–2025; contextual monthly price vs separate national consumption, no per-litre volume conversion'})
   conn.rollback()
  finally:conn.close()
 finally:
  if cid:
   try:
    log=subprocess.run(['docker','logs','--tail','50',cid],capture_output=True,text=True,errors='replace');(evidence/'docker_tail.txt').write_text((log.stdout+log.stderr).replace(password,'[redacted]'),encoding='utf-8')
   finally:
    check(capture('docker','inspect','--format','{{index .Config.Labels "wds.mase.r9"}}',cid)==suffix,'container cleanup ownership');run('docker','rm','-f',cid)

def capture_env(env,*args):return subprocess.check_output(list(map(str,args)),stderr=subprocess.PIPE,env=env).decode('utf-8').strip()

def main():
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--ref',required=True);p.add_argument('--release-ref');p.add_argument('--handoff',type=Path,required=True);p.add_argument('--handoff-sha',required=True);p.add_argument('--cache',type=Path,required=True);p.add_argument('--evidence',type=Path,required=True);a=p.parse_args();check(not sys.flags.optimize,'Do not use python -O');a.evidence.mkdir(parents=True,exist_ok=False);a.cache.mkdir(parents=True,exist_ok=True);code=a.cache/'code';assets=a.cache/'assets';uploads=a.cache/'uploads';uploads.mkdir(exist_ok=True);status='FAILED'
 try:
  check(re.fullmatch('[0-9a-f]{40}',a.ref),'commit pin');a.release_ref=a.release_ref or a.ref;check(re.fullmatch('[0-9a-f]{40}',a.release_ref),'release commit pin');run('git','-C',a.repo,'merge-base','--is-ancestor',a.release_ref,a.ref);check(shutil.disk_usage(a.cache).free>=12*1024**3,'At least 12 GiB free disk required for replay and staging')
  import pyodbc
  check('ODBC Driver 18 for SQL Server' in pyodbc.drivers(),'ODBC Driver 18 missing')
  di=capture('docker','info','--format','{{.OSType}} {{.MemTotal}}').split();check(di[0]=='linux' and int(di[1])>=3*1024**3,'Docker Linux with >=3 GiB required')
  print('LOCAL_PREFLIGHT_PASS',flush=True)
  check(capture('gh','repo','view',REPO,'--json','isPrivate','--jq','.isPrivate')=='true','private repository')
  check(not capture('git','-C',a.repo,'diff','--name-only',MAIN,'origin/main','--',DB+'schema/'),'canonical schema advanced; review before SQL')
  check(digest(a.handoff)==a.handoff_sha,'handoff SHA')
  with zipfile.ZipFile(a.handoff) as z:
   check(z.testzip() is None and set(z.namelist())==set(DELTA),'handoff content')
   for n,h in DELTA.items():b=z.read(n);check(sha(b)==h,'handoff asset '+n);(uploads/n).write_bytes(b)
  # The delta and Istat original assets are independently retrieved from GitHub after publication.
  pub=[release(a.repo,R4TAG,R4COMMIT,R4,assets),release(a.repo,TAG,a.release_ref,DELTA,assets,uploads)];save(a.evidence/'publication.json',pub)
  names=['normalize_mase_legacy.py','review_mase_r6.py','prepare_mase_r7.py','normalize_mase_delta_r8.py','assemble_mase_r8.py','build_istat_comparison.py','load_mase_r9.py','run_mase_r9_gate.py','test_mase_r9.py','legacy_r5_qa.json','r6_review_qa.json','r7_consolidation_qa.json','r8_delta_qa.json','sql/fuel_demand_draft.sql']
  for n in names:materialize(a.repo,a.ref,D+n,code)
  for path in [DB+'initialize_schema.py',*[DB+'schema/'+x for x in ('001_provenance.sql','002_fuel_prices.sql','003_mase_source_seed.sql','004_monthly_view.sql')],PRICE+'load_canonical_sqlserver.py',PRICE+'raw/prezzi_carburanti_mensili_dati_completi_dal_1996_a_20261118.json',PRICE+'processed/fuel_prices_monthly_all.csv',PRICE+'processed/validation_report.json']:materialize(a.repo,MAIN,path,code)
  src=code/D;originals=assets/list(R4)[0];primary=assets/list(R4)[1];delta=assets/list(DELTA)[0];istat=assets/list(DELTA)[1]
  run(sys.executable,'-B',src/'test_mase_r9.py')
  def read(n):return json.loads((src/n).read_text(encoding='utf-8'))
  legacy=a.cache/'legacy';r6=a.cache/'r6';r7=a.cache/'r7';r8=a.cache/'r8';combined=a.cache/'combined'
  step(src/'normalize_mase_legacy.py',legacy,['--source-package',originals],read('legacy_r5_qa.json')['exports'])
  r6pins={k:v for k,v in read('r6_review_qa.json')['exports'].items() if k!='historical_comparison.csv'}
  step(src/'review_mase_r6.py',r6,['--primary',primary,'--originals',originals],r6pins)
  step(src/'prepare_mase_r7.py',r7,['--primary',primary,'--originals',originals,'--legacy',legacy,'--r6',r6],read('r7_consolidation_qa.json')['exports'])
  step(src/'normalize_mase_delta_r8.py',r8,['--delta',delta,'--primary',primary,'--originals',originals],read('r8_delta_qa.json')['exports'])
  run(sys.executable,'-B',src/'build_istat_comparison.py','--verify-package',istat)
  run(sys.executable,'-B',src/'assemble_mase_r8.py','--self-test')
  # Recompute the complete assembly from the verified R7/R8 inputs on each gate. Preserve previous output if present.
  if combined.exists():combined=combined.with_name('combined_'+uuid.uuid4().hex[:8])
  run(sys.executable,'-B',src/'assemble_mase_r8.py','--r7',r7,'--r8',r8,'--out',combined)
  for path in [legacy/'legacy_qa.json',r6/'qa.json',r7/'qa.json',r8/'qa.json',combined/'assembly_qa.json']:shutil.copyfile(path,a.evidence/(path.parent.name+'_'+path.name))
  print('FULL_REPLAY_AND_ASSEMBLY_PASS',flush=True)
  sql_gate(a,code,a.cache,a.evidence,combined,istat);status='MASE_R9_GATE_PASS'
 except BaseException as e:
  detail=traceback.format_exc()
  if isinstance(e,subprocess.CalledProcessError) and e.stderr:
   detail+='\nSUBPROCESS_STDERR:\n'+(e.stderr.decode('utf-8',errors='replace') if isinstance(e.stderr,bytes) else str(e.stderr))[:4000]
  (a.evidence/'error.txt').write_text(detail,encoding='utf-8');print('GATE_FAILED',type(e).__name__,str(e)[:400],flush=True)
 finally:
  save(a.evidence/'result.json',{'status':status,'commit':a.ref,'main_schema_commit':MAIN,'finished_utc':dt.datetime.now(dt.timezone.utc).isoformat(),'cache':str(a.cache)})
  archive=a.evidence.with_name(a.evidence.name+'_EVIDENCE.zip')
  with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
   for f in sorted(a.evidence.iterdir()):
    if f.is_file():z.write(f,f.name)
  with zipfile.ZipFile(archive) as z:check(z.testzip() is None,'evidence CRC')
  print(status,'EVIDENCE:',archive,'SHA256:',digest(archive),flush=True)
 return 0 if status.endswith('_PASS') else 2
if __name__=='__main__':raise SystemExit(main())
