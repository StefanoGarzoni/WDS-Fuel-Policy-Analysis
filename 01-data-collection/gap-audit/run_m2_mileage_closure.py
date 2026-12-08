#!/usr/bin/env python3
"""One owner batch: pinned frozen coverage, scoped 001/079 SQL, private raw/structured publication.
No main mutation, no full integrated database, no data source reacquisition.
"""
import argparse, csv, datetime as dt, hashlib, io, json, os, re, secrets, shutil, subprocess, sys, tempfile, time, zipfile
from pathlib import Path
from decimal import Decimal
from prepare_mileage import req,sha,digest,js,fp,write,extract,SOURCE,URL21
import audit_frozen_coverage as coverage
REPO=coverage.REPO; BRANCH='work/cat4-mase-consumption-20261203'; BASE='01-data-collection/'; SUB=BASE+'socioeconomic-demand/'; AUDIT=BASE+'gap-audit/'; TAG='m2-istat-mileage-20261208'; RAW='WDS_M2_ISTAT_MILEAGE_RAW.zip'; STRUCT='WDS_M2_ISTAT_MILEAGE_STRUCTURED.zip'; GIB=1024**3
HELPERS={'run_cat4_doc_oil_gate.py':'347752f001cc4bb6fe4cff96dbf931c526c00437','publish_cat4_open_inputs.py':'2d31d18883802bc0995fdfc4f8d7c04ace16ee82'}
DDL={'001_provenance.sql':'0920446f1e0674812a7310d8033e1db436c5d79a','079_cat4_document_native.sql':'049cace58e62bd6cb37e20b8184f024788b63c56'}
SOURCE_ROW=(SOURCE,'socioeconomic-demand','traffic-activity/istat-mileage','wds.cat4_document_objects + wds.cat4_document_cells','ddl_defined',URL21)

def run(*args,timeout=240,env=None):
 p=subprocess.run([str(x) for x in args],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout,env=env)
 if p.returncode:raise RuntimeError(str(args[0])+' '+str(args[1])+' failed: '+p.stderr.decode('utf-8','replace')[-1000:])
 return p.stdout

def blob(repo,ref,path,pin=None):
 b=run('git','-C',repo,'cat-file','blob',ref+':'+path)
 if pin:req(hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==pin,'Git blob pin '+path)
 return b

def verify_bundle(root):
 m=json.loads((root/'manifest.json').read_bytes());files={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file() and '__pycache__' not in p.parts};req(files==set(m['members'])|{'manifest.json'},'handoff inventory')
 for name,x in m['members'].items():
  p=root/name;req(p.stat().st_size==x['bytes'] and digest(p)==x['sha256'],'handoff member '+name)
 return m

def replay(root):
 rows,objects,snapshots,profiles,recon=extract(root);p=root/'structured'
 req((p/'mileage_cells.jsonl').read_bytes()==''.join(js(r)+'\n' for r in rows).encode('utf-8'),'exact JSONL replay')
 for n,actual in [('mileage_objects.json',objects),('mileage_snapshots.json',snapshots),('mileage_reconciliation.json',recon)]:req(json.loads((p/n).read_bytes())==actual,'exact '+n)
 qa=json.loads((p/'mileage_qa.json').read_bytes());req(qa['counts']=={'positions':4753,'numeric':4559,'markers':194,'unlabelled':34,'generic_view_candidates':52,'objects':48,'workbooks':3},'reviewed counts');req(qa['profiles']==profiles,'edition count replay')
 return rows,objects,snapshots,qa

def helpers(repo,head,work):
 folder=work/'helpers';folder.mkdir();sys.path.insert(0,str(folder))
 for name,pin in HELPERS.items():
  b=blob(repo,head,SUB+name,pin);compile(b,name,'exec');(folder/name).write_bytes(b)
 import run_cat4_doc_oil_gate as g
 import publish_cat4_open_inputs as op
 return g,op

def sql_rows(rows,objects,snapshots):
 base='https://github.com/'+REPO+'/releases/download/'+TAG+'/'+RAW+'!/raw/'
 ss=sorted((SOURCE,x['sha256'],base+x['filename'],None,None) for x in snapshots)
 oo=sorted((x['object_key'],SOURCE,x['parent_sha'],x['object_sha'],x['member']) for x in objects)
 dd=[]
 for x in rows:
  payload=js(x);loc=js([x['sheet'],x['coordinate']]);dd.append((x['cell_key'],x['object_key'],'istat_mileage_'+x['edition'],x['year'],0,x['measure'],x['state'],x['raw_value'],x['unit'],x['projected'],loc,payload,sha(payload.encode('utf-8')),x['analytical_role']))
  req(x['cell_key']==fp([x['object_key'],[x['sheet'],x['coordinate']]]),'canonical locator')
 req(len({r[0] for r in dd})==4753 and len(oo)==48 and len(ss)==3,'canonical rows')
 return ss,oo,sorted(dd)

def sql_gate(a,g,rows,objects,snapshots,out):
 import pyodbc
 ss,oo,dd=sql_rows(rows,objects,snapshots)
 backing=Path(os.environ['LOCALAPPDATA'])/'Docker/wsl/disk/docker_data.vhdx';req(backing.is_file(),'Docker VHDX pin');paths=[a.downloads,backing.parent]
 req(min(shutil.disk_usage(p).free for p in paths)>=16*GIB,'16 GiB start guard')
 req(g.docker('info','--format','{{.OSType}}')=='linux' and 'ODBC Driver 18 for SQL Server' in pyodbc.drivers(),'SQL environment')
 image=g.docker('image','inspect',g.IMAGE,'--format','{{.Id}}');req(image=='sha256:4525e3efac9f3e241cb003bb2ff2a82818b502f37e12049d788b1a9fa7e13b7f','SQL image pin')
 catalog=blob(a.repo,a.head,BASE+'database/source_catalog.csv').decode('utf-8-sig');cr=list(csv.DictReader(io.StringIO(catalog)));req(not any(x['source_id']==SOURCE or (x['category'],x['dataset_slug'])==SOURCE_ROW[1:3] for x in cr),'source identity already present; review required')
 name='wds-m2-mileage-'+secrets.token_hex(6);pwd='Wds!'+secrets.token_urlsafe(24)+'9a';env=os.environ.copy();env['MSSQL_SA_PASSWORD']=pwd;conn=None;created=False
 def guard():
  free=min(shutil.disk_usage(p).free for p in paths);req(free>=12*GIB,'host disk guard');req(int(g.docker('exec',name,'df','-Pk','/var/opt/mssql').splitlines()[-1].split()[3])*1024>=12*GIB,'Docker disk guard');return free
 try:
  g.docker('run','-d','--name',name,'--label','wds.m2.mileage=true','--memory','3g','--cpus','2','-e','ACCEPT_EULA=Y','-e','MSSQL_PID=Developer','-e','MSSQL_SA_PASSWORD','-e','MSSQL_MEMORY_LIMIT_MB=2048','-p','127.0.0.1::1433',image,env=env);created=True
  port=g.docker('port',name,'1433/tcp').rsplit(':',1)[1];end=time.monotonic()+240
  while time.monotonic()<end:
   try:conn=pyodbc.connect(f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes;DATABASE=master',timeout=3,autocommit=True);break
   except pyodbc.Error:time.sleep(3)
  req(conn is not None,'SQL startup');cur=conn.cursor();version=cur.execute("SELECT CONVERT(varchar(128),SERVERPROPERTY('ProductVersion'))").fetchone()[0];req(version=='16.0.4325.4','SQL version')
  cur.execute("CREATE DATABASE WDS_m2_mileage ON PRIMARY (NAME=WDS_m2_mileage,FILENAME='/var/opt/mssql/data/WDS_m2_mileage.mdf',SIZE=64MB,FILEGROWTH=64MB,MAXSIZE=1024MB) LOG ON (NAME=WDS_m2_mileage_log,FILENAME='/var/opt/mssql/data/WDS_m2_mileage_log.ldf',SIZE=64MB,FILEGROWTH=64MB,MAXSIZE=512MB)");cur.execute('ALTER DATABASE WDS_m2_mileage SET RECOVERY SIMPLE');cur.execute('USE WDS_m2_mileage');conn.autocommit=False;cur.execute('SET XACT_ABORT ON')
  for file,pin in DDL.items():
   for stmt in re.split(r'^GO\s*$',blob(a.repo,a.head,BASE+'database/schema/'+file,pin).decode('utf-8'),flags=re.M):
    if stmt.strip():cur.execute(stmt)
  conn.commit()
  specs=[('wds.data_sources',[(SOURCE,SOURCE_ROW[1],SOURCE_ROW[2],SOURCE_ROW[5])],'source_id',()),('wds.source_snapshots',ss,'source_id,snapshot_sha256',()),('wds.cat4_document_objects',oo,'object_key',()),('wds.cat4_document_cells',dd,'cell_key',(9,))]
  first={};second={}
  for table,data,key,dec in specs:first[table]=g.put(cur,table,data,key,dec,guard=guard);req(first[table]==len(data),'first insert '+table)
  conn.commit()
  for table,data,key,dec in specs:second[table]=g.put(cur,table,data,key,dec,guard=guard);req(second[table]==0,'repeat insert '+table)
  conn.commit();cur.execute("UPDATE wds.cat4_document_cells SET payload_sha=REPLICATE('0',64) WHERE cell_key=?",dd[0][0])
  try:g.put(cur,'wds.cat4_document_cells',dd,'cell_key',(9,))
  except ValueError:conn.rollback()
  else:raise AssertionError('mutated payload accepted')
  for table,data,key,dec in specs:g.compare_rows(cur,table,data,key,dec)
  actual=cur.execute('SELECT COUNT_BIG(*) FROM wds.v_cat4_document_numeric_candidates').fetchone()[0];req(actual==52,'eligible view count')
  req(cur.execute("SELECT COUNT_BIG(*) FROM wds.cat4_document_cells WHERE state='numeric'").fetchone()[0]==4559,'numeric census')
  for table in ('sys.foreign_keys','sys.check_constraints'):req(cur.execute('SELECT COUNT(*) FROM '+table+' WHERE is_disabled=1 OR is_not_trusted=1').fetchone()[0]==0,'constraint trust')
  qa={'status':'M2_MILEAGE_SCOPED_SQL_PASS','version':version,'image':image,'first':first,'repeat':second,'conflict_rollback':'PASS','view_candidates':actual,'canonical_payload_sha256':fp(dd),'scope':'001/079 scratch only; no physical integrated DB or prior full baseline rerun. Ref_month=0 annual. Publication date stored in payload; no invented timestamp.','final_free_bytes':guard()};write(out/'sql_qa.json',qa);print('M2_MILEAGE_SCOPED_SQL_PASS',len(dd),actual,flush=True)
 finally:
  try:
   if conn is not None:conn.close()
  finally:
   if created:g.docker('rm','-f','-v',name)

def publish(a,work,op,out):
 root=a.bundle;manifest=json.loads((root/'source_manifest.json').read_bytes());req(len(manifest['sources'])==7,'source inventory');raw={}
 for x in manifest['sources']:
  p=root/'raw'/x['filename'];req(digest(p)==x['sha256'] and p.stat().st_size==x['bytes'],'raw source pin');req(not x.get('explicit_restrictive_notice_text_hits'),'restrictive notice');raw['raw/'+p.name]=op.bytes_item(p.read_bytes())
 common={'provenance/source_manifest.json':op.bytes_item((root/'source_manifest.json').read_bytes()),'provenance/probe_receipts.json':op.bytes_item((root/'probe_receipts.json').read_bytes()),'ATTRIBUTION.txt':op.bytes_item(('Source: Istat CC BY 4.0 https://www.istat.it/note-legali/; MIT CC BY 3.0 IT https://www.mit.gov.it/note-legali; Eurostat https://ec.europa.eu/eurostat/help/copyright-notice. Specific rights and third-party exceptions prevail. Project transformations, no provider endorsement. MIT and Eurostat diagnostic originals are context only.\n').encode())}
 raw.update(common);struct=dict(common)
 for p in sorted((root/'structured').glob('*')):struct['selected/'+p.name]=op.bytes_item(p.read_bytes())
 for n in ('prepare_mileage.py','audit_frozen_coverage.py','run_m2_mileage_closure.py'):struct['replay/'+n]=op.bytes_item((root/n).read_bytes())
 struct['qa/sql_qa.json']=op.bytes_item((out/'sql_qa.json').read_bytes())
 assets={}
 for name,items in ((RAW,raw),(STRUCT,struct)):
  p=work/name;m=op.package(p,items);assets[name]={'sha256':digest(p),'bytes':p.stat().st_size,'members':m}
 report={'status':'PARTIAL','assets':assets,'source_originals':manifest['sources'],'canonical_workbooks':3,'context_originals':4,'rows':4753,'sql_source_id':SOURCE}
 op.TAG=TAG;op.TARGET=a.head;op.run=lambda *args:run(*args,timeout=600)
 try:op.publish(a.repo,work,assets,report);report['status']='M2_MILEAGE_PUBLICATION_PASS'
 finally:write(out/'publication_report.json',report)
 print('M2_MILEAGE_PUBLICATION_PASS',flush=True)

def archive(a,out):
 ref='refs/heads/'+BRANCH
 def git(*args,env=None):return run('git','-C',a.repo,*args,env=env).decode('utf-8').strip()
 req(git('ls-remote','origin',ref).split()==[a.head,ref],'remote branch moved')
 catalog=blob(a.repo,a.head,BASE+'database/source_catalog.csv').decode('utf-8-sig');rs=list(csv.DictReader(io.StringIO(catalog)));req(not any(r['source_id']==SOURCE or (r['category'],r['dataset_slug'])==SOURCE_ROW[1:3] for r in rs),'source already catalogued')
 buf=io.StringIO(newline='');csv.writer(buf,lineterminator='\n').writerow(SOURCE_ROW);cat=out/'source_catalog.csv';cat.write_bytes((catalog.rstrip('\r\n')+'\n'+buf.getvalue()).encode('utf-8'))
 entries={BASE+'database/source_catalog.csv':cat,AUDIT+'mileage_source_manifest_20261208.json':a.bundle/'source_manifest.json',AUDIT+'mileage_offline_qa_20261208.json':a.bundle/'structured/mileage_qa.json',AUDIT+'mileage_reconciliation_20261208.json':a.bundle/'structured/mileage_reconciliation.json',AUDIT+'mileage_sql_20261208.json':out/'sql_qa.json',AUDIT+'mileage_publication_20261208.json':out/'publication_report.json',AUDIT+'m2_coverage_20261208.json':out/'coverage_qa.json'}
 for n in ('prepare_mileage.py','audit_frozen_coverage.py','run_m2_mileage_closure.py'):entries[AUDIT+n]=a.bundle/n
 with tempfile.TemporaryDirectory() as t:
  env=os.environ.copy();env['GIT_INDEX_FILE']=str(Path(t)/'index');git('read-tree',a.head,env=env);pins={}
  for path,p in entries.items():
   oid=git('hash-object','--no-filters','-w','--',str(p));pins[path]=oid;git('update-index','--add','--cacheinfo','100644,'+oid+','+path,env=env)
  tree=git('write-tree',env=env);commit=git('commit-tree',tree,'-p',a.head,'-m','M2: archive mileage scoped SQL and private raw/structured publication',env=env);git('push','origin',commit+':'+ref);req(git('ls-remote','origin',ref).split()==[commit,ref],'remote archive verification')
  for path,oid in pins.items():req(git('rev-parse',commit+':'+path)==oid,'archived file pin')
 write(out/'archive_qa.json',{'status':'PASS','commit':commit,'git_blobs':pins});print('ARCHIVE_PASS',commit,flush=True)

def main(a):
 out=a.downloads/('WDS_M2_MILEAGE_CLOSURE_'+dt.datetime.now().strftime('%Y%m%d-%H%M%S-%f'));out.mkdir();gates={};errors={}
 def gate(name,fn):
  try:r=fn();gates[name]='PASS';return r
  except Exception as e:gates[name]='FAIL';errors[name]=str(e);print('GATE_ERROR',name,str(e),flush=True);return None
 try:
  def inputs():
   verify_bundle(a.bundle);data=replay(a.bundle);req(run('git','-C',a.repo,'ls-remote','origin','refs/heads/'+BRANCH).decode().split()==[a.head,'refs/heads/'+BRANCH],'remote branch moved');req(run('git','-C',a.repo,'rev-parse',a.head).decode().strip()==a.head,'commit identity');return data
  data=gate('inputs',inputs)
  if data:
   print('MILEAGE_OFFLINE_REPLAY_PASS',len(data[0]),flush=True)
   with tempfile.TemporaryDirectory(prefix='m2-mileage-',dir=a.downloads) as td:
    work=Path(td)
    q=gate('frozen_coverage',lambda:coverage.run(a.repo,work,out))
    if q is None or q['errors']:gates['frozen_coverage']='FAIL';errors['frozen_coverage']=str(q['errors']) if q else errors.get('frozen_coverage','coverage failed')
    if not (out/'coverage_qa.json').exists():write(out/'coverage_qa.json',{'status':'PARTIAL','errors':errors})
    h=gate('helpers',lambda:helpers(a.repo,a.head,work))
    if h:
     g,op=h;gate('sql',lambda:sql_gate(a,g,*data[:3],out))
     if gates.get('sql')=='PASS':gate('publication',lambda:publish(a,work,op,out))
     if gates.get('publication')=='PASS':gate('archive',lambda:archive(a,out))
 except Exception as e:errors['unexpected']=str(e)
 status='M2_MILEAGE_CLOSURE_OWNER_PASS_REVIEW_PENDING' if len(gates)==6 and set(gates.values())=={'PASS'} and not errors else 'M2_MILEAGE_CLOSURE_PARTIAL'
 write(out/'gate_report.json',{'status':status,'gates':gates,'errors':errors,'input_commit':a.head,'runner_sha256':digest(Path(__file__)),'outputs':[{'path':p.name,'bytes':p.stat().st_size,'sha256':digest(p)} for p in sorted(out.iterdir()) if p.is_file()]})
 zp=out.with_name(out.name+'_EVIDENCE.zip')
 with zipfile.ZipFile(zp,'x',zipfile.ZIP_DEFLATED) as z:
  for p in sorted(out.iterdir()):
   if p.is_file():z.write(p,p.name)
 with zipfile.ZipFile(zp) as z:req(z.testzip() is None,'evidence CRC')
 print(status,'\nEVIDENCE:',zp,'\nSHA256:',digest(zp),flush=True);return 0 if status.endswith('REVIEW_PENDING') else 2
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path);p.add_argument('--downloads',type=Path);p.add_argument('--bundle',type=Path,required=True);p.add_argument('--head');p.add_argument('--preflight-only',action='store_true');a=p.parse_args()
 if a.preflight_only:
  verify_bundle(a.bundle);data=replay(a.bundle);ss,oo,dd=sql_rows(*data[:3]);print('M2_MILEAGE_PREFLIGHT_PASS',len(ss),len(oo),len(dd),fp(dd))
 else:req(a.repo and a.downloads and a.head,'required execution args');raise SystemExit(main(a))
