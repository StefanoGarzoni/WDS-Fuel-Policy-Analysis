#!/usr/bin/env python3
"""Cat4 document and oil revision candidate: exact SQL persistence, no oil activation."""
import argparse, collections, csv, datetime as dt, gzip, hashlib, io, json, os, re, secrets, shutil, subprocess, time, zipfile
from decimal import Decimal
from pathlib import Path

GIB=1024**3
IMAGE='mcr.microsoft.com/mssql/server:2022-latest'
PREFIX='SOCIOECONOMIC_DEMAND__'
OIL='FUEL_MARKET__OIL_IMPORTS_STOCKS'
ARCHIVES={
 'economic':('WDS_CAT4_ISTAT_CONTROLS_20261204-210312_EVIDENCE.zip','66f1dc57fd9988c90fd2c2f34ff7da42a4429ca245223ae4452f8f90815f0b47'),
 'employment':('WDS_CAT4_ISTAT_EMPLOYMENT_R3_20261205-150811_EVIDENCE.zip','8c7dc01c3ab51149c9fcff9ecd614ec3a845cf4eea9d0b4c43d111f60736fb74'),
 'traffic':('WDS_CAT4_TRAFFIC_TOURISM_20261205-181234_EVIDENCE.zip','629ec35ed9748573925e71a06dcbc61d7ca8768d6c02b8637bcd8e2e3148b04b'),
 'traffic_delta':('WDS_CAT4_TRAFFIC_TOURISM_R2_20261206-094832_EVIDENCE.zip','e256ab420da9ab89525ff8f47795e4f5a005259f45e1f2daca0738bbf29faee9'),
 'macro':('WDS_CAT4_EUROSTAT_MACRO_20261205-160358_EVIDENCE.zip','55843ef4d00d3be7fcb720bb1310bcef2b7675441900a55ba037956da0a74ff1'),
}
EXPORTS={
 'historical_macro':('historical_macro_cells.csv.gz','373128d7774b8add0ce01b249a1c1ee51496baec70412fec6f60395c84f459d6',36074),
 'historical_tourism':('historical_tourism.csv.gz','03e629be0635ccc5d9d675255c477d7784c01c00046260c0b9166ac823af7b93',1174),
 'mit':('mit_road_summary.csv','4e0705bf6476e1f784e8012d73a1243fdc9157c48b103c8597d5f09b25b6c668',260),
 'oil':('oil_delta.csv.gz','4faf9c2965c984989fd1d8d6fdd382e0a1969c68df6d768662f54e4437dcbe24',151522),
}
OIL_PINS={
 'nrg_stk_oilm':('5769e06b43131ff73be6cce0a0f0b1089dc6a654','8dac7006fe8b52946dafe1dc94822949d01b7d2ac5d6b131b42b47ac5e419e19','004ee067af7519f7b34a46b79c6f83d7ec2c4d3fb0e8fb09bbb2be261ecfbacc',38365,37915,450),
 'nrg_ti_oilm':('ab099bbe50d262d5630e649eb6e723f4d4981a6c','c517110aa35957707b66b714f24ffc138976099938bc2c425a8d731e030adf41','4ad8a67ebd8a65689d0f9087c6f72adfcddaef7ab9b29840998e88c42ce9d594',113157,112914,243),
}
NATIVE_PREFIX='01-data-collection/socioeconomic-demand/'
OLD_PREFIX='01-data-collection/fuel-market/oil-imports-stocks/raw/'
PROVENANCE_BLOB='0920446f1e0674812a7310d8033e1db436c5d79a'
EURO_QA_BLOB='3ff2a8e779a3dd3b7b76fb95f4670c4590ea7e5e'
ISTAT_QA_BLOB='90b269b5695ed32c6dca18bba981ee72f99dd9d3'
MAIN_PIN='620d4c1a2777bd465a64d82b15332081785868be'

def req(ok,msg):
 if not ok:raise ValueError(msg)
def j(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def sha(b):return hashlib.sha256(b).hexdigest()
def fp(x):return sha(j(x).encode())
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n',encoding='utf-8')
def blob(repo,pin):
 b=subprocess.check_output(['git','-C',str(repo),'cat-file','blob',pin])
 req(hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==pin,'Git blob '+pin);return b
def decimal_text(v,scale=12,whole=26):
 d=Decimal(v);req(d.is_finite(),'non-finite decimal')
 if not d:return '0'
 sign,ds,e=d.as_tuple()
 while ds[-1]==0:ds=ds[:-1];e+=1
 return None if e< -scale or len(ds)+e>whole else format(Decimal((sign,ds,e)),'f')
def width(s,n):
 req(isinstance(s,str) and len(s.encode('utf-16-le'))<=2*n,'field width');return s
def rows_from_cache(cache,name):
 file,pin,n=EXPORTS[name]
 for p in sorted(cache.glob(name+'-*/'+file)):
  if p.is_file() and digest(p)==pin:
   opener=gzip.open if file.endswith('.gz') else open
   with opener(p,'rt',encoding='utf-8',newline='') as f:
    reader=csv.DictReader(f);req(reader.fieldnames and len(set(reader.fieldnames))==len(reader.fieldnames),'CSV header');rows=list(reader)
   req(len(rows)==n and all(None not in r and all(isinstance(v,str) for v in r.values()) for r in rows),'CSV census/shape '+name)
   return rows
 raise ValueError('verified cached export unavailable '+name)

class Originals:
 def __init__(self,downloads):
  self.z={};self.receipts={};self.by_sha=collections.defaultdict(list);self.used=collections.defaultdict(set);self.verified=set()
  try:
   for label,(file,pin) in ARCHIVES.items():
    p=downloads/file;req(p.is_file() and digest(p)==pin,'archive pin '+label);z=zipfile.ZipFile(p);self.z[label]=z
    m=json.loads(z.read('manifest.json'));rs=m['receipts'];req(rs==json.loads(z.read('receipts.json')),'receipt manifest '+label);self.receipts[label]=rs
    for rid,r in rs.items():
     if r['status']=='OK':
      req(re.fullmatch(r'[0-9a-f]{64}',r['sha256']) and r['path'] in z.namelist(),'raw receipt identity')
      self.by_sha[r['sha256']].append((label,rid,r))
  except BaseException:self.close();raise
 def close(self):
  for z in self.z.values():z.close()
 def raw(self,h,role):
  req(h in self.by_sha,'raw object unavailable '+h)
  label,rid,r=self.by_sha[h][0];b=self.z[label].read(r['path'])
  req(sha(b)==h and len(b)==r['size_bytes'],'raw member SHA/size '+h)
  self.verified.add(h);self.used[h].add(role)
  return b,width(ARCHIVES[label][0]+'!/'+r['path'],500)
 def mark(self,h,role):
  if h not in self.verified:self.raw(h,role)
  else:self.used[h].add(role)
 def inventory(self):
  result=[]
  for label,rs in self.receipts.items():
   for rid,r in sorted(rs.items()):
    h=r.get('sha256');status=r['status'];family=str(r.get('family') or rid);kind=r.get('kind')
    quarantined='anas' in (family+' '+str(r.get('path',''))).lower() and kind=='pdf'
    result.append({'archive':label,'receipt':rid,'status':status,'family':family,'kind':kind,'path':r.get('path'),'sha256':h,'bytes':r.get('size_bytes'),'verified_selected':h in self.verified,'roles':sorted(self.used.get(h,())),'disposition':'QUARANTINE_ANAS_RIGHTS_REVIEW' if quarantined else 'SELECTED_ORIGINAL_RIGHTS_REVIEW' if h in self.used else 'UNSELECTED_OR_FAILED_REVIEW'})
  return result

def native_inventory(repo,orig,remaining_cache,euro_cache):
 e=json.loads(blob(repo,EURO_QA_BLOB));i=json.loads(blob(repo,ISTAT_QA_BLOB))
 for q in e['flows']:
  p=euro_cache/'eurostat-native-3ff2a8e779a3'/(q['code']+'.jsonl.gz')
  # Frozen export pin, not a second normalization.
  req(p.is_file() and digest(p)==q['output_sha256'],'Eurostat cache pin '+q['code'])
  with gzip.open(p,'rt',encoding='utf-8') as f:h=json.loads(f.readline())
  req(h['code']==q['code'] and h['data_sha256']==q['data_sha256'] and h['metadata_sha256']==q['metadata_sha256'],'Eurostat header pin')
  for k in ('data_sha256','metadata_sha256'):orig.mark(h[k],'eurostat:'+q['code']+':'+k)
 for q in i['scope_outputs']:
  p=remaining_cache/'istat-native-90b269b5695e'/(q['scope']+'.jsonl.gz')
  req(p.is_file() and digest(p)==q['sha256'],'ISTAT cache pin '+q['scope'])
  with gzip.open(p,'rt',encoding='utf-8') as f:h=json.loads(f.readline())
  req(h['scope']==q['scope'],'ISTAT scope header')
  for r in h['responses']:
   for k in ('data_sha256','metadata_sha256'):orig.mark(r[k],'istat:'+q['scope']+':'+k)

def document_rows(exports,orig,snapshots):
 objects={};docs=[];counts=collections.Counter();parent_cache={};seen=set()
 def register(s,root,child,member):
  k=fp([s,root,child,member])
  if k not in objects:
   if root not in parent_cache:parent_cache[root]=orig.raw(root,'document')
   b,path=parent_cache[root];snapshots[s,root]=(s,root,path,None,None)
   if child!=root:
    with zipfile.ZipFile(io.BytesIO(b)) as z:req(sha(z.read(member))==child,'nested workbook SHA')
   objects[k]=(k,s,root,child,width(member,500))
  return k
 for kind in ('historical_macro','historical_tourism','mit'):
  for r in exports[kind]:
   if kind=='historical_macro':
    s=PREFIX+'ECONOMIC_CONTROLS';req(r['source_id']==s,'macro source')
    root,child,member=r['parent_sha256'],r['workbook_sha256'],r['member'];loc=[r['sheet'],int(r['row']),int(r['column'])]
    year,month=int(r['year']),0;measure=r['measure'];state=r['state'];raw=r['original_value'];analytic=raw if state=='numeric' else None;unit=r['unit']
   elif kind=='historical_tourism':
    s=PREFIX+'TOURISM_SEASONALITY';root,child,member=r['parent_sha'],r['workbook_sha'],r['member'];loc=[r['sheet'],int(r['row']),int(r['column'])]
    year,month=int(r['year']),int(r['month']);measure=r['measure'];state='numeric';raw=r['native_value'];analytic=r['analytic_value'];unit=r['analytic_unit']
   else:
    s=PREFIX+'TRAFFIC_ACTIVITY';req(r['source_id']==s,'MIT source')
    root=child=r['snapshot_sha256'];member=r['report'];loc=[int(r['page']),r['table'],r['bbox_pdf_points']]
    year,month=int(r['year']),int(r['end_month']);measure='reported_change';state='numeric';raw=r['raw_percent'];analytic=r['value_percent'];unit='percent'
   req(1900<=year<=2100 and 0<=month<=12 and state in ('numeric','missing','outside_published_scope'),'document period/state')
   obj=register(s,root,child,member);key=fp([obj,loc]);req(key not in seen,'duplicate document coordinate');seen.add(key)
   value=decimal_text(analytic) if analytic is not None else None
   payload=width(j(r),4000)
   docs.append((key,obj,kind,year,month,width(measure,64),state,width(raw,128),width(unit,64),value,width(j(loc),512),payload,sha(payload.encode())))
   counts[kind+'|'+state]+=1
   if analytic is not None and value is None:counts[kind+'|unprojectable']+=1
 req(len(docs)==37508,'document total')
 return sorted(objects.values()),sorted(docs),dict(counts)

def check_changed_cells(raw,rows,side):
 expected=collections.defaultdict(list)
 for r in rows:expected[int(r[side+'_tsv_row'])].append(r)
 checked=0
 with gzip.GzipFile(fileobj=io.BytesIO(raw)) as f:
  h=f.readline().decode('utf-8-sig').rstrip('\r\n').split('\t');axis={t.strip():i for i,t in enumerate(h[1:])};req(len(axis)==len(h)-1,'oil axis')
  for line_no,line in enumerate(f,2):
   if line_no not in expected:continue
   v=line.decode().rstrip('\r\n').split('\t');req(len(v)==len(h),'oil row width')
   for r in expected[line_no]:
    req(v[0]==r['original_series_key'] and v[axis[r['period_start'][:7]]+1]==r[side+'_raw_cell'],'oil '+side+' exact token')
    checked+=1
 req(checked==len(rows),'oil changed coordinate census')

def oil_rows(repo,export,orig,snapshots):
 pairs=[];out=[];seen=set()
 for code,(gitpin,old,new,n,added,revised) in OIL_PINS.items():
  rs=[r for r in export if r['dataset_code']==code];req(len(rs)==n,'oil scope count')
  oldraw=blob(repo,gitpin);req(sha(oldraw)==old,'old original SHA')
  newraw,path=orig.raw(new,'oil_refresh:'+code)
  snapshots[OIL,old]=(OIL,old,OLD_PREFIX+'eurostat_'+code+'_2026-11-22.tsv.gz',None,None)
  snapshots[OIL,new]=(OIL,new,path,None,None)
  check_changed_cells(oldraw,rs,'old');check_changed_cells(newraw,rs,'new')
  pair=fp([OIL,code,old,new]);pairs.append((pair,OIL,code,old,new,n,added,revised,'CANDIDATE'))
  counts=collections.Counter()
  for r in rs:
   req(r['source_id']==OIL and r['old_sha']==old and r['new_sha']==new and r['unit_code']=='THS_T','oil provenance')
   k=fp([pair,r['original_series_key'],r['period_start']]);req(k not in seen,'duplicate oil key');seen.add(k)
   kind=r['change_kind'];counts[kind]+=1
   req((kind=='missing_to_numeric' and r['old_state']=='missing' and r['old_numeric_text']==':') or (kind=='numeric_value_change' and r['old_state']=='numeric' and Decimal(r['old_numeric_text'])!=Decimal(r['new_numeric_text'])),'oil transition')
   dec=decimal_text(r['new_decimal'],6,24);req(dec is not None and Decimal(dec)==Decimal(r['new_numeric_text']),'oil exact decimal')
   payload=width(j(r),4000)
   out.append((k,pair,width(r['original_series_key'],140),r['period_start'],kind,width(r['new_raw_cell'],128),dec,payload,sha(payload.encode())))
  req(counts=={'missing_to_numeric':added,'numeric_value_change':revised},'oil transitions')
 req(len(out)==151522,'oil full census');return sorted(pairs),sorted(out)

DDL=[
"""CREATE TABLE wds.cat4_document_objects(object_key CHAR(64) PRIMARY KEY, source_id VARCHAR(64) NOT NULL, parent_sha CHAR(64) NOT NULL, object_sha CHAR(64) NOT NULL, member NVARCHAR(500) NOT NULL, FOREIGN KEY(source_id,parent_sha) REFERENCES wds.source_snapshots(source_id,snapshot_sha256))""",
"""CREATE TABLE wds.cat4_document_cells(cell_key CHAR(64) PRIMARY KEY, object_key CHAR(64) NOT NULL REFERENCES wds.cat4_document_objects(object_key), scope VARCHAR(64) NOT NULL, ref_year INT NOT NULL CHECK(ref_year BETWEEN 1900 AND 2100), ref_month INT NOT NULL CHECK(ref_month BETWEEN 0 AND 12), measure VARCHAR(64) NOT NULL, state VARCHAR(32) NOT NULL CHECK(state IN ('numeric','missing','outside_published_scope')), raw_value NVARCHAR(128) NOT NULL, unit VARCHAR(64) NOT NULL, projected DECIMAL(38,12) NULL, locator NVARCHAR(512) NOT NULL, payload NVARCHAR(4000) NOT NULL, payload_sha CHAR(64) NOT NULL, CHECK(state='numeric' OR projected IS NULL))""",
"""CREATE TABLE wds.cat4_oil_revision_pairs(pair_key CHAR(64) PRIMARY KEY, source_id VARCHAR(64) NOT NULL CHECK(source_id='FUEL_MARKET__OIL_IMPORTS_STOCKS'), dataset_code VARCHAR(16) NOT NULL CHECK(dataset_code IN ('nrg_stk_oilm','nrg_ti_oilm')), old_sha CHAR(64) NOT NULL, new_sha CHAR(64) NOT NULL, expected_rows INT NOT NULL, additions INT NOT NULL, revisions INT NOT NULL, status VARCHAR(16) NOT NULL CHECK(status='CANDIDATE'), UNIQUE(source_id,dataset_code,old_sha,new_sha), FOREIGN KEY(source_id,old_sha) REFERENCES wds.source_snapshots(source_id,snapshot_sha256), FOREIGN KEY(source_id,new_sha) REFERENCES wds.source_snapshots(source_id,snapshot_sha256), CHECK(old_sha<>new_sha AND additions>=0 AND revisions>=0 AND expected_rows=additions+revisions))""",
"""CREATE TABLE wds.cat4_oil_revisions(revision_key CHAR(64) PRIMARY KEY, pair_key CHAR(64) NOT NULL REFERENCES wds.cat4_oil_revision_pairs(pair_key), original_series_key VARCHAR(140) COLLATE Latin1_General_BIN2 NOT NULL, period_start DATE NOT NULL, change_kind VARCHAR(32) NOT NULL CHECK(change_kind IN ('missing_to_numeric','numeric_value_change')), raw_token NVARCHAR(128) NOT NULL, quantity_thousand_tonnes DECIMAL(30,6) NOT NULL, payload NVARCHAR(4000) NOT NULL, payload_sha CHAR(64) NOT NULL, UNIQUE(pair_key,original_series_key,period_start), CHECK(DAY(period_start)=1))""",
]
def compare_rows(cur,table,rows,keycols,dec_cols=(),date_cols=()):
 actual=cur.execute('SELECT * FROM '+table+' ORDER BY '+keycols)
 for i,r in enumerate(rows):
  got=actual.fetchone();req(got is not None,'missing SQL row '+table)
  expected=list(r);got=list(got)
  for k in dec_cols:expected[k]=None if expected[k] is None else Decimal(expected[k])
  for k in date_cols:got[k]=str(got[k])
  req(got==expected,'exact SQL readback '+table+' row '+str(i))
 req(actual.fetchone() is None,'extra SQL row '+table)

def put(cur,table,rows,keycols,dec_cols=(),date_cols=(),guard=lambda:None):
 n=cur.execute('SELECT COUNT_BIG(*) FROM '+table).fetchone()[0]
 if n:
  req(n==len(rows),'conflicting replay census '+table);compare_rows(cur,table,rows,keycols,dec_cols,date_cols);return 0
 if not rows:return 0
 marks=['?']*len(rows[0])
 for k in dec_cols:marks[k]='CONVERT(decimal(30,6),CAST(? AS varchar(64)))' if table.endswith('oil_revisions') else 'CONVERT(decimal(38,12),CAST(? AS varchar(64)))'
 for k in date_cols:marks[k]='CONVERT(date,CAST(? AS varchar(10)),23)'
 cur.fast_executemany=True
 try:
  for i in range(0,len(rows),5000):cur.executemany('INSERT INTO '+table+' VALUES ('+','.join(marks)+')',rows[i:i+5000]);guard()
 finally:cur.fast_executemany=False
 compare_rows(cur,table,rows,keycols,dec_cols,date_cols);return len(rows)

def docker(*args,env=None):return subprocess.check_output(['docker',*args],stderr=subprocess.STDOUT,env=env).decode().strip()
def sql_gate(repo,paths,out,snapshots,objects,docs,pairs,revisions):
 import pyodbc
 req(docker('info','--format','{{.OSType}}')=='linux','Linux Docker required')
 image=docker('image','inspect',IMAGE,'--format','{{.Id}}');req(re.fullmatch(r'sha256:[0-9a-f]{64}',image),'image pin');req('ODBC Driver 18 for SQL Server' in pyodbc.drivers(),'ODBC 18')
 source_ids=sorted({x[0] for x in snapshots.values()});catalog_path='01-data-collection/database/source_catalog.csv'
 catalog=subprocess.check_output(['git','-C',str(repo),'cat-file','blob',MAIN_PIN+':'+catalog_path]).decode('utf-8-sig')
 sources=sorted((r['source_id'],r['category'],r['dataset_slug'],r['official_url']) for r in csv.DictReader(io.StringIO(catalog)) if r['source_id'] in source_ids)
 req(len(sources)==len(source_ids) and {r[0] for r in sources}==set(source_ids),'canonical registry IDs')
 specs=[('wds.data_sources',sources,'source_id',(),()),('wds.source_snapshots',sorted(snapshots.values()),'source_id,snapshot_sha256',(),()),('wds.cat4_document_objects',objects,'object_key',(),()),('wds.cat4_document_cells',docs,'cell_key',(9,),()),('wds.cat4_oil_revision_pairs',pairs,'pair_key',(),()),('wds.cat4_oil_revisions',revisions,'revision_key',(6,),(3,))]
 name='wds-cat4-docs-'+secrets.token_hex(6);pwd='Wds!'+secrets.token_urlsafe(24)+'9a';env=os.environ.copy();env['MSSQL_SA_PASSWORD']=pwd;conn=None;created=False
 def guard():
  free=min(shutil.disk_usage(p).free for p in paths);req(free>=12*GIB,'host free space guard')
  req(int(docker('exec',name,'df','-Pk','/var/opt/mssql').splitlines()[-1].split()[3])*1024>=12*GIB,'Docker free space guard');return free
 try:
  docker('run','-d','--name',name,'--label','wds.cat4.documents=true','--memory','3g','--cpus','2','-e','ACCEPT_EULA=Y','-e','MSSQL_PID=Developer','-e','MSSQL_SA_PASSWORD','-e','MSSQL_MEMORY_LIMIT_MB=2048','-p','127.0.0.1::1433',image,env=env);created=True
  port=docker('port',name,'1433/tcp').rsplit(':',1)[1];end=time.monotonic()+240
  while time.monotonic()<end:
   try:conn=pyodbc.connect(f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes;DATABASE=master',timeout=3,autocommit=True);break
   except pyodbc.Error:time.sleep(3)
  req(conn is not None,'SQL startup');cur=conn.cursor();version=cur.execute("SELECT CONVERT(varchar(128),SERVERPROPERTY('ProductVersion'))").fetchone()[0];guard()
  cur.execute("CREATE DATABASE WDS_cat4_docs ON PRIMARY (NAME=WDS_cat4_docs,FILENAME='/var/opt/mssql/data/WDS_cat4_docs.mdf',SIZE=64MB,FILEGROWTH=64MB,MAXSIZE=2048MB) LOG ON (NAME=WDS_cat4_docs_log,FILENAME='/var/opt/mssql/data/WDS_cat4_docs.ldf',SIZE=64MB,FILEGROWTH=64MB,MAXSIZE=1024MB)")
  cur.execute('ALTER DATABASE WDS_cat4_docs SET RECOVERY SIMPLE');cur.execute('USE WDS_cat4_docs');conn.autocommit=False;cur.execute('SET XACT_ABORT ON')
  cur.execute(blob(repo,PROVENANCE_BLOB).decode('utf-8'))
  for q in DDL:cur.execute(q)
  conn.commit();reports={}
  for table,rows,keys,dc,dates in specs:
   n=put(cur,table,rows,keys,dc,dates,guard);req(n==len(rows),'first load');reports[table]={'rows':n};print('SQL_FIRST_PASS',table,n,flush=True)
  conn.commit()
  for table,rows,keys,dc,dates in specs:
   req(put(cur,table,rows,keys,dc,dates,guard)==0,'second load not zero');reports[table]['second_load']=0;reports[table]['exact_readback_twice']=True
  conn.commit()
  # Deliberately conflicting replay; rollback of a prior modification in the same transaction.
  cur.execute("UPDATE wds.cat4_document_cells SET payload_sha=REPLICATE('0',64) WHERE cell_key=?",docs[0][0])
  try:put(cur,'wds.cat4_document_cells',docs,'cell_key',(9,))
  except ValueError:conn.rollback()
  else:raise AssertionError('conflict accepted')
  for table,rows,keys,dc,dates in specs:compare_rows(cur,table,rows,keys,dc,dates)
  req(cur.execute("SELECT COUNT(*) FROM wds.cat4_oil_revision_pairs WHERE status<>'CANDIDATE'").fetchone()[0]==0,'oil activation forbidden')
  req(cur.execute('SELECT COUNT(*) FROM sys.foreign_keys WHERE is_disabled=1 OR is_not_trusted=1').fetchone()[0]==0,'FK trust')
  req(cur.execute('SELECT COUNT(*) FROM sys.check_constraints WHERE is_disabled=1 OR is_not_trusted=1').fetchone()[0]==0,'CHECK trust')
  write(out,{'status':'CAT4_DOC_OIL_CANDIDATE_SQL_PASS','server_version':version,'image_id':image,'tables':reports,'conflict_rollback':'PASS','oil_activation':'NOT_PERMITTED','min_final_sample_free_bytes':guard()})
 finally:
  try:
   if conn is not None:conn.close()
  finally:
   if created:docker('rm','-f','-v',name)

def selftest():
 req(decimal_text('1.0000000000000')=='1' and decimal_text('1e-13') is None and decimal_text('0')=='0','decimal fixture')
 row={'old_tsv_row':'2','original_series_key':'M,X,Y,THS_T,IT','period_start':'2026-07-01','old_raw_cell':': '}
 raw=gzip.compress(b'freq,a,b,unit,geo\\TIME_PERIOD\t2026-07 \nM,X,Y,THS_T,IT\t: \n')
 check_changed_cells(raw,[row],'old')
 try:check_changed_cells(raw,[{**row,'old_raw_cell':'0'}],'old')
 except ValueError:pass
 else:raise AssertionError('oil mismatch accepted')
 print('DOC_OIL_FIXTURE_PASS',flush=True)

def main(repo,downloads,remaining_cache,euro_cache):
 out=downloads/('WDS_CAT4_DOC_OIL_'+dt.datetime.now().strftime('%Y%m%d-%H%M%S-%f'));out.mkdir();error=None;orig=None;gates={}
 try:
  paths=[downloads,remaining_cache,euro_cache]
  if os.name=='nt':
   p=Path(os.environ['LOCALAPPDATA'])/'Docker/wsl/disk/docker_data.vhdx';req(p.is_file(),'Docker VHDX location');paths.append(p.parent)
  req(all(shutil.disk_usage(p).free>=16*GIB for p in paths),'16 GiB start guard')
  selftest();gates['fixture']='PASS'
  orig=Originals(downloads);gates['archives']='PASS'
  native_inventory(repo,orig,remaining_cache,euro_cache);gates['native_originals']='PASS';print('NATIVE_ORIGINALS_PASS',len(orig.verified),flush=True)
  exports={name:rows_from_cache(remaining_cache,name) for name in EXPORTS};gates['exports']='PASS';print('EXPORT_PINS_PASS',flush=True)
  snapshots={};objects,docs,counts=document_rows(exports,orig,snapshots);gates['document_lineage']='PASS'
  pairs,revisions=oil_rows(repo,exports['oil'],orig,snapshots);gates['oil_changed_originals']='PASS';print('OIL_CHANGED_BOTH_ORIGINALS_PASS',len(revisions),flush=True)
  write(out/'source_inventory.json',orig.inventory());write(out/'document_qa.json',{'objects':len(objects),'cells':len(docs),'counts':counts,'registered_root_snapshots':len(snapshots),'oil_revisions':len(revisions),'oil_pairs':len(pairs)})
  sql_gate(repo,paths,out/'sql_qa.json',snapshots,objects,docs,pairs,revisions);gates['sql']='PASS'
 except Exception as e:error=str(e);print('GATE_ERROR',error,flush=True)
 finally:
  if orig is not None:orig.close()
 status='CAT4_DOC_OIL_OWNER_PASS_REVIEW_PENDING' if error is None and set(gates)=={'fixture','archives','native_originals','exports','document_lineage','oil_changed_originals','sql'} and all(v=='PASS' for v in gates.values()) else 'CAT4_DOC_OIL_PARTIAL'
 write(out/'gate_report.json',{'status':status,'error':error,'gates':gates,'runner_sha256':digest(Path(__file__)),'outputs':[{'path':p.name,'bytes':p.stat().st_size,'sha256':digest(p)} for p in sorted(out.iterdir()) if p.is_file()]})
 zp=out.with_name(out.name+'_EVIDENCE.zip')
 with zipfile.ZipFile(zp,'x',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
  for p in sorted(out.iterdir()):
   if p.is_file():z.write(p,p.name)
 with zipfile.ZipFile(zp) as z:req(z.testzip() is None,'ZIP CRC')
 print(status,'\nEVIDENCE:',zp,'\nSHA256:',digest(zp),flush=True);return 0 if status.endswith('PASS_REVIEW_PENDING') else 2

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--self-test',action='store_true')
 for n in ('repo','downloads','remaining-cache','euro-cache'):p.add_argument('--'+n,type=Path)
 a=p.parse_args()
 if a.self_test:selftest()
 else:
  req(all(getattr(a,n) is not None for n in ('repo','downloads','remaining_cache','euro_cache')),'required paths')
  raise SystemExit(main(a.repo,a.downloads,a.remaining_cache,a.euro_cache))
