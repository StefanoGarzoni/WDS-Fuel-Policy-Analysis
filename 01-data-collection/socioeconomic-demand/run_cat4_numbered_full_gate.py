#!/usr/bin/env python3
"""Numbered schema and complete canonical regional/road/tourism scope gate; isolated SQL only."""
import argparse, collections, csv, datetime as dt, hashlib, io, json, os, re, secrets, shutil, tempfile, time, zipfile
from decimal import Decimal
from pathlib import Path
import initialize_schema as schema
import run_cat4_canonical_native_gate as n
import run_cat4_doc_oil_gate as g
import prepare_cat4_handoff as handoff
import compare_tourism_providers as tourism

MAIN='2083a2ab1ef28c2cb18389fa78153bd759888a25'
OIL=('WDS_CAT4_OIL_EFFECTIVE_20261207-112740-251168_EVIDENCE.zip','6379c8ad10c301e041862365013bc15e80a7923f1d220c7f9de9229dce8f8554')
NEW=['2b175b3a12018bf3ed20592a594262e327a6dde7','049cace58e62bd6cb37e20b8184f024788b63c56','fe040f6913d4153bcce92de06b23d09891ba592f','fae7f2c574f89515c47c94d685747b5b055bbe3f']
SCOPES=('nama_10r_2hhinc','road_go_ta_tott','road_go_tq_tott','tour_occ_arm','tour_occ_nim','tour_occ_nin2m','tourism')
PRICE_BLOB='0bba4a43ce576f79089c01663062ef964eb9dd72'
GIB=1024**3
req=g.req
write=g.write

def plan(repo,head):
 old,prior=schema.plan(repo,MAIN)
 commit,entries=schema.plan(repo,head)
 req(old==MAIN and commit==head and len(prior)==77 and len(entries)==81,'numbered migration census')
 req([x[0] for x in entries[:77]]==[x[0] for x in prior],'prior migration changed')
 req([x[0]['blob'] for x in entries[77:]]==NEW,'new migration pins')
 req([len(x[1]) for x in entries[78:]]==[3,14,3],'new batch census')
 req(entries[79][1]==n.DDL,'native migration differs from tested DDL')
 return entries

def scalar(cur,q,*args):
 return cur.execute(q,*args).fetchone()[0]

def view_check(conn,repo,out):
 cur=conn.cursor()
 scopes={r[0]:r[1] for r in cur.execute("SELECT scope_code,scope_id FROM wds.cat4_native_scopes WHERE complete=1 AND mode='FULL'")}
 req(set(scopes)==set(SCOPES),'full scope census')
 selected={}
 for sid,key in cur.execute('SELECT sid,dimension_key FROM wds.cat4_istat_series WHERE scope_id=?',scopes['tourism']):
  d=dict(json.loads(key))
  if not all(d.get(k)==v for k,v in tourism.FIXED.items()) or d.get('DATA_TYPE') not in tourism.MET.values() or d.get('COUNTRY_RES_GUESTS') not in tourism.RES.values() or d.get('ECON_ACTIVITY_NACE_2007') not in tourism.ACT.values():continue
  k=(d['DATA_TYPE'],d['COUNTRY_RES_GUESTS'],d['ECON_ACTIVITY_NACE_2007'])
  req(k not in selected,'duplicate ISTAT semantic selection');selected[k]=sid
 req(len(selected)==12,'mapped national series census')
 cur.execute('CREATE TABLE #cat4_map(metric varchar(2),residence varchar(16),activity varchar(16),sid int NOT NULL,e_scope int NOT NULL,e_key varbinary(512) NOT NULL,PRIMARY KEY(metric,residence,activity))')
 mapped=[]
 for code,metric in tourism.MET.items():
  for res,res_i in tourism.RES.items():
   for act,act_i in tourism.ACT.items():
    mapped.append((metric,res_i,act_i,selected[(metric,res_i,act_i)],scopes[code],('M,'+res+',NR,'+act+',IT').encode()))
 cur.executemany('INSERT INTO #cat4_map VALUES(?,?,?,?,?,?)',mapped)
 q="""SELECT m.metric,m.residence,m.activity,i.period,i.projected,e.projected
 FROM #cat4_map m
 JOIN wds.v_cat4_istat_numeric_native i ON i.scope_id=? AND i.sid=m.sid
 JOIN wds.v_cat4_euro_numeric_native e ON e.scope_id=m.e_scope AND e.native_key=m.e_key
 AND LTRIM(RTRIM(CONVERT(varchar(128),e.raw_period))) COLLATE DATABASE_DEFAULT=i.period COLLATE DATABASE_DEFAULT
 WHERE i.period BETWEEN '2019-01' AND '2025-12'"""
 rows=[tuple(r) for r in cur.execute(q,scopes['tourism'])]
 expected_months={f'{y}-{m:02}' for y in range(2019,2026) for m in range(1,13)}
 keys={(m,r,a,t) for m,r,a,t,*_ in rows}
 req(len(rows)==len(keys)==1008 and keys=={(*k,t) for k in selected for t in expected_months},'study exact join census')
 req(all(a is not None and b is not None and a==b and a>=0 and a==int(a) for *_,a,b in rows),'study provider equality')
 # Context-only real certified price CSV, not a second canonical price load.
 prices=list(csv.DictReader(io.StringIO(g.blob(repo,PRICE_BLOB).decode('utf-8-sig'))))
 req(len(prices)==740 and all(r['source_id']=='MASE_MONTHLY_FUEL_PRICES' and r['country_code']=='IT' and r['frequency']=='month' for r in prices),'price input identity')
 price_rows=[(r['date'],r['fuel_type'],r['retail_price_eur_l']) for r in prices if r['date'][:7] in expected_months and r['fuel_type'] in ('petrol','diesel') and r['service_mode']=='self_service']
 req(len(price_rows)==168 and len({r[:2] for r in price_rows})==168,'price study census')
 cur.execute('CREATE TABLE #cat4_price(period_start date NOT NULL,fuel_type varchar(32) NOT NULL,price decimal(12,5) NOT NULL,PRIMARY KEY(period_start,fuel_type))')
 cur.executemany('INSERT INTO #cat4_price VALUES(CONVERT(date,?,23),?,?)',price_rows)
 sid=selected[('NI','WORLD','551_553')]
 joined=[tuple(r) for r in cur.execute("""SELECT CONVERT(char(10),p.period_start,23),p.fuel_type,p.price,i.projected
 FROM #cat4_price p JOIN wds.v_cat4_istat_numeric_native i ON i.scope_id=? AND i.sid=?
 AND i.period COLLATE DATABASE_DEFAULT=CONVERT(char(7),p.period_start,126) COLLATE DATABASE_DEFAULT""",scopes['tourism'],sid)]
 req(len(joined)==168 and {(r[0],r[1],r[2]) for r in joined}=={(d,f,Decimal(v)) for d,f,v in price_rows},'price tourism join cardinality/value')
 expected_nights={t:a for m,r,k,t,a,b in rows if (m,r,k)==('NI','WORLD','551_553')}
 req(all(v==expected_nights[d[:7]] for d,f,p,v in joined),'price tourism exact count')
 write(out,{'status':'BOUNDED_REAL_S08_TOURISM_PASS','provider_pairs':len(rows),'distinct_native_keys':len(keys),'months':84,'price_pairs':len(joined),'price_blob':PRICE_BLOB,'rule':'retrospective IT national monthly counts; ISTAT primary only for mapped keys, Eurostat corroboration; no sum of providers or release-date inference','provider_row_fingerprint':g.fp(sorted([list(r[:4])+[str(r[4]),str(r[5])] for r in rows])),'price_join_fingerprint':g.fp(sorted([list(r[:2])+[str(r[2]),str(r[3])] for r in joined]))})
 cur.execute('DROP TABLE #cat4_map');cur.execute('DROP TABLE #cat4_price');conn.commit()
 print('REAL_TOURISM_PROVIDER_PRICE_JOIN_PASS 1008 168',flush=True)

def full_scope(conn,inp,source,work,guard):
 req(g.digest(inp['path'])==inp['pin'],'input changed')
 parts=n.plan(inp,work,'FULL');meta=n.scope_meta(inp,parts,'FULL');reports=[]
 for no,part in enumerate(parts,1):
  print('FULL_SCOPE_BATCH_START',inp['code'],no,len(parts),flush=True)
  result=n.load_batch(conn,inp,source,meta,no,part,guard)
  req(result['inserted']>0,'fresh batch inserted zero')
  # A separate committed transaction reuses the already prepared partition.
  again=n.load_batch(conn,inp,source,meta,no,part,guard)
  req(again['inserted']==0 and again['physical_rows']==result['physical_rows'],'committed replay')
  reports.append({'batch':no,'first':part['first'],'last':part['last'],'first_load':result,'replay':again})
  print('FULL_SCOPE_BATCH_PASS',inp['code'],no,len(parts),flush=True)
 n.finish(conn,meta,parts[0]['first'])
 cur=conn.cursor()
 req(scalar(cur,'SELECT COUNT(*) FROM wds.cat4_native_scopes WHERE scope_key=? AND complete=1 AND mode=\'FULL\'',meta[0])==1,'full scope not visible')
 view='wds.v_cat4_euro_numeric_native' if inp['provider']=='Eurostat' else 'wds.v_cat4_istat_numeric_native'
 req(scalar(cur,'SELECT COUNT_BIG(*) FROM '+view+' WHERE scope_key=?',meta[0])==meta[9],'full view census')
 conn.commit()
 return {'scope':inp['code'],'provider':inp['provider'],'scope_key':meta[0],'series':meta[8],'numeric':meta[9],'missing':meta[10],'batches':reports,'repeat_zero':'PASS'}

def sql_gate(repo,entries,inputs,sources,paths,out):
 import pyodbc
 req(g.docker('info','--format','{{.OSType}}')=='linux','Linux Docker required')
 image=g.docker('image','inspect',g.IMAGE,'--format','{{.Id}}');req(re.fullmatch(r'sha256:[0-9a-f]{64}',image),'image pin')
 req('ODBC Driver 18 for SQL Server' in pyodbc.drivers(),'ODBC 18')
 name='wds-cat4-numbered-'+secrets.token_hex(6);pwd='Wds!'+secrets.token_urlsafe(24)+'9a';env=os.environ.copy();env['MSSQL_SA_PASSWORD']=pwd
 conn=None;created=False;reports=[]
 def guard():
  free=min(shutil.disk_usage(p).free for p in paths);req(free>=12*GIB,'host disk guard')
  req(int(g.docker('exec',name,'df','-Pk','/var/opt/mssql').splitlines()[-1].split()[3])*1024>=12*GIB,'Docker disk guard');return free
 try:
  g.docker('run','-d','--name',name,'--label','wds.cat4.numbered=true','--memory','3g','--cpus','2','-e','ACCEPT_EULA=Y','-e','MSSQL_PID=Developer','-e','MSSQL_SA_PASSWORD','-e','MSSQL_MEMORY_LIMIT_MB=2048','-p','127.0.0.1::1433',image,env=env);created=True
  port=g.docker('port',name,'1433/tcp').rsplit(':',1)[1];end=time.monotonic()+240
  while time.monotonic()<end:
   try:conn=pyodbc.connect(f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes;DATABASE=master',timeout=3,autocommit=True);break
   except pyodbc.Error:time.sleep(3)
  req(conn is not None,'SQL startup');cur=conn.cursor();version=scalar(cur,"SELECT CONVERT(varchar(128),SERVERPROPERTY('ProductVersion'))")
  cur.execute("CREATE DATABASE WDS_cat4_numbered ON PRIMARY (NAME=WDS_cat4_numbered,FILENAME='/var/opt/mssql/data/WDS_cat4_numbered.mdf',SIZE=64MB,FILEGROWTH=64MB,MAXSIZE=2048MB) LOG ON (NAME=WDS_cat4_numbered_log,FILENAME='/var/opt/mssql/data/WDS_cat4_numbered_log.ldf',SIZE=64MB,FILEGROWTH=64MB,MAXSIZE=1024MB)")
  cur.execute('ALTER DATABASE WDS_cat4_numbered SET RECOVERY SIMPLE');cur.execute('USE WDS_cat4_numbered');conn.autocommit=False
  cur.execute('SET XACT_ABORT ON')
  for info,batches in entries:
   for batch in batches:
    cur.execute(batch)
    while cur.nextset():pass
   print('NUMBERED_MIGRATION_PASS',Path(info['path']).name,flush=True)
  conn.commit();guard()
  def objects():
   return [tuple(r) for r in conn.cursor().execute("SELECT name,type_desc FROM sys.objects WHERE schema_id=SCHEMA_ID('wds') ORDER BY name,type_desc")]
  before=objects()
  names={r[0] for r in before}
  req({'fuel_demand','fuel_excise_rates','cat4_document_cells','cat4_native_scopes','cat4_oil_revisions','v_cat4_oil_supply_candidate','v_oil_supply_all_observed'}<=names,'required migration objects')
  req(scalar(cur,'SELECT COUNT(*) FROM sys.foreign_keys WHERE is_disabled=1 OR is_not_trusted=1')==0,'FK trust')
  req(scalar(cur,'SELECT COUNT(*) FROM sys.check_constraints WHERE is_disabled=1 OR is_not_trusted=1')==0,'CHECK trust')
  write(out/'numbered_schema_qa.json',{'status':'81_MIGRATIONS_SQL_PASS','version':version,'image':image,'migrations':[x[0] for x in entries],'objects':before})
  for code in SCOPES:
   inp=next(x for x in inputs if x['code']==code)
   with tempfile.TemporaryDirectory(prefix='cat4-full-',dir=out) as tmp:
    result=full_scope(conn,inp,sources[inp['source']],Path(tmp),guard)
   reports.append(result)
   write(out/'full_scope_qa.json',{'status':'PARTIAL','scopes':reports})
   print('FULL_CANONICAL_SCOPE_PASS',code,result['series'],result['numeric'],result['missing'],flush=True)
  view_check(conn,repo,out/'tourism_join_qa.json')
  req(objects()==before,'schema changed by loads')
  req(scalar(cur,"SELECT COUNT(*) FROM sys.objects WHERE schema_id=SCHEMA_ID('cat4_stage')")==0,'staging residue')
  req(scalar(cur,'SELECT COUNT(*) FROM sys.foreign_keys WHERE is_disabled=1 OR is_not_trusted=1')==0,'FK trust')
  req(scalar(cur,'SELECT COUNT(*) FROM sys.check_constraints WHERE is_disabled=1 OR is_not_trusted=1')==0,'CHECK trust')
  write(out/'full_scope_qa.json',{'status':'CAT4_SEVEN_FULL_CANONICAL_SCOPES_PASS','scopes':reports,'schema_unchanged':True,'free_bytes':guard(),'scope':'seven selected native scopes only; no HICP/economic full canonical or whole-phase persistence claim'})
 finally:
  try:
   if conn is not None:conn.close()
  finally:
   if created:g.docker('rm','-f','-v',name)

def main(repo,downloads,euro_cache,istat_cache,head):
 out=downloads/('WDS_CAT4_NUMBERED_FULL_'+dt.datetime.now().strftime('%Y%m%d-%H%M%S-%f'));out.mkdir();gates={};error=None
 try:
  paths=[downloads,euro_cache,istat_cache]
  if os.name=='nt':
   backing=Path(os.environ['LOCALAPPDATA'])/'Docker/wsl/disk/docker_data.vhdx';req(backing.is_file(),'Docker VHDX');paths.append(backing.parent)
  req(all(shutil.disk_usage(p).free>=16*GIB for p in paths),'16 GiB start guard')
  entries=plan(repo,head);gates['migration_pins']='PASS'
  print('NUMBERED_MIGRATION_PLAN_PASS',len(entries),flush=True)
  inputs,sources=n.read_inputs(repo,downloads,euro_cache,istat_cache);gates['input_pins']='PASS'
  print('NATIVE_INPUT_PINS_PASS',len(inputs),flush=True)
  sql_gate(repo,entries,inputs,sources,paths,out);gates['sql']='PASS'
  with n.evidence(downloads,OIL):pass
  write(out/'previous_evidence_publication.json',handoff.publish_evidence(repo,downloads,head,files={OIL[0]:OIL[1]}));gates['archive_previous']='PASS'
 except Exception as ex:
  error=str(ex);print('GATE_ERROR',error,flush=True)
 status='CAT4_NUMBERED_FULL_OWNER_PASS_REVIEW_PENDING' if error is None and len(gates)==4 else 'CAT4_NUMBERED_FULL_PARTIAL'
 write(out/'gate_report.json',{'status':status,'error':error,'gates':gates,'runner_sha256':g.digest(Path(__file__)),'outputs':[{'path':p.name,'bytes':p.stat().st_size,'sha256':g.digest(p)} for p in sorted(out.iterdir()) if p.is_file()]})
 zp=out.with_name(out.name+'_EVIDENCE.zip')
 with zipfile.ZipFile(zp,'x',zipfile.ZIP_DEFLATED) as z:
  for p in sorted(out.iterdir()):
   if p.is_file():z.write(p,p.name)
 with zipfile.ZipFile(zp) as z:req(z.testzip() is None,'ZIP CRC')
 print(status,'\nEVIDENCE:',zp,'\nSHA256:',g.digest(zp),flush=True)
 return 0 if error is None else 2
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--publish-head',required=True)
 for k in ('repo','downloads','euro-cache','istat-cache'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();raise SystemExit(main(a.repo,a.downloads,a.euro_cache,a.istat_cache,a.publish_head))
