#!/usr/bin/env python3
"""Full bounded readback of both oil vintages through real 017/018 and a separate candidate overlay."""
import argparse, collections, csv, datetime as dt, gzip, hashlib, io, itertools, json, os, re, secrets, shutil, subprocess, time, zipfile
from pathlib import Path
import run_cat4_doc_oil_gate as g
import prepare_cat4_handoff as handoff
import cat4_oil_overlay_core as core

GIB=1024**3
BATCH_SERIES=4096
REPO='StefanoGarzoni/WDS-Fuel-Policy-Analysis'
OPEN_TAG='cat4-open-statistical-inputs-20261207'
OPEN_EVIDENCE=('WDS_CAT4_OPEN_PUBLICATION_20261207-093434-284044_EVIDENCE.zip','f0a34fe2dc576efc9af29c6ecf1021fd993db0c536e5a8571e2c1c4591c0d8dd')
PREVIOUS=('WDS_CAT4_CANONICAL_NATIVE_20261207-110504-994898_EVIDENCE.zip','510007755d734f712c92439b4fd5653af64176d3f1fc6ecae230e3ec575699be')
OLD_DDL=['0b364de24c46b6855ba9682cbaa0f172f7624325','5fd75593be453b12e168fbb59a586507b95cf727']
QUALITY='327741add6e3ac951c4675041c6f931e9932b16a'
PROCESSED={
 'nrg_stk_oilm':('148f856a341a32298b10af522b58506e7eb1188c','c7d60eb088f67e185c5e87a678d86ccbb06a0387'),
 'nrg_ti_oilm':('63bdc4d0b3bceef0d9ba5e6d76e4489c527bfe8a','93ba22d750590cf93ff4ab3bd2b63b41ad59ee0b'),
}
FIELDS={
 'nonzero':('source_id','source_snapshot_sha256','dataset_code','original_series_key','period_start','geo_code','product_code','unit_code','stock_flow_code','partner_code','quantity_thousand_tonnes','original_numeric_text','original_flag','original_tsv_row'),
 'zero_runs':('source_id','source_snapshot_sha256','dataset_code','original_series_key','first_period','last_period','number_of_months','geo_code','product_code','unit_code','stock_flow_code','partner_code','original_numeric_text','original_flag','original_tsv_row'),
}
EXPECTED={
 'nrg_stk_oilm':(65394,166,7934613,7972528,2920791,2882876,37915,450,1892016,127683),
 'nrg_ti_oilm':(207171,226,24385642,24498556,22435004,22322090,112914,243,1046593,704945),
}
req=g.req
write=g.write
digest=g.digest

def evidence(downloads,pin):
 n,h=pin;req(digest(downloads/n)==h,'evidence SHA '+n);z=zipfile.ZipFile(downloads/n)
 req(z.testzip() is None and len(z.namelist())==len(set(z.namelist())),'evidence CRC/inventory '+n);return z

def check_publication(downloads):
 with evidence(downloads,OPEN_EVIDENCE) as z:p=json.loads(z.read('publication_report.json'))
 req(p['status']=='CAT4_OPEN_PUBLICATION_PASS' and p['tag']==OPEN_TAG,'publication status')
 rel=json.loads(subprocess.check_output(['gh','api','repos/'+REPO+'/releases/tags/'+OPEN_TAG]))
 req(rel['id']==p['release_id'] and not rel['draft'] and len(rel['assets'])==2,'release identity')
 assets={a['name']:a for a in rel['assets']}
 for n,r in p['published'].items():
  a=assets[n];req(a['id']==r['id'] and a['state']=='uploaded' and a['size']==r['bytes'] and a['digest']=='sha256:'+r['sha256'],'remote pin '+n)
 ex=p['assets']['WDS_CAT4_OPEN_STRUCTURED.zip']['members'];req(ex['selected/oil_delta.csv.gz']['sha256']==g.EXPORTS['oil'][1],'published delta pin')
 raw=p['assets']['WDS_CAT4_OPEN_RAW.zip']['members']
 binding=p['inventory']['bindings']['selected/oil_delta.csv.gz'];req(binding['provider']=='Eurostat','oil provider')
 for code,(_,old,new,*_) in g.OIL_PINS.items():
  for h in (old,new):req(h in binding['original_sha256'] and raw['raw/'+h]['sha256']==h,'published raw '+code)
 return {'release':OPEN_TAG,'asset_ids':sorted(a['id'] for a in assets.values()),'status':'PASS'}

def records(raw,code,old,kind):
 with gzip.GzipFile(fileobj=io.BytesIO(raw)) as z,io.TextIOWrapper(z,encoding='utf-8',newline='') as f:
  rd=csv.DictReader(f);req(tuple(rd.fieldnames)==FIELDS[kind],'canonical CSV header '+kind)
  prev=1
  for r in rd:
   req(None not in r and all(isinstance(v,str) for v in r.values()) and r['source_id']==g.OIL and r['source_snapshot_sha256']==old and r['dataset_code']==code and r['unit_code']=='THS_T','canonical CSV identity')
   n=int(r['original_tsv_row']);req(n>=2 and n>=prev,'canonical source row order');prev=n
   dims=core.dimensions(code,r['original_series_key'].encode())
   req(tuple(r[k].encode() for k in ('geo_code','product_code','unit_code','stock_flow_code','partner_code'))==dims,'canonical dimensions')
   fields=FIELDS[kind];vals=tuple(int(r[k]) if k in ('original_tsv_row','number_of_months') else r[k] for k in fields)
   yield n,vals

class Window:
 def __init__(self,items):
  self.it=iter(items);self.pending=next(self.it,None)
 def take(self,keys,last):
  out=[]
  while self.pending is not None and self.pending[0]<=last:
   ordinal,r=self.pending;req(keys.get(ordinal)==r[3],'CSV source row/key mismatch')
   out.append(r);self.pending=next(self.it,None)
  return out

def sql_hashes(cur,table,code,old,new,pair=None):
 # All fields are ASCII source fields. STRING_AGG orders by exact calendar date.
 # Hash and per-series counts avoid streaming tens of millions of expanded rows to Python.
 body="""CONVERT(varchar(max),CONCAT(CONVERT(char(10),v.period_start,23),'|',
 v.original_numeric_text,'|',v.original_flag,'|',CONVERT(varchar(40),v.quantity_thousand_tonnes),'|',
 CONVERT(varchar(20),v.original_tsv_row),'|',CASE WHEN v.source_snapshot_sha256=? THEN 'O' WHEN v.source_snapshot_sha256=? THEN 'N' ELSE 'X' END,
 '|',v.geo_code,'|',v.product_code,'|',v.unit_code,'|',v.stock_flow_code,'|',v.partner_code))"""
 sql="""SELECT v.original_series_key COLLATE Latin1_General_BIN2 AS k,COUNT_BIG(*),COUNT(DISTINCT v.period_start),
 SUM(CASE WHEN v.source_id<>'FUEL_MARKET__OIL_IMPORTS_STOCKS' OR v.source_id IS NULL OR v.geo_code IS NULL OR v.product_code IS NULL OR v.unit_code IS NULL OR v.stock_flow_code IS NULL OR v.partner_code IS NULL OR v.original_numeric_text IS NULL OR v.original_flag IS NULL OR v.original_tsv_row IS NULL OR v.quantity_thousand_tonnes IS NULL THEN 1 ELSE 0 END),
 LOWER(CONVERT(varchar(64),HASHBYTES('SHA2_256',STRING_AGG("""+body+""",CHAR(10)) WITHIN GROUP (ORDER BY v.period_start)),2))
 FROM """+table+""" v JOIN wds.cat4_oil_gate_keys k ON k.native_key=v.original_series_key COLLATE Latin1_General_BIN2
 WHERE v.dataset_code=?"""
 args=[old,new,code]
 if pair is not None:sql+=" AND v.pair_key=? AND v.effective_snapshot_sha256=?";args.extend((pair,new))
 sql+=" GROUP BY v.original_series_key COLLATE Latin1_General_BIN2 ORDER BY k"
 result=[]
 for key,n,distinct,invalid,h in cur.execute(sql,args):
  req(n==distinct and invalid==0 and h is not None,'duplicate period or null fingerprint '+key)
  result.append((key,int(n),h))
 return result

def raw_new(raw,code):
 rows={}
 with gzip.GzipFile(fileobj=io.BytesIO(raw)) as f:
  months=core.axis(f,code)
  for key,no,cells in core.native_rows(f,months):
   req(key not in rows,'duplicate refreshed series');rows[key]=(no,cells)
 return months,rows

def compare_batch(cur,code,old,new,pair,base,eff):
 a=sql_hashes(cur,'wds.v_oil_supply_all_observed',code,old,new)
 b=sql_hashes(cur,'wds.v_cat4_oil_supply_candidate',code,old,new,pair)
 req(a==sorted(base) and b==sorted(eff),'full per-series SQL fingerprint mismatch '+code)
 return {'old_numeric':sum(x[1] for x in a),'new_numeric':sum(x[1] for x in b),'old_series_fingerprint':g.fp(a),'effective_series_fingerprint':g.fp(b)}

def check_fixture():
 core.selftest()
 req(sum(x[2] for x in EXPECTED.values())==32320255 and sum(x[3] for x in EXPECTED.values())==32471084 and sum(x[6]+x[7] for x in EXPECTED.values())==151522,'frozen census fixture')
 w=Window(iter([(2,('a','b','c','K')),(4,('a','b','c','L'))]))
 req(len(w.take({2:'K',3:'J'},3))==1 and len(w.take({4:'L'},4))==1 and w.pending is None,'window fixture')
 try:Window(iter([(2,('a','b','c','K'))])).take({2:'L'},2)
 except ValueError:pass
 else:raise AssertionError('window accepted mismatch')
 print('OIL_GATE_FIXTURE_PASS',flush=True)

def flow(conn,repo,orig,export,code,pair,quality,guard,checkpoint):
 cur=conn.cursor();gitpin,old,new,n,added,revised=g.OIL_PINS[code]
 print('OIL_FLOW_START',code,flush=True)
 oldraw=g.blob(repo,gitpin);newraw,_=orig.raw(new,'effective_overlay:'+code)
 req(g.sha(oldraw)==old and g.sha(newraw)==new,'matrix SHA')
 months_new,new_map=raw_new(newraw,code)
 expected=EXPECTED[code];req(len(new_map)==expected[0] and len(months_new)==expected[1],'refreshed matrix census')
 delta={(r['original_series_key'],r['period_start']):r for r in export if r['dataset_code']==code}
 req(len(delta)==n,'unique delta census')
 non,zero=PROCESSED[code];nz=Window(records(g.blob(repo,non),code,old,'nonzero'));zr=Window(records(g.blob(repo,zero),code,old,'zero_runs'))
 totals=collections.Counter();batches=[]
 with gzip.GzipFile(fileobj=io.BytesIO(oldraw)) as f:
  months_old=core.axis(f,code);req(set(months_old)==set(months_new) and len(months_old)==expected[1],'same vintage calendar')
  months=sorted(months_old);oi=[months_old.index(x) for x in months];ni=[months_new.index(x) for x in months]
  req(quality['source_month_columns']==len(months) and quality['original_sha256']==old and quality['original_series']==expected[0] and quality['original_numeric_cells']==expected[2],'frozen QA binding')
  cur.executemany('INSERT INTO wds.oil_supply_month_calendar VALUES (?,CONVERT(date,?,23))',[(code,m.decode()+'-01') for m in months]);conn.commit()
  stream=core.native_rows(f,months_old)
  while True:
   batch=list(itertools.islice(stream,BATCH_SERIES))
   if not batch:break
   guard(True);keys={};base=[];eff=[];counts=collections.Counter()
   print('OIL_BATCH_START',code,len(batches)+1,batch[0][1],batch[-1][1],flush=True)
   for key,no,raw in batch:
    req(key in new_map,'missing or duplicate old series')
    newno,newcells=new_map.pop(key);oc=raw.split(b'\t');nc=newcells.split(b'\t')
    a,b,c=core.fingerprint(code,key,no,newno,[oc[j] for j in oi],[nc[j] for j in ni],months,delta)
    if a is not None:base.append(a)
    if b is not None:eff.append(b)
    keys[no]=key.decode('ascii');counts.update(c)
   req(len(keys)==len(batch),'batch key census')
   nn=nz.take(keys,batch[-1][1]);zz=zr.take(keys,batch[-1][1]);nn.sort(key=lambda r:(r[3],r[4]));zz.sort(key=lambda r:(r[3],r[4]))
   cur.executemany('INSERT INTO wds.cat4_oil_gate_keys VALUES (?)',[(k,) for k in keys.values()])
   a=g.put(cur,'wds.oil_supply_nonzero',nn,'dataset_code,original_series_key COLLATE Latin1_General_BIN2,period_start',(10,),(4,),guard)
   b=g.put(cur,'wds.oil_supply_zero_runs',zz,'dataset_code,original_series_key COLLATE Latin1_General_BIN2,first_period',(),(4,5),guard)
   req(a==len(nn) and b==len(zz),'canonical original batch count')
   conn.commit()
   if not batches:
    # Pair completeness must fail closed even with real base records present.
    cur.execute('DELETE FROM wds.cat4_oil_revisions WHERE revision_key=(SELECT MIN(revision_key) FROM wds.cat4_oil_revisions WHERE pair_key=?)',pair)
    req(cur.execute('SELECT COUNT_BIG(*) FROM wds.v_cat4_oil_supply_candidate WHERE pair_key=?',pair).fetchone()[0]==0,'partial pair visible')
    conn.rollback()
   read=compare_batch(cur,code,old,new,pair,base,eff)
   req(read['old_numeric']==counts['old_numeric'] and read['new_numeric']==counts['new_numeric'],'SQL numeric census')
   req(cur.execute('SELECT COUNT_BIG(*) FROM wds.oil_supply_nonzero').fetchone()[0]==a and cur.execute('SELECT COUNT_BIG(*) FROM wds.oil_supply_zero_runs').fetchone()[0]==b,'base preserved')
   counts.update({'series':len(batch),'nonzero_rows':a,'zero_runs':b});totals.update(counts)
   batches.append({'batch':len(batches)+1,'first_row':batch[0][1],'last_row':batch[-1][1],'counts':dict(counts),**read})
   checkpoint({'code':code,'counts':dict(totals),'batches':batches,'status':'PARTIAL'})
   print('OIL_FULL_BATCH_PASS',code,len(batches),totals['series'],totals['old_numeric'],totals['new_numeric'],flush=True)
   # These are disposable partitions, never the canonical persistent database.
   for table in ('oil_supply_nonzero','oil_supply_zero_runs','cat4_oil_gate_keys'):cur.execute('TRUNCATE TABLE wds.'+table)
   conn.commit();guard(True)
 req(not new_map and not delta and nz.pending is None and zr.pending is None,'trailing matrix, revision or original CSV rows')
 actual=(totals['series'],len(months),totals['old_numeric'],totals['new_numeric'],totals['positions']-totals['old_numeric'],totals['positions']-totals['new_numeric'],totals['missing_to_numeric'],totals['numeric_value_change'],totals['nonzero_rows'],totals['zero_runs'])
 req(actual==expected and totals['identical_raw_cell']+n==totals['positions'],'full oil scope census')
 return {'code':code,'counts':dict(totals),'batches':batches,'status':'FULL_BOUNDED_READBACK_PASS','old_missing':actual[4],'new_missing':actual[5],'partial_pair_hidden':'PASS'}

def sql_gate(repo,downloads,cache,out):
 import pyodbc
 req(g.docker('info','--format','{{.OSType}}')=='linux','Linux Docker required')
 image=g.docker('image','inspect',g.IMAGE,'--format','{{.Id}}');req(re.fullmatch(r'sha256:[0-9a-f]{64}',image),'image pin');req('ODBC Driver 18 for SQL Server' in pyodbc.drivers(),'ODBC 18')
 quality=json.loads(g.blob(repo,QUALITY));export=g.rows_from_cache(cache,'oil')
 orig=g.Originals(downloads);conn=None;created=False;reports=[];current={}
 name='wds-cat4-oil-overlay-'+secrets.token_hex(6);pwd='Wds!'+secrets.token_urlsafe(24)+'9a';env=os.environ.copy();env['MSSQL_SA_PASSWORD']=pwd
 paths=[downloads,cache]
 if os.name=='nt':
  backing=Path(os.environ['LOCALAPPDATA'])/'Docker/wsl/disk/docker_data.vhdx';req(backing.is_file(),'Docker VHDX');paths.append(backing.parent)
 last_guard=0;free=0
 def guard(force=False):
  nonlocal last_guard,free
  if force or time.monotonic()-last_guard>=10:
   free=min(shutil.disk_usage(p).free for p in paths);req(free>=12*GIB,'host disk guard')
   req(int(g.docker('exec',name,'df','-Pk','/var/opt/mssql').splitlines()[-1].split()[3])*1024>=12*GIB,'Docker disk guard');last_guard=time.monotonic()
  return free
 try:
  req(all(shutil.disk_usage(p).free>=16*GIB for p in paths),'16 GiB start guard')
  print('OIL_DELTA_PREPARE_START',flush=True)
  snapshots={};pairs,revisions=g.oil_rows(repo,export,orig,snapshots)
  print('OIL_DELTA_PREPARE_PASS',len(revisions),flush=True)
  for key,r in list(snapshots.items()):
   if r[1] in {v[2] for v in g.OIL_PINS.values()}:
    snapshots[key]=(r[0],r[1],'https://github.com/'+REPO+'/releases/download/'+OPEN_TAG+'/WDS_CAT4_OPEN_RAW.zip!/raw/'+r[1],None,None)
  catalog=subprocess.check_output(['git','-C',str(repo),'cat-file','blob',g.MAIN_PIN+':01-data-collection/database/source_catalog.csv']).decode('utf-8-sig')
  sources=[(r['source_id'],r['category'],r['dataset_slug'],r['official_url']) for r in csv.DictReader(io.StringIO(catalog)) if r['source_id']==g.OIL]
  req(len(sources)==1 and len(snapshots)==4 and len(pairs)==2 and len(revisions)==151522,'registry and delta census')
  g.docker('run','-d','--name',name,'--label','wds.cat4.oil_overlay=true','--memory','3g','--cpus','2','-e','ACCEPT_EULA=Y','-e','MSSQL_PID=Developer','-e','MSSQL_SA_PASSWORD','-e','MSSQL_MEMORY_LIMIT_MB=2048','-p','127.0.0.1::1433',image,env=env);created=True
  port=g.docker('port',name,'1433/tcp').rsplit(':',1)[1];end=time.monotonic()+240
  while time.monotonic()<end:
   try:conn=pyodbc.connect(f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes;DATABASE=master',timeout=3,autocommit=True);break
   except pyodbc.Error:time.sleep(3)
  req(conn is not None,'SQL startup');cur=conn.cursor();version=cur.execute("SELECT CONVERT(varchar(128),SERVERPROPERTY('ProductVersion'))").fetchone()[0];guard(True)
  cur.execute("CREATE DATABASE WDS_cat4_oil ON PRIMARY (NAME=WDS_cat4_oil,FILENAME='/var/opt/mssql/data/WDS_cat4_oil.mdf',SIZE=64MB,FILEGROWTH=64MB,MAXSIZE=2048MB) LOG ON (NAME=WDS_cat4_oil_log,FILENAME='/var/opt/mssql/data/WDS_cat4_oil_log.ldf',SIZE=64MB,FILEGROWTH=64MB,MAXSIZE=1024MB)")
  cur.execute('ALTER DATABASE WDS_cat4_oil SET RECOVERY SIMPLE');cur.execute('USE WDS_cat4_oil');conn.autocommit=False
  cur.execute('SET XACT_ABORT ON')
  for pin in [g.PROVENANCE_BLOB,*OLD_DDL]:cur.execute(g.blob(repo,pin).decode('utf-8'))
  for q in g.DDL[2:]:cur.execute(q)
  cur.execute('CREATE TABLE wds.cat4_oil_gate_keys(native_key VARCHAR(140) COLLATE Latin1_General_BIN2 PRIMARY KEY)')
  cur.execute(Path(__file__).with_name('cat4_oil_candidate_view.sql').read_text(encoding='utf-8'))
  conn.commit()
  specs=[('wds.data_sources',sources,'source_id',(),()),('wds.source_snapshots',sorted(snapshots.values()),'source_id,snapshot_sha256',(),()),('wds.cat4_oil_revision_pairs',pairs,'pair_key',(),()),('wds.cat4_oil_revisions',revisions,'revision_key',(6,),(3,))]
  for table,rows,k,dc,dates in specs:req(g.put(cur,table,rows,k,dc,dates,guard)==len(rows),'first load '+table)
  conn.commit();print('OIL_DELTA_CANONICAL_FIRST_PASS',len(revisions),flush=True)
  for table,rows,k,dc,dates in specs:req(g.put(cur,table,rows,k,dc,dates,guard)==0,'repeat-zero '+table)
  conn.commit();print('OIL_DELTA_CANONICAL_REPEAT_ZERO_PASS',flush=True)
  cur.execute("UPDATE wds.cat4_oil_revisions SET payload_sha=REPLICATE('0',64) WHERE revision_key=?",revisions[0][0])
  try:g.put(cur,'wds.cat4_oil_revisions',revisions,'revision_key',(6,),(3,),guard)
  except ValueError:conn.rollback()
  else:raise AssertionError('conflict accepted')
  g.compare_rows(cur,'wds.cat4_oil_revisions',revisions,'revision_key',(6,),(3,));conn.commit()
  print('OIL_DELTA_CONFLICT_ROLLBACK_PASS',flush=True)
  del specs,rows,revisions
  def save(status='PARTIAL'):
   write(out,{'status':status,'server_version':version,'image_id':image,'batch_series':BATCH_SERIES,'delta_rows':151522,'repeat_zero':'PASS','conflict_rollback':'PASS','flows':reports,'current_flow':current,'activation':'NONE'})
  def checkpoint(q):
   nonlocal current
   current=q;save()
  for pair in sorted(pairs,key=lambda p:p[2]):
   code=pair[2];r=flow(conn,repo,orig,export,code,pair[0],quality[code],guard,checkpoint);reports.append(r);current={};save()
   print('OIL_FULL_FLOW_PASS',code,r['counts'],flush=True)
  req(len(reports)==2 and sum(x['counts']['old_numeric'] for x in reports)==32320255 and sum(x['counts']['new_numeric'] for x in reports)==32471084 and sum(x['counts']['positions'] for x in reports)==57676050,'full two-vintage census')
  req(cur.execute("SELECT COUNT(*) FROM wds.cat4_oil_revisions WHERE period_start<'2026-07-01' OR period_start>'2026-10-01'").fetchone()[0]==0,'study period revision')
  req(cur.execute('SELECT COUNT(*) FROM sys.foreign_keys WHERE is_disabled=1 OR is_not_trusted=1').fetchone()[0]==0,'FK trust')
  req(cur.execute('SELECT COUNT(*) FROM sys.check_constraints WHERE is_disabled=1 OR is_not_trusted=1').fetchone()[0]==0,'CHECK trust')
  req(cur.execute("SELECT COUNT(*) FROM wds.cat4_oil_revision_pairs WHERE status<>'CANDIDATE'").fetchone()[0]==0,'no activation')
  save('CAT4_OIL_EFFECTIVE_FULL_BOUNDED_SQL_PASS_NOT_CUMULATIVE')
 finally:
  try:
   if conn is not None:conn.close()
  finally:
   try:
    if created:g.docker('rm','-f','-v',name)
   finally:orig.close()

def main(repo,downloads,cache,head):
 out=downloads/('WDS_CAT4_OIL_EFFECTIVE_'+dt.datetime.now().strftime('%Y%m%d-%H%M%S-%f'));out.mkdir();gates={};error=None
 try:
  check_fixture();gates['fixture']='PASS'
  write(out/'publication_recheck.json',check_publication(downloads));gates['published_inputs']='PASS'
  print('OIL_PUBLISHED_INPUTS_PASS',flush=True)
  sql_gate(repo,downloads,cache,out/'oil_effective_sql_qa.json');gates['sql']='PASS'
  with evidence(downloads,PREVIOUS):pass
  write(out/'previous_evidence_publication.json',handoff.publish_evidence(repo,downloads,head,files={PREVIOUS[0]:PREVIOUS[1]}));gates['archive_previous']='PASS'
 except Exception as ex:error=str(ex);print('GATE_ERROR',error,flush=True)
 status='CAT4_OIL_EFFECTIVE_OWNER_PASS_REVIEW_PENDING' if error is None and set(gates)=={'fixture','published_inputs','sql','archive_previous'} else 'CAT4_OIL_EFFECTIVE_PARTIAL'
 write(out/'gate_report.json',{'status':status,'error':error,'gates':gates,'runner_sha256':digest(Path(__file__)),'outputs':[{'path':p.name,'bytes':p.stat().st_size,'sha256':digest(p)} for p in sorted(out.iterdir()) if p.is_file()]})
 zp=out.with_name(out.name+'_EVIDENCE.zip')
 with zipfile.ZipFile(zp,'x',zipfile.ZIP_DEFLATED) as z:
  for p in sorted(out.iterdir()):
   if p.is_file():z.write(p,p.name)
 with zipfile.ZipFile(zp) as z:req(z.testzip() is None,'ZIP CRC')
 print(status,'\nEVIDENCE:',zp,'\nSHA256:',digest(zp),flush=True);return 0 if error is None else 2
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--self-test',action='store_true');p.add_argument('--publish-head')
 for k in ('repo','downloads','cache'):p.add_argument('--'+k,type=Path)
 a=p.parse_args()
 if a.self_test:check_fixture()
 else:req(all((a.repo,a.downloads,a.cache,a.publish_head)),'required arguments');raise SystemExit(main(a.repo,a.downloads,a.cache,a.publish_head))
