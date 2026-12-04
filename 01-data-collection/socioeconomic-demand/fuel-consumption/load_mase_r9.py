#!/usr/bin/env python3
"""Sealed MASE+Istat scope loader; typed exact readback and transactional repeat-zero."""
import collections,csv,datetime as dt,hashlib,io,json,re,uuid,zipfile
from decimal import Decimal
from pathlib import Path
SOURCE='SOCIOECONOMIC_DEMAND__FUEL_CONSUMPTION'
SOURCES=(SOURCE,SOURCE+'_ISTAT_ENV',SOURCE+'_ISTAT_HISTORY')
ISTAT_PIN='2f179b82289006848b0c47812dc52b4c8673d6cbad663695e1386f3c5983994a'
R7R8_COUNTS={'snapshots.csv':722,'facts.csv':983850,'evidence.csv':1074073,'decisions.csv':1023,'core_map.csv':1353}
TABLES={
 'sources.csv':('data_sources','source_id category dataset_slug official_url','source_id',3),
 'snapshots.csv':('source_snapshots','source_id snapshot_sha256 raw_file_path retrieved_at published_at','source_id snapshot_sha256',724),
 'facts.csv':('fuel_demand','source_id observation_key fact_value_id family reference_start reference_end grain geo_level geo_code geo_name product_code product_label channel source_unit cell_state value value_scale','source_id fact_value_id',983925),
 'evidence.csv':('fuel_demand_evidence','source_id fact_value_id snapshot_sha256 locator_kind sheet_index sheet_name row_no column_no page bbox revision evidence_role original_token unit_basis quality_flag','',1074148),
 'decisions.csv':('fuel_demand_decisions','source_id observation_key selected_fact_id decision','source_id observation_key',1023),
 'core_map.csv':('fuel_demand_core_map','source_id month product family fact_value_id unit conversion_multiplier series_role','source_id month product family',1353)}
INTS={'sheet_index','row_no','column_no','page','value_scale','conversion_multiplier'}
DATES={'reference_start','reference_end','month'}
DATETIMES={'retrieved_at','published_at'}
NULLABLE=INTS|DATETIMES|{'sheet_name','bbox','selected_fact_id'}

def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def require(ok,message):
 if not ok:raise ValueError(message)
def ident(x):return sha(json.dumps(x,ensure_ascii=False,separators=(',',':')).encode('utf-8'))
def typed(fields,row):
 require(set(row)==set(fields) and all(v is not None for v in row.values()),'CSV row contract')
 out=[]
 for k in fields:
  v=row[k]
  if v=='' and k in NULLABLE:out.append(None)
  elif k in INTS:out.append(int(v))
  elif k in DATES:out.append(dt.date.fromisoformat(v))
  elif k in DATETIMES:out.append(dt.datetime.fromisoformat(v))
  else:out.append(v)
 return tuple(out)
def rowhash(row):
 def norm(v):
  if isinstance(v,dt.datetime):return v.isoformat(timespec='seconds')
  if isinstance(v,dt.date):return v.isoformat()
  return v
 return hashlib.sha256(json.dumps([norm(v) for v in row],ensure_ascii=False,separators=(',',':')).encode('utf-8')).digest()
def fingerprint(hashes):
 h=hashlib.sha256()
 for b in sorted(hashes):h.update(b)
 return {'rows':len(hashes),'sorted_row_sha256':h.hexdigest()}
def read_csv(stream,fields):
 r=csv.DictReader(stream);require(r.fieldnames==fields,'CSV header contract')
 for row in r:yield row

def verify_istat(p):
 require(digest(p)==ISTAT_PIN,'Istat archive hash')
 with zipfile.ZipFile(p) as z:
  require(z.testzip() is None and len(z.namelist())==len(set(z.namelist())),'Istat ZIP integrity')
  m=json.loads(z.read('manifest.json'));require(set(z.namelist())==set(m['member_sha256'])|{'manifest.json'},'Istat member census')
  for n,h in m['member_sha256'].items():require(sha(z.read(n))==h,'Istat member SHA '+n)
  for a in m['attribution']:require(sha(z.read('raw/'+a['sha256']+'.pdf'))==a['sha256'],'Istat original SHA')
  require(m['counts']=={'sources':2,'snapshots':2,'facts':75,'evidence':75},'Istat census')
  return {n:z.read(n) for n in ('sources.csv','snapshots.csv','facts.csv','evidence.csv')}
def input_rows(folder,istat,n):
 _,fieldstr,_,expected=TABLES[n];fields=fieldstr.split();count=0
 if n=='sources.csv':
  count+=1;yield {'source_id':SOURCE,'category':'socioeconomic-demand','dataset_slug':'fuel-consumption','official_url':'https://sisen.mase.gov.it/dgsaie/consumi-petroliferi'}
 else:
  with (folder/n).open(encoding='utf-8',newline='') as f:
   for r in read_csv(f,fields):require(r['source_id']==SOURCE,'SISEN source scope');count+=1;yield r
  require(count==R7R8_COUNTS[n],'SISEN input count '+n)
 if n in istat:
  with io.StringIO(istat[n].decode('utf-8'),newline='') as f:
   for r in read_csv(f,fields):require(r['source_id'] in SOURCES[1:],'Istat source scope');count+=1;yield r
 require(count==expected,'Combined input count '+n)
def verify_row(n,r):
 require(r['source_id'] in SOURCES,'source scope')
 if n=='facts.csv':
  scope='family reference_start reference_end grain geo_level geo_code geo_name product_code product_label channel source_unit'.split()
  require(r['observation_key']==ident([r['source_id'],*[r[k] for k in scope]]) and r['fact_value_id']==ident([r['observation_key'],r['cell_state'],r['value']]),'fact identity')
  if r['cell_state']=='numeric':
   v=r['value'];require(re.fullmatch(r'-?(?:0|[1-9]\d*)(?:\.\d+)?',v) is not None and Decimal(v).is_finite(),'numeric token')
   require(int(r['value_scale'])==max(0,-Decimal(v).as_tuple().exponent),'decimal scale')
  else:require(r['cell_state'] in ('blank','non_numeric') and r['value']==r['value_scale']=='','cell state')
 if n=='evidence.csv':
  require(r['locator_kind'] in ('spreadsheet','html','pdf'),'locator type')
  if r['locator_kind']=='pdf':require(bool(r['page'] and r['bbox']) and not any(r[k] for k in ('sheet_index','sheet_name','row_no','column_no')),'PDF locator')
  else:require(all(r[k] for k in ('sheet_index','sheet_name','row_no','column_no')) and not r['page'] and not r['bbox'],'matrix locator')

def q(fields):return ','.join('['+x+']' for x in fields)
def scalar(cur,sql,*params):return cur.execute(sql,*params).fetchone()[0]
def sql_count(cur,statement):
 cur.execute(statement+'; SELECT CONVERT(bigint,@@ROWCOUNT) AS inserted;')
 while cur.description is None:
  require(cur.nextset(),'missing rowcount')
 n=int(cur.fetchone()[0]);return n

def readback(cur,stage=None,only=None):
 out={}
 for n,(table,fs,_,_) in TABLES.items():
  if only is not None and n not in only:continue
  fields=fs.split();target=stage[n] if stage else 'wds.'+table
  sql='SELECT '+q(fields)+' FROM '+target
  if stage is None:cur.execute(sql+' WHERE source_id IN (?,?,?)',*SOURCES)
  else:cur.execute(sql)
  hashes=[]
  while True:
   rows=cur.fetchmany(4096)
   if not rows:break
   hashes.extend(rowhash(tuple(row)) for row in rows)
   if len(hashes)//100000!=(len(hashes)-len(rows))//100000:print('READBACK_PROGRESS',n,len(hashes),flush=True)
  out[n]=fingerprint(hashes)
  print('READBACK',n,out[n]['rows'],flush=True)
 return out

def stage_inputs(conn,folder,istat,assembly):
 cur=conn.cursor();stages={};expected={};token=uuid.uuid4().hex[:12]
 # Pin the complete assembled outputs to the assembly report generated by the exact replay.
 require(set(assembly['outputs'])==set(R7R8_COUNTS),'assembly report scope')
 for n,count in R7R8_COUNTS.items():
  require(assembly['outputs'][n]['rows']==count and digest(folder/n)==assembly['outputs'][n]['sha256'],'assembly SHA '+n)
 for i,(n,(table,fs,_,count)) in enumerate(TABLES.items()):
  fields=fs.split();stages[n]='dbo.WDS_mase_stage_'+token+'_'+str(i);t=stages[n]
  cur.execute('SELECT TOP (0) '+q(fields)+' INTO '+t+' FROM wds.'+table)
  insert='INSERT INTO '+t+' ('+q(fields)+') VALUES ('+','.join('?' for _ in fields)+')'
  batch=[];hashes=[];cur.fast_executemany=True
  for r in input_rows(folder,istat,n):
   verify_row(n,r);row=typed(fields,r);hashes.append(rowhash(row));batch.append(row)
   if len(batch)>=2000:cur.executemany(insert,batch);batch.clear()
   if len(hashes)%100000==0:print('STAGE_PROGRESS',n,len(hashes),flush=True)
  if batch:cur.executemany(insert,batch)
  cur.fast_executemany=False;expected[n]=fingerprint(hashes);require(expected[n]['rows']==count,'stage count '+n)
  require(scalar(cur,'SELECT COUNT_BIG(*) FROM '+t)==count,'SQL staged count '+n)
  conn.commit();print('STAGED',n,count,flush=True)
 return stages,expected

def insert_missing(cur,stages,n):
 table,fs,ks,_=TABLES[n];fields=fs.split();cols=q(fields);target='wds.'+table;stage=stages[n];select=','.join('s.['+x+']' for x in fields)
 def one(keys,cond):
  join=' AND '.join('t.['+k+']=s.['+k+']' for k in keys)
  return sql_count(cur,'INSERT INTO '+target+' ('+cols+') SELECT '+select+' FROM '+stage+' s WHERE '+cond+' AND NOT EXISTS (SELECT 1 FROM '+target+' t WITH (UPDLOCK,HOLDLOCK) WHERE '+join+')')
 if n=='evidence.csv':
  return one('source_id snapshot_sha256 locator_kind sheet_index row_no column_no'.split(),'s.page IS NULL')+one('source_id snapshot_sha256 page bbox'.split(),'s.page IS NOT NULL')
 return one(ks.split(),'1=1')

def load_once(conn,stages,expected):
 cur=conn.cursor();ins={}
 try:
  for n in TABLES:ins[n]=insert_missing(cur,stages,n);print('INSERTED',n,ins[n],flush=True)
  actual=readback(cur);require(actual==expected,'Exact source-scoped readback mismatch')
  conn.commit();return {'inserted':ins,'readback':actual}
 except BaseException:conn.rollback();raise

def validate_views(conn,stages):
 cur=conn.cursor();out={}
 def check(name,sql,expected):
  actual=int(scalar(cur,sql));require(actual==expected,name+f': {actual} != {expected}');out[name]=actual
 check('native_keys',"SELECT COUNT_BIG(*) FROM (SELECT source_id,observation_key FROM wds.fuel_demand GROUP BY source_id,observation_key) x",982902)
 check('orphan_facts','SELECT COUNT_BIG(*) FROM wds.fuel_demand f WHERE NOT EXISTS (SELECT 1 FROM wds.fuel_demand_evidence e WHERE e.source_id=f.source_id AND e.fact_value_id=f.fact_value_id)',0)
 check('decision_orphans','SELECT COUNT_BIG(*) FROM wds.fuel_demand_decisions d WHERE NOT EXISTS (SELECT 1 FROM wds.fuel_demand f WHERE f.source_id=d.source_id AND f.observation_key=d.observation_key)',0)
 check('resolved_duplicate_keys','SELECT COUNT_BIG(*) FROM (SELECT source_id,observation_key FROM wds.v_fuel_demand_native_resolved GROUP BY source_id,observation_key HAVING COUNT(*)>1) x',0)
 check('resolved_flagged','SELECT COUNT_BIG(*) FROM wds.v_fuel_demand_native_resolved v WHERE EXISTS (SELECT 1 FROM wds.fuel_demand_evidence e WHERE e.source_id=v.source_id AND e.fact_value_id=v.fact_value_id AND e.quality_flag<>\'\')',0)
 check('resolved_unselected','SELECT COUNT_BIG(*) FROM wds.v_fuel_demand_native_resolved v JOIN wds.fuel_demand_decisions d ON d.source_id=v.source_id AND d.observation_key=v.observation_key WHERE d.selected_fact_id IS NULL OR d.selected_fact_id<>v.fact_value_id',0)
 check('explicit_definitive_winners',"SELECT COUNT_BIG(*) FROM wds.v_fuel_demand_native_resolved WHERE selection_basis='prefer_explicit_definitive_within_native_scope'",982)
 check('high_precision_preserved','SELECT COUNT_BIG(*) FROM wds.fuel_demand WHERE value_scale>18',4)
 check('high_precision_false_projection','SELECT COUNT_BIG(*) FROM wds.v_fuel_demand_native_resolved WHERE value_scale>18 AND value_decimal_exact IS NOT NULL',0)
 check('untrusted_fk','SELECT COUNT_BIG(*) FROM sys.foreign_keys WHERE is_disabled=1 OR is_not_trusted=1',0)
 check('untrusted_checks','SELECT COUNT_BIG(*) FROM sys.check_constraints WHERE is_disabled=1 OR is_not_trusted=1',0)
 counts={r[0]:r[1] for r in cur.execute('SELECT family,COUNT_BIG(*) FROM wds.v_fuel_demand_core_monthly GROUP BY family')};require(counts=={'annual_consumption':864,'bulletin_tab9':459,'preliminary_consumption':30},'core view counts');out['core_counts']=counts
 values={r[0]:str(r[1]) for r in cur.execute("SELECT product,value_tonnes FROM wds.v_fuel_demand_core_monthly WHERE family='preliminary_consumption' AND [month]='2026-10-01'")};require({k:Decimal(v) for k,v in values.items()}=={'petrol_auto_total':Decimal(841000),'diesel_motors':Decimal(1892000),'lpg_autotrazione':Decimal(137000)},'October core amounts');out['october_tonnes']=values
 # Verify every mapped row's numeric value from staged exact token, without relying on the resolved view for expected results.
 check('core_amount_mismatch','SELECT COUNT_BIG(*) FROM '+stages['core_map.csv']+' c JOIN '+stages['facts.csv']+' f ON c.source_id=f.source_id AND c.fact_value_id=f.fact_value_id LEFT JOIN wds.v_fuel_demand_core_monthly v ON v.source_id=c.source_id AND v.fact_value_id=c.fact_value_id WHERE v.fact_value_id IS NULL OR v.value_tonnes IS NULL OR v.value_tonnes<>CONVERT(decimal(28,6),f.[value])*c.conversion_multiplier OR v.family<>c.family OR v.product<>c.product OR v.[month]<>c.[month]',0)
 return out

def rollback_probe(conn,stages,expected):
 cur=conn.cursor();t=stages['snapshots.csv'];fake=sha(b'WDS isolated rollback probe');require(not scalar(cur,'SELECT COUNT(*) FROM wds.source_snapshots WHERE snapshot_sha256=?',fake),'probe identity collision')
 # Existing snapshot conflict plus a new valid snapshot in the same transaction. Both must remain unmodified/absent.
 cur.execute('UPDATE TOP (1) '+t+" SET raw_file_path='rollback_conflicting_path' WHERE source_id=?",SOURCE)
 cur.execute('INSERT INTO '+t+' (source_id,snapshot_sha256,raw_file_path,retrieved_at,published_at) VALUES (?,?,?,NULL,NULL)',SOURCE,fake,'rollback_only')
 altered=readback(cur,stages,{'snapshots.csv'})['snapshots.csv']
 require(altered['rows']==expected['snapshots.csv']['rows']+1,'probe stage')
 try:
  require(insert_missing(cur,stages,'snapshots.csv')==1,'rollback probe inserted count')
  actual=readback(cur,only={'snapshots.csv'})['snapshots.csv']
  require(actual!=altered,'same-key conflict not detected')
 finally:conn.rollback()
 require(scalar(cur,'SELECT COUNT(*) FROM wds.source_snapshots WHERE snapshot_sha256=?',fake)==0,'rollback left new snapshot')
 require(readback(cur,only={'snapshots.csv'})['snapshots.csv']==expected['snapshots.csv'],'rollback changed original')
 return {'conflict_detected':True,'new_snapshot_rolled_back':True,'exact_original_readback':True}

def run(conn,folder,istat_path):
 istat=verify_istat(istat_path);assembly=json.loads((folder/'assembly_qa.json').read_text(encoding='utf8'));require(assembly['status']=='PINNED_ASSEMBLY_PASS','assembly status')
 cur=conn.cursor();cur.execute('SET XACT_ABORT ON; SET NOCOUNT ON; SET ANSI_NULLS ON; SET ANSI_PADDING ON; SET ANSI_WARNINGS ON; SET ARITHABORT ON; SET CONCAT_NULL_YIELDS_NULL ON; SET QUOTED_IDENTIFIER ON; SET NUMERIC_ROUNDABORT OFF;')
 stages,expected=stage_inputs(conn,folder,istat,assembly)
 first=load_once(conn,stages,expected)
 for n in TABLES:
  if n!='sources.csv':require(first['inserted'][n]==TABLES[n][3],'fresh load count '+n)
 second=load_once(conn,stages,expected);require(not any(second['inserted'].values()),'second load inserted rows')
 checks=validate_views(conn,stages);rollback=rollback_probe(conn,stages,expected)
 for t in reversed(list(stages.values())):cur.execute('DROP TABLE '+t)
 conn.commit()
 return {'expected':expected,'first':first,'second':second,'checks':checks,'rollback':rollback,'status':'MASE_R9_SQL_PASS'}
