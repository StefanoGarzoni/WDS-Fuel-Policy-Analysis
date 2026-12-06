#!/usr/bin/env python3
"""Cat4 R2 residual native replay: verified cache reuse and corrected oil QA path."""
import argparse, collections, csv, datetime as dt, gzip, hashlib, json, os, re, secrets, shutil, sqlite3, subprocess, sys, tempfile, time, zipfile
from decimal import Decimal
from pathlib import Path

PINS = {
 'prepare_istat_native.py':'f0036c1d8243bc370fe48c524debc2fa865e1d28',
 'test_istat_native.py':'1b187d3bc7087a75b080cd75be0d3ca148765f93',
 'istat_native_normalization_qa.json':'90b269b5695ed32c6dca18bba981ee72f99dd9d3',
 'prepare_historical_macro.py':'b523db29bf378bcb81a7dcf6c3c1140b2bc73450',
 'prepare_historical_tourism.py':'1fb2a338e5e5a71f8d8b0bf5124dd6e0bc6a69d7',
 'extract_mit_road_summary.py':'ef2d0cd462559bb4f928781923b7ff81c5e8412e',
 'prepare_oil_delta.py':'9b29661b980bbe94bb561db26a3e3a70f42f259b',
 'historical_macro_qa.json':'e5906d7e6da36607d07215d01b5a38458e126661',
 'historical_tourism_qa.json':'ca0c926195ffb6302e895158a916f7a1b10a0bb4',
 'mit_road_summary_qa.json':'20288aa8df062a7282ec9fddd96eb6fd0b30871e',
 'oil_delta_normalization_qa.json':'94104ef9abc5bebda000e022b2475099e543ed3a',
}
ARCHIVES = {
 'economic':('WDS_CAT4_ISTAT_CONTROLS_20261204-210312_EVIDENCE.zip','66f1dc57fd9988c90fd2c2f34ff7da42a4429ca245223ae4452f8f90815f0b47'),
 'employment':('WDS_CAT4_ISTAT_EMPLOYMENT_R3_20261205-150811_EVIDENCE.zip','8c7dc01c3ab51149c9fcff9ecd614ec3a845cf4eea9d0b4c43d111f60736fb74'),
 'tourism':('WDS_CAT4_TRAFFIC_TOURISM_20261205-181234_EVIDENCE.zip','629ec35ed9748573925e71a06dcbc61d7ca8768d6c02b8637bcd8e2e3148b04b'),
 'evidence':('WDS_CAT4_S05_20261206-104802_EVIDENCE.zip','87396f19c25b0e3ede50aaa06e0fb483adc7b96c4656e7e1ef95be1862ca8cda'),
}
GIB=1024**3
IMAGE='mcr.microsoft.com/mssql/server:2022-latest'

def req(ok,msg):
 if not ok: raise ValueError(msg)
def j(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'),sort_keys=True)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,x):p.write_text(json.dumps(x,indent=2,sort_keys=True)+'\n',encoding='utf-8')
def fp(x):return sha(j(x).encode())
def projected(v):
 if v in (None,''):return None
 req(re.fullmatch(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][+-]?\d+)?',v,re.ASCII),'invalid numeric token')
 d=Decimal(v)
 if not d:return '0'
 s,ds,e=d.as_tuple()
 while ds[-1]==0:ds=ds[:-1];e+=1
 return None if e< -12 or len(ds)+e>26 else format(Decimal((s,ds,e)),'f')
def ddl(sql):
 txt='NVARCHAR(2048)' if sql else 'TEXT';dec='DECIMAL(38,12)' if sql else 'TEXT'
 return ['CREATE TABLE native_scope_header(id INT PRIMARY KEY CHECK(id=1), payload NVARCHAR(MAX) NOT NULL)' if sql else 'CREATE TABLE native_scope_header(id INT PRIMARY KEY CHECK(id=1), payload TEXT NOT NULL)',
 f'CREATE TABLE native_response(response_sha CHAR(64) PRIMARY KEY, payload {txt} NOT NULL)',
 f'CREATE TABLE native_series(sid INT PRIMARY KEY, dimension_key {txt} NOT NULL, dimension_sha CHAR(64) NOT NULL UNIQUE)',
 f'CREATE TABLE native_obs(sid INT NOT NULL, period VARCHAR(16) NOT NULL, raw_value NVARCHAR(128) NULL, series_attrs {txt} NOT NULL, obs_attrs {txt} NOT NULL, present INT NOT NULL CHECK(present IN (0,1)), projected {dec} NULL, PRIMARY KEY(sid,period), FOREIGN KEY(sid) REFERENCES native_series(sid))',
 'CREATE TABLE native_binding(response_sha CHAR(64) NOT NULL, ordinal INT NOT NULL, sid INT NOT NULL, periods NVARCHAR(MAX) NOT NULL, PRIMARY KEY(response_sha,ordinal), FOREIGN KEY(sid) REFERENCES native_series(sid), FOREIGN KEY(response_sha) REFERENCES native_response(response_sha))' if sql else 'CREATE TABLE native_binding(response_sha TEXT NOT NULL, ordinal INT NOT NULL, sid INT NOT NULL, periods TEXT NOT NULL, PRIMARY KEY(response_sha,ordinal), FOREIGN KEY(sid) REFERENCES native_series(sid), FOREIGN KEY(response_sha) REFERENCES native_response(response_sha))']
def insert(cur,q,rows,sql):
 if rows:
  if sql:cur.fast_executemany=True
  cur.executemany(q,rows)
  if sql:cur.fast_executemany=False

def load(c,path,sql,guard):
 cur=c.cursor();n=0;last_guard=0;ss=[];oo=[];bb=[]
 def flush():
  nonlocal last_guard
  insert(cur,'INSERT INTO native_series VALUES (?,?,?)',ss,sql)
  insert(cur,'INSERT INTO native_obs VALUES (?,?,?,?,?,?,CONVERT(decimal(38,12),CAST(? AS varchar(64))))' if sql else 'INSERT INTO native_obs VALUES (?,?,?,?,?,?,?)',oo,sql)
  # Bindings can exceed NVARCHAR(4000); avoid fast binding of long values.
  if bb:cur.executemany('INSERT INTO native_binding VALUES (?,?,?,?)',bb)
  c.commit();ss.clear();oo.clear();bb.clear()
  if n-last_guard>=250000:guard();last_guard=n
 with gzip.open(path,'rt',encoding='utf-8',newline='') as f:
  header=json.loads(f.readline());cur.execute('INSERT INTO native_scope_header VALUES (?,?)',(1,j(header)))
  for response in header['responses']:
   cur.execute('INSERT INTO native_response VALUES (?,?)',(response['data_sha256'],j(response)))
  for sid,line in enumerate(f,1):
   k,obs,bindings=json.loads(line);key=j(k);req(len(key.encode('utf-16-le'))<=4096,'key width');ss.append((sid,key,sha(key.encode())))
   for p,(v,a,oa,present) in obs:
    aa,ob=j(a),j(oa);req(len(p)<=16 and (v is None or len(v)<=128) and max(len(aa.encode('utf-16-le')),len(ob.encode('utf-16-le')))<=4096 and type(present) is bool,'payload width/state')
    oo.append((sid,p,v,aa,ob,int(present),projected(v)));n+=1
   for h,i,periods in bindings:bb.append((h,i,sid,j(periods)))
   if len(oo)>=10000 or len(ss)>=500:flush()
  flush()
 return header,n

def verify(c,path,expected):
 cur=c.cursor();header_rows=cur.execute('SELECT id,payload FROM native_scope_header').fetchall();req(len(header_rows)==1 and header_rows[0][0]==1,'scope header census');db_header=json.loads(header_rows[0][1]);db_responses={h:json.loads(p) for h,p in cur.execute('SELECT response_sha,payload FROM native_response')};series=cur.execute('SELECT sid,dimension_key,dimension_sha FROM native_series ORDER BY sid').fetchall();bindings=collections.defaultdict(list)
 for h,i,sid,p in cur.execute('SELECT response_sha,ordinal,sid,periods FROM native_binding ORDER BY sid,response_sha,ordinal'):bindings[sid].append([h,i,json.loads(p)])
 cur.execute('SELECT sid,period,raw_value,series_attrs,obs_attrs,present,projected FROM native_obs ORDER BY sid,period')
 def stream():
  while True:
   rows=cur.fetchmany(8192)
   if not rows:return
   yield from rows
 it=iter(stream());row=next(it,None);semantic=hashlib.sha256();unique=collections.Counter();physical=collections.Counter();restored=collections.defaultdict(dict);unprojectable=0
 with gzip.open(path,'rt',encoding='utf-8',newline='') as f:
  header=json.loads(f.readline());responses={x['data_sha256']:x for x in header['responses']};req(db_header==header and db_responses==responses,'SQL response/DSD header parity')
  for expected_sid,(sid,key,key_sha) in enumerate(series,1):
   req(sid==expected_sid and sha(key.encode())==key_sha,'series sequence/key hash');k=json.loads(key);obs=[]
   while row is not None and row[0]==sid:
    _,p,v,a,oa,present,pr=row;ex=projected(v);req((pr is None and ex is None) or (pr is not None and ex is not None and Decimal(str(pr))==Decimal(ex)),'decimal readback')
    st='missing' if v in (None,'') else 'numeric';unique[st]+=1;unprojectable+=st=='numeric' and ex is None
    obs.append([p,[v,json.loads(a),json.loads(oa),bool(present)]]);row=next(it,None)
   original=f.readline();req(bool(original),'extra series');original_k,original_obs,original_bindings=json.loads(original)
   bs=bindings.pop(sid,[]);req(k==original_k and obs==original_obs and sorted(bs)==sorted(original_bindings),'exact native payload/binding readback')
   # SQL verifies binding set; original order is restored only after equality, since the native export includes source response insertion order.
   semantic.update((j([k,obs,original_bindings])+'\n').encode());lookup=dict(obs);referenced=set()
   for h,i,periods in bs:
    req(h in responses and i not in restored[h] and periods and len(set(periods))==len(periods),'binding identity');a=lookup[periods[0]][1];req(all(lookup[p][1]==a for p in periods),'series attributes');referenced.update(periods)
    reconstructed=[[p,lookup[p][0],lookup[p][2],lookup[p][3]] for p in periods]
    restored[h][i]=fp([k,a,reconstructed]);physical.update('missing' if x[1] in (None,'') else 'numeric' for x in reconstructed)
   req(referenced==set(lookup),'unreferenced observation')
  req(not f.readline() and row is None and not bindings,'trailing rows')
 fingerprints={}
 for h,r in responses.items():
  x=restored[h];req(sorted(x)==list(range(1,r['series']+1)),'response series census');fingerprints[h]=sha(''.join(x[i] for i in sorted(x)).encode())
 for d in (unique,physical):
  for k in ('numeric','missing'):d.setdefault(k,0)
 result={'series':len(series),'unique':dict(unique),'physical':dict(physical),'semantic_sha256':semantic.hexdigest(),'response_fingerprints':fingerprints,'unprojectable':unprojectable}
 for k in ('series','unique','physical','semantic_sha256','response_fingerprints'):req(result[k]==expected[k],'scope readback '+k)
 return result

def selftest():
 with tempfile.TemporaryDirectory() as d:
  p=Path(d)/'native.gz';h='a'*64;k=[['FREQ','M']];obs=[['2020-01',['0',[],[],True]],['2020-02',[None,[],[],False]],['2020-03',['1e-13',[],[],True]]];b=[[h,1,['2020-03','2020-01','2020-02']]];line=j([k,obs,b])+'\n';head={'responses':[{'data_sha256':h,'series':1}]};ex={'series':1,'unique':{'numeric':2,'missing':1},'physical':{'numeric':2,'missing':1},'semantic_sha256':sha(line.encode()),'response_fingerprints':{h:sha(fp([k,[],[[p,dict(obs)[p][0],[],dict(obs)[p][3]] for p in b[0][2]]]).encode())}}
  with gzip.open(p,'wt',encoding='utf-8',newline='') as f:f.write(j(head)+'\n'+line)
  c=sqlite3.connect(':memory:');c.execute('PRAGMA foreign_keys=ON')
  for q in ddl(False):c.execute(q)
  load(c,p,False,lambda:None);a=verify(c,p,ex);req(a==verify(c,p,ex) and a['unprojectable']==1,'fixture roundtrip')
  for q in ("UPDATE native_obs SET projected='1' WHERE period='2020-01'","UPDATE native_obs SET present=1 WHERE period='2020-02'","UPDATE native_binding SET periods='[]'", "UPDATE native_response SET payload='{}'"):
   c.execute(q)
   try:verify(c,p,ex)
   except ValueError:pass
   else:raise AssertionError('bad payload accepted')
   c.rollback()
  req(a==verify(c,p,ex),'fixture rollback');c.close()
 print('RESIDUAL_FIXTURE_PASS',flush=True)

def docker(*a,env=None):return subprocess.check_output(['docker',*a],stderr=subprocess.STDOUT,env=env).decode().strip()
def sql_gate(native,groups,out,paths):
 import pyodbc
 req(docker('info','--format','{{.OSType}}')=='linux','Linux Docker required');image=docker('image','inspect',IMAGE,'--format','{{.Id}}');req(re.fullmatch(r'sha256:[0-9a-f]{64}',image),'image pin');req('ODBC Driver 18 for SQL Server' in pyodbc.drivers(),'ODBC 18')
 name='wds-cat4-istat-'+secrets.token_hex(6);pwd='Wds!'+secrets.token_urlsafe(24)+'9a';env=os.environ.copy();env['MSSQL_SA_PASSWORD']=pwd;conn=None;created=False;reports=[]
 def guard():
  free=min(shutil.disk_usage(p).free for p in paths);req(free>=12*GIB,'host free space guard');req(int(docker('exec',name,'df','-Pk','/var/opt/mssql').splitlines()[-1].split()[3])*1024>=12*GIB,'Docker free space guard');return free
 try:
  docker('run','-d','--name',name,'--label','wds.cat4.istat=true','--memory','3g','--cpus','2','-e','ACCEPT_EULA=Y','-e','MSSQL_PID=Developer','-e','MSSQL_SA_PASSWORD','-e','MSSQL_MEMORY_LIMIT_MB=2048','-p','127.0.0.1::1433',image,env=env);created=True;port=docker('port',name,'1433/tcp').rsplit(':',1)[1];end=time.monotonic()+240
  while time.monotonic()<end:
   try:conn=pyodbc.connect(f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes;DATABASE=master',timeout=3,autocommit=True);break
   except pyodbc.Error:time.sleep(3)
  req(conn is not None,'SQL startup');cur=conn.cursor();version=cur.execute("SELECT CONVERT(varchar(128),SERVERPROPERTY('ProductVersion'))").fetchone()[0];guard()
  cur.execute("CREATE DATABASE WDS_cat4_istat ON PRIMARY (NAME=WDS_cat4_istat,FILENAME='/var/opt/mssql/data/WDS_cat4_istat.mdf',SIZE=64MB,FILEGROWTH=64MB,MAXSIZE=2048MB) LOG ON (NAME=WDS_cat4_istat_log,FILENAME='/var/opt/mssql/data/WDS_cat4_istat.ldf',SIZE=64MB,FILEGROWTH=64MB,MAXSIZE=1024MB)");cur.execute('ALTER DATABASE WDS_cat4_istat SET RECOVERY SIMPLE');cur.execute('USE WDS_cat4_istat');conn.autocommit=False
  for g in groups:
   p=native/(g['scope']+'.jsonl.gz');guard()
   for q in ddl(True):cur.execute(q)
   conn.commit();start=time.perf_counter();_,n=load(conn,p,True,guard);a=verify(conn,p,g);req(n==sum(a['unique'].values()) and a==verify(conn,p,g),'double SQL readback');req(cur.execute('SELECT COUNT(*) FROM sys.foreign_keys WHERE is_disabled=1 OR is_not_trusted=1').fetchone()[0]==0,'FK trust');req(cur.execute('SELECT COUNT(*) FROM sys.check_constraints WHERE is_disabled=1 OR is_not_trusted=1').fetchone()[0]==0,'CHECK trust')
   reports.append({'scope':g['scope'],**a,'double_readback':True,'seconds':round(time.perf_counter()-start,3),'host_free_bytes':guard()});write(out,{'status':'PARTIAL','server_version':version,'image_id':image,'scopes':reports});print('ISTAT_SCOPE_SQL_PASS',g['scope'],n,flush=True)
   for t in ('native_binding','native_obs','native_series','native_response','native_scope_header'):cur.execute('DROP TABLE '+t)
   conn.commit();cur.execute('CHECKPOINT');conn.commit()
  req(len(reports)==19 and sum(sum(x['unique'].values()) for x in reports)==4965400 and sum(sum(x['physical'].values()) for x in reports)==5499274,'full ISTAT census');write(out,{'status':'ISTAT_SQL_NATIVE_PASS_NOT_CERTIFICATION','server_version':version,'image_id':image,'scopes':reports})
 finally:
  try:
   if conn is not None:conn.close()
  finally:
   if created:docker('rm','-f','-v',name)

def export_cache(cache,name,generated_qa,csv_name,expected):
 # Prior partial runs are reusable only after independently checking the frozen report and exact export hash.
 for stage in sorted(cache.glob(name+'-*'),key=lambda p:p.name):
  if not stage.is_dir() or stage.is_symlink():continue
  try:
   if read(stage/generated_qa)==expected and digest(stage/csv_name)==expected['csv_sha256']:return stage
  except (OSError,ValueError,KeyError):continue
 return None

def main(repo,downloads,cache):
 out=downloads/('WDS_CAT4_REMAINING_'+dt.datetime.now().strftime('%Y%m%d-%H%M%S-%f'));out.mkdir();gates={};error=None
 def run(name,args):
  with (out/(name+'.log')).open('wb') as log:
   with subprocess.Popen([str(x) for x in args],stdout=subprocess.PIPE,stderr=subprocess.STDOUT) as proc:
    for line in proc.stdout:log.write(line);log.flush();print(line.decode('utf-8',errors='replace').rstrip(),flush=True)
    rc=proc.wait()
  req(rc==0,name+' exit '+str(rc))
 try:
  cache.mkdir(parents=True,exist_ok=True);paths=[cache,downloads]
  if os.name=='nt':
   disk=Path(os.environ['LOCALAPPDATA'])/'Docker/wsl/disk/docker_data.vhdx';req(disk.is_file(),'Docker VHDX location');paths.append(disk.parent)
  req(all(shutil.disk_usage(p).free>=16*GIB for p in paths),'16 GiB start guard')
  import lxml.etree as etree
  import fitz
  import pyodbc
  write(out/'dependency_preflight.json',{'python':sys.version,'lxml':list(etree.LXML_VERSION),'pymupdf':str(fitz.VersionBind),'pyodbc':pyodbc.version,'drivers':pyodbc.drivers()})
  req('ODBC Driver 18 for SQL Server' in pyodbc.drivers(),'ODBC 18')
  selftest();gates['fixture']='PASS'
  with tempfile.TemporaryDirectory(prefix='cat4-residual-') as tmp:
   work=Path(tmp)
   for name,pin in PINS.items():
    raw=subprocess.check_output(['git','-C',str(repo),'cat-file','blob',pin]);req(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==pin,'blob '+name);(work/name).write_bytes(raw)
    if name.endswith('.py'):compile(raw,name,'exec')
   gates['source_pins']='PASS'
   def arc(k):
    name,pin=ARCHIVES[k];p=downloads/name;req(p.is_file() and digest(p)==pin,'archive '+name);return p
   # Run smaller independent selected export replays before ISTAT SQL.
   for name,script,key,arg,qa_name,csv_name in [('historical_macro','prepare_historical_macro.py','evidence','--evidence','historical_macro_qa.json','historical_macro_cells.csv.gz'),('historical_tourism','prepare_historical_tourism.py','evidence','--evidence','historical_tourism_qa.json','historical_tourism.csv.gz'),('mit','extract_mit_road_summary.py','tourism','--archive','mit_road_summary_qa.json','mit_road_summary.csv'),('oil','prepare_oil_delta.py','evidence','--evidence','oil_delta_normalization_qa.json','oil_delta.csv.gz')]:
    try:
     source=arc(key);expected=read(work/qa_name)
     generated_qa='oil_delta_qa.json' if name=='oil' else qa_name
     stage=export_cache(cache,name,generated_qa,csv_name,expected)
     reused=stage is not None
     if stage is None:
      stage=Path(tempfile.mkdtemp(prefix=name+'-',dir=cache));run(name,[sys.executable,'-B',work/script,arg,source,'--out',stage])
     actual=read(stage/generated_qa);req(actual==expected and digest(stage/csv_name)==expected['csv_sha256'],'frozen export/QA mismatch '+name)
     shutil.copyfile(stage/generated_qa,out/qa_name);gates[name]='PASS';print('EXPORT_CACHE_REUSED' if reused else 'EXPORT_REPLAY_PASS',name,flush=True)
    except Exception as e:gates[name]='FAIL: '+str(e);print('EXPORT_REPLAY_FAIL',name,str(e),flush=True)
   run('istat_fixture',[sys.executable,'-B',work/'test_istat_native.py']);gates['istat_fixture']='PASS'
   frozen=read(work/'istat_native_normalization_qa.json');ex={g['scope']:g for g in frozen['scope_outputs']};native=cache/'istat-native-90b269b5695e';native.mkdir(exist_ok=True);groups=[]
   args=[]
   for k in ('economic','employment','tourism'):args.extend(['--'+k,arc(k)])
   for i,group in enumerate(frozen['replay_groups'],1):
    dest=native/('group-%02d'%i);dest.mkdir(exist_ok=True);qpath=dest/'istat_native_qa.json'
    if not qpath.exists():run('istat_group_%02d'%i,[sys.executable,'-B',work/'prepare_istat_native.py',*args,'--out',dest,'--scopes',*group['scopes']])
    q=read(qpath);req({g['scope'] for g in q['groups']}==set(group['scopes']),'group scope')
    for g in q['groups']:
     for field in ('unique','physical'):
      for state in ('numeric','missing'):g[field].setdefault(state,0)
     e=ex[g['scope']];p=dest/(g['scope']+'.jsonl.gz');req(all(g[k]==e[k] for k in ('series','unique','physical','repeated','semantic_sha256')) and digest(p)==g['output_sha256'],'scope pin '+g['scope']);groups.append(g)
     target=native/p.name
     if not target.exists():shutil.copyfile(p,target)
     req(digest(target)==g['output_sha256'],'cache copy pin')
    shutil.copyfile(qpath,out/('istat_group_%02d_qa.json'%i))
   req(len(groups)==19 and len({g['scope'] for g in groups})==19,'scope census');gates['istat_native']='PASS';sql_gate(native,groups,out/'istat_sql_qa.json',paths);gates['istat_sql']='PASS'
 except Exception as e:error=str(e);print('GATE_ERROR',error,flush=True)
 status='CAT4_REMAINING_OWNER_PASS_REVIEW_PENDING' if error is None and set(gates)=={'fixture','source_pins','historical_macro','historical_tourism','mit','oil','istat_fixture','istat_native','istat_sql'} and all(v=='PASS' for v in gates.values()) else 'CAT4_REMAINING_PARTIAL'
 report={'status':status,'error':error,'gates':gates,'runner_sha256':digest(Path(__file__)),'source_pins':PINS,'outputs':[{'path':p.name,'bytes':p.stat().st_size,'sha256':digest(p)} for p in sorted(out.iterdir()) if p.is_file()]};write(out/'gate_report.json',report);zp=out.with_name(out.name+'_EVIDENCE.zip')
 with zipfile.ZipFile(zp,'x',zipfile.ZIP_DEFLATED) as z:
  for p in sorted(out.iterdir()):
   if p.is_file():z.write(p,p.name)
 with zipfile.ZipFile(zp) as z:req(z.testzip() is None,'ZIP CRC')
 print(status,'\nEVIDENCE:',zp,'\nSHA256:',digest(zp),flush=True);return 0 if status.endswith('PASS_REVIEW_PENDING') else 2

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--self-test',action='store_true')
 for n in ('repo','downloads','cache'):p.add_argument('--'+n,type=Path)
 a=p.parse_args()
 if a.self_test:selftest()
 else:
  req(all(getattr(a,n) is not None for n in ('repo','downloads','cache')),'required paths');raise SystemExit(main(a.repo,a.downloads,a.cache))
