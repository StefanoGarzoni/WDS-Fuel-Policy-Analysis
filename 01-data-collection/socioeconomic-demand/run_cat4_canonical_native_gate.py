#!/usr/bin/env python3
"""Cat4 scoped native SQL persistence; owner gate exercises bounded actual inputs, not full DB."""
import argparse, collections, csv, datetime as dt, gzip, hashlib, io, itertools, json, os, re, secrets, shutil, subprocess, tempfile, time, zipfile
from decimal import Decimal
from pathlib import Path
import cat4_split_matrix_gate as e
import cat4_batched_matrix_gate as b
import run_cat4_remaining_gate_r2 as i
import run_cat4_doc_oil_gate as g
import prepare_cat4_handoff as handoff

OPEN=('WDS_CAT4_OPEN_PUBLICATION_20261207-093434-284044_EVIDENCE.zip','f0a34fe2dc576efc9af29c6ecf1021fd993db0c536e5a8571e2c1c4591c0d8dd')
ROAD=('WDS_CAT4_ROAD_CANONICAL_20261207-103316-774243_EVIDENCE.zip','c49fec07bb2093fc14cc242aecbbce8e9cc117879f88505863c9b73556f2b05b')
ISTAT_PROOF=('WDS_CAT4_REMAINING_20261206-184204-115168_EVIDENCE.zip','ab62f1397716f1766fc41e8e89506cdf63224dbd8b21f07bfa12481d09511ddc')
EURO_PROOF=('WDS_CAT4_NATIVE_BATCHED_20261206-152137-684660_EVIDENCE.zip','08792e9aaebbaaf597777f2566f3e44ce69694cfc1ebe55ee8b4b29f5519a41d')
OPEN_TAG='cat4-open-statistical-inputs-20261207'
REPO='StefanoGarzoni/WDS-Fuel-Policy-Analysis'
BRANCH='work/cat4-mase-consumption-20261203'
PREFIX='SOCIOECONOMIC_DEMAND__'
GIB=1024**3
req=g.req
js=g.j
fp=g.fp
sha=g.sha
digest=g.digest
write=g.write

# Native physical representations retain the previously tested columns. The
# additional scope/batch keys prevent collisions across flows and vintages.
BATCH_FK='FOREIGN KEY(scope_id,batch_no) REFERENCES wds.cat4_native_batches(scope_id,batch_no)'
K='scope_id INT NOT NULL,batch_no INT NOT NULL,'
DDL=[
"CREATE SCHEMA cat4_stage",
"""CREATE TABLE wds.cat4_native_scopes(scope_id INT IDENTITY(1,1) PRIMARY KEY, scope_key CHAR(64) NOT NULL UNIQUE, source_id VARCHAR(64) NOT NULL REFERENCES wds.data_sources(source_id), provider VARCHAR(16) NOT NULL CHECK(provider IN ('Eurostat','ISTAT')), scope_code VARCHAR(64) NOT NULL, export_sha CHAR(64) NOT NULL, mode VARCHAR(16) NOT NULL CHECK(mode IN ('FULL','SAMPLE')), header NVARCHAR(MAX) NOT NULL CHECK(ISJSON(header)=1), expected_batches INT NOT NULL CHECK(expected_batches>0), expected_series BIGINT NOT NULL CHECK(expected_series>0), expected_numeric BIGINT NOT NULL CHECK(expected_numeric>=0), expected_missing BIGINT NOT NULL CHECK(expected_missing>=0), complete BIT NOT NULL DEFAULT 0, UNIQUE(scope_id,source_id), UNIQUE(source_id,provider,scope_code,export_sha,mode))""",
"""CREATE TABLE wds.cat4_native_originals(scope_id INT NOT NULL, source_id VARCHAR(64) NOT NULL, original_sha CHAR(64) NOT NULL, role VARCHAR(16) NOT NULL CHECK(role IN ('DATA','METADATA')), PRIMARY KEY(scope_id,original_sha,role), FOREIGN KEY(scope_id,source_id) REFERENCES wds.cat4_native_scopes(scope_id,source_id), FOREIGN KEY(source_id,original_sha) REFERENCES wds.source_snapshots(source_id,snapshot_sha256))""",
"""CREATE TABLE wds.cat4_native_batches(scope_id INT NOT NULL REFERENCES wds.cat4_native_scopes(scope_id), batch_no INT NOT NULL CHECK(batch_no>0), first_series INT NOT NULL, last_series INT NOT NULL, series_count BIGINT NOT NULL, numeric_count BIGINT NOT NULL CHECK(numeric_count>=0), missing_count BIGINT NOT NULL CHECK(missing_count>=0), fingerprint CHAR(64) NOT NULL, PRIMARY KEY(scope_id,batch_no), CHECK(first_series>0 AND last_series>=first_series AND series_count=last_series-first_series+1))""",
f"CREATE TABLE wds.cat4_euro_axis({K}pos INT NOT NULL CHECK(pos>0),raw_period VARBINARY(128) NOT NULL,PRIMARY KEY(scope_id,batch_no,pos),{BATCH_FK})",
f"CREATE TABLE wds.cat4_euro_series({K}row_id INT NOT NULL CHECK(row_id>=2),native_key VARBINARY(512) NOT NULL,geo VARCHAR(32) NOT NULL,PRIMARY KEY(scope_id,batch_no,row_id),UNIQUE(scope_id,row_id),UNIQUE(scope_id,native_key),{BATCH_FK})",
f"CREATE TABLE wds.cat4_euro_numeric({K}row_id INT NOT NULL,pos INT NOT NULL,raw_token VARBINARY(128) NOT NULL,projected DECIMAL(38,12) NULL,PRIMARY KEY(scope_id,batch_no,row_id,pos),FOREIGN KEY(scope_id,batch_no,row_id) REFERENCES wds.cat4_euro_series(scope_id,batch_no,row_id),FOREIGN KEY(scope_id,batch_no,pos) REFERENCES wds.cat4_euro_axis(scope_id,batch_no,pos))",
f"CREATE TABLE wds.cat4_euro_missing({K}row_id INT NOT NULL,first_pos INT NOT NULL,last_pos INT NOT NULL,raw_token VARBINARY(128) NOT NULL,PRIMARY KEY(scope_id,batch_no,row_id,first_pos),FOREIGN KEY(scope_id,batch_no,row_id) REFERENCES wds.cat4_euro_series(scope_id,batch_no,row_id),FOREIGN KEY(scope_id,batch_no,first_pos) REFERENCES wds.cat4_euro_axis(scope_id,batch_no,pos),FOREIGN KEY(scope_id,batch_no,last_pos) REFERENCES wds.cat4_euro_axis(scope_id,batch_no,pos),CHECK(first_pos<=last_pos))",
f"CREATE TABLE wds.cat4_istat_response({K}response_sha CHAR(64) NOT NULL,payload NVARCHAR(2048) NOT NULL,PRIMARY KEY(scope_id,batch_no,response_sha),{BATCH_FK})",
f"CREATE TABLE wds.cat4_istat_series({K}sid INT NOT NULL CHECK(sid>0),dimension_key NVARCHAR(2048) NOT NULL,dimension_sha CHAR(64) NOT NULL,PRIMARY KEY(scope_id,batch_no,sid),UNIQUE(scope_id,sid),UNIQUE(scope_id,dimension_sha),{BATCH_FK})",
f"CREATE TABLE wds.cat4_istat_obs({K}sid INT NOT NULL,period VARCHAR(16) NOT NULL,raw_value NVARCHAR(128) NULL,series_attrs NVARCHAR(2048) NOT NULL,obs_attrs NVARCHAR(2048) NOT NULL,present INT NOT NULL CHECK(present IN (0,1)),projected DECIMAL(38,12) NULL,PRIMARY KEY(scope_id,batch_no,sid,period),FOREIGN KEY(scope_id,batch_no,sid) REFERENCES wds.cat4_istat_series(scope_id,batch_no,sid))",
f"CREATE TABLE wds.cat4_istat_binding({K}response_sha CHAR(64) NOT NULL,ordinal INT NOT NULL,sid INT NOT NULL,periods NVARCHAR(MAX) NOT NULL,PRIMARY KEY(scope_id,batch_no,response_sha,ordinal),FOREIGN KEY(scope_id,batch_no,sid) REFERENCES wds.cat4_istat_series(scope_id,batch_no,sid),FOREIGN KEY(scope_id,batch_no,response_sha) REFERENCES wds.cat4_istat_response(scope_id,batch_no,response_sha))",
"""CREATE VIEW wds.v_cat4_euro_numeric_native AS SELECT f.source_id,f.scope_code,f.export_sha,f.scope_key,n.scope_id,n.batch_no,s.row_id,s.native_key,s.geo,a.raw_period,n.raw_token,n.projected FROM wds.cat4_euro_numeric n JOIN wds.cat4_native_scopes f ON f.scope_id=n.scope_id JOIN wds.cat4_euro_series s ON s.scope_id=n.scope_id AND s.batch_no=n.batch_no AND s.row_id=n.row_id JOIN wds.cat4_euro_axis a ON a.scope_id=n.scope_id AND a.batch_no=n.batch_no AND a.pos=n.pos WHERE f.complete=1 AND f.mode='FULL'""",
"""CREATE VIEW wds.v_cat4_istat_numeric_native AS SELECT f.source_id,f.scope_code,f.export_sha,f.scope_key,o.scope_id,o.batch_no,s.sid,s.dimension_key,o.period,o.raw_value,o.series_attrs,o.obs_attrs,o.present,o.projected FROM wds.cat4_istat_obs o JOIN wds.cat4_native_scopes f ON f.scope_id=o.scope_id JOIN wds.cat4_istat_series s ON s.scope_id=o.scope_id AND s.batch_no=o.batch_no AND s.sid=o.sid WHERE f.complete=1 AND f.mode='FULL' AND o.raw_value IS NOT NULL AND DATALENGTH(o.raw_value)>0""",
]
# Explicit column names and text-to-binary comparison preserve exact tokens,
# case, flags, whitespace, NULL versus empty; never compare via collation.
SPECS={
 'Eurostat':[
  ('axis','cat4_euro_axis','pos,raw_period',''),
  ('series','cat4_euro_series','row_id,native_key,geo','geo'),
  ('numeric_cell','cat4_euro_numeric','row_id,pos,raw_token,projected',''),
  ('missing_run','cat4_euro_missing','row_id,first_pos,last_pos,raw_token','')],
 'ISTAT':[
  ('native_response','cat4_istat_response','response_sha,payload','response_sha,payload'),
  ('native_series','cat4_istat_series','sid,dimension_key,dimension_sha','dimension_key,dimension_sha'),
  ('native_obs','cat4_istat_obs','sid,period,raw_value,series_attrs,obs_attrs,present,projected','period,raw_value,series_attrs,obs_attrs'),
  ('native_binding','cat4_istat_binding','response_sha,ordinal,sid,periods','response_sha,periods')]
}
NAMES={'flow','axis','series','numeric_cell','missing_run','numeric_direct','native_scope_header','native_response','native_series','native_obs','native_binding'}
PATTERN=re.compile(r'\b(TABLE|VIEW|REFERENCES|FROM|JOIN|INTO|UPDATE)\s+('+'|'.join(sorted(NAMES,key=len,reverse=True))+r')\b',re.I)
def stage_sql(q):return PATTERN.sub(lambda m:m[1]+' cat4_stage.'+m[2].lower(),q)
class StageCursor:
 def __init__(self,c):self.c=c
 def execute(self,q,*a):return self.c.execute(stage_sql(q),*a)
 def executemany(self,q,a):return self.c.executemany(stage_sql(q),a)
 @property
 def fast_executemany(self):return self.c.fast_executemany
 @fast_executemany.setter
 def fast_executemany(self,v):self.c.fast_executemany=v
 def __getattr__(self,n):return getattr(self.c,n)
class StageConnection:
 def __init__(self,c):self.c=c
 def cursor(self):return StageCursor(self.c.cursor())
 def commit(self):pass # outer transaction owns persistence and rollback
def scalar(c,q,*args):return c.execute(q,*args).fetchone()[0]
def row(c,q,*args):
 r=c.execute(q,*args).fetchone();return None if r is None else tuple(r)
def evidence(downloads,pin):
 n,h=pin;path=downloads/n;req(digest(path)==h,'evidence pin '+n)
 z=zipfile.ZipFile(path);req(z.testzip() is None and len(z.namelist())==len(set(z.namelist())),'evidence CRC/inventory '+n);return z
def read_inputs(repo,downloads,euro_cache,istat_cache):
 with evidence(downloads,OPEN) as z:pub=json.loads(z.read('publication_report.json'))
 req(pub['status']=='CAT4_OPEN_PUBLICATION_PASS' and pub['tag']==OPEN_TAG,'publication status')
 rel=json.loads(subprocess.check_output(['gh','api','repos/'+REPO+'/releases/tags/'+OPEN_TAG]))
 req(rel['id']==pub['release_id'] and not rel['draft'] and len(rel['assets'])==2,'release identity')
 remote={a['name']:a for a in rel['assets']}
 for n,r in pub['published'].items():
  a=remote[n];req(a['id']==r['id'] and a['size']==r['bytes'] and a['digest']=='sha256:'+r['sha256'] and a['state']=='uploaded','remote pin '+n)
 with evidence(downloads,ISTAT_PROOF) as z:ip=json.loads(z.read('istat_sql_qa.json'))
 req(ip['status']=='ISTAT_SQL_NATIVE_PASS_NOT_CERTIFICATION' and len(ip['scopes'])==19,'prior ISTAT proof')
 with evidence(downloads,EURO_PROOF) as z:
  qnames=[n for n in z.namelist() if n.endswith('sql_qa.json')];req(len(qnames)==1,'prior Eurostat proof member');ep=json.loads(z.read(qnames[0]))
 req(ep['status']=='CAT4_BATCHED_FULL_NATIVE_SQL_PASS_NOT_CERTIFICATION' and len(ep['flows'])==11,'prior Eurostat proof')
 eq=json.loads(g.blob(repo,g.EURO_QA_BLOB));iq=json.loads(g.blob(repo,g.ISTAT_QA_BLOB))
 prior_e={q['code']:q for q in ep['flows']};prior_i={q['scope']:q for q in ip['scopes']}
 inputs=[];raw=pub['inventory']['raw_objects'];bindings=pub['inventory']['bindings'];exports=pub['assets']['WDS_CAT4_OPEN_STRUCTURED.zip']['members'];raw_members=pub['assets']['WDS_CAT4_OPEN_RAW.zip']['members']
 for provider,qs,root in [('Eurostat',eq['flows'],euro_cache/'eurostat-native-3ff2a8e779a3'),('ISTAT',iq['scope_outputs'],istat_cache/'istat-native-90b269b5695e')]:
  for q in qs:
   euro=provider=='Eurostat';code=q['code' if euro else 'scope'];pin=q['output_sha256' if euro else 'sha256'];path=root/(code+'.jsonl.gz')
   member='native/'+provider.lower()+'/'+path.name
   req(digest(path)==pin==exports[member]['sha256'],'native export pin '+code)
   with gzip.open(path,'rt',encoding='utf-8') as f:h=json.loads(f.readline())
   if euro:
    e.check_header(h,q);source=PREFIX+e.SOURCES[code];refs={(h['data_sha256'],'DATA'),(h['metadata_sha256'],'METADATA')}
    pr=prior_e[code];req(pr['matrix_sha256']==pr['second_matrix_sha256']==q['matrix_sha256'] and all(pr['counts'][k]==q['counts'][k] for k in ('numeric','missing')) and pr['counts']['series']==q['series'],'prior Eurostat parity')
   else:
    req(h['scope']==code,'ISTAT header');source=PREFIX+('TOURISM_SEASONALITY' if code=='tourism' else 'ECONOMIC_CONTROLS');req(h['source_id']==source,'ISTAT source')
    refs={(v[k],role) for v in h['responses'] for k,role in [('data_sha256','DATA'),('metadata_sha256','METADATA')]}
    pr=prior_i[code];req(pr['double_readback'] and all(pr[k]==q[k] for k in ('series','unique','physical','semantic_sha256')),'prior ISTAT parity')
    q={**q,'response_fingerprints':pr['response_fingerprints']}
   req(bindings[member]['provider']==provider and set(bindings[member]['original_sha256'])=={x[0] for x in refs},'published bindings '+code)
   for hsh,_ in refs:req(raw[hsh]['provider']==provider and raw_members['raw/'+hsh]['sha256']==hsh,'published original '+hsh)
   inputs.append({'provider':provider,'code':code,'source':source,'pin':pin,'path':path,'header':h,'qa':q,'refs':sorted(refs)})
 req(len(inputs)==30,'scope census')
 catalog=subprocess.check_output(['git','-C',str(repo),'cat-file','blob',g.MAIN_PIN+':01-data-collection/database/source_catalog.csv']).decode('utf-8-sig')
 src={r['source_id']:(r['source_id'],r['category'],r['dataset_slug'],r['official_url']) for r in csv.DictReader(io.StringIO(catalog))}
 req(all(x['source'] in src for x in inputs),'canonical source catalog')
 return inputs,src

def euro_sample(path,q,dest,first,lines,header):
 width=len(header['axis_native']);count=collections.Counter();h=hashlib.sha256(b.header_bytes(header))
 with gzip.open(dest,'wt',encoding='utf-8',newline='\n') as f:
  f.write(js(header)+'\n')
  for j,line in enumerate(lines,first):
   rid,key,runs=json.loads(line);req(rid==j,'sample row order')
   nums,miss=e.pieces(1,rid,runs,width);cells=[token for n,token in runs for _ in range(n)]
   h.update(('\t'.join([key]+cells)+'\n').encode());count['numeric']+=len(nums);count['missing']+=sum(r[3]-r[2]+1 for r in miss);count['missing_runs']+=len(miss);f.write(line)
 return {**q,'series':len(lines),'counts':{k:count[k] for k in ('numeric','missing')},'runs':{'missing':count['missing_runs']},'matrix_sha256':h.hexdigest()}
def plan(inp,work,mode):
 path=inp['path'];q=inp['qa'];h=inp['header'];euro=inp['provider']=='Eurostat'
 if mode=='FULL':
  if euro:
   _,parts=b.partition(path,q,work/'parts')
   return [{'path':p['path'],'qa':p['qa'],'first':p['first_row'],'last':p['last_row']} for p in parts]
  return [{'path':path,'qa':q,'first':1,'last':q['series']}]
 req(mode=='SAMPLE','mode')
 with gzip.open(path,'rt',encoding='utf-8',newline='') as f:
  req(json.loads(f.readline())==h,'sample header');lines=list(itertools.islice(f,16))
 req(len(lines)==min(16,q['series']) and lines,'sample prefix')
 if euro:
  parts=[]
  for start in range(0,len(lines),8):
   subset=lines[start:start+8];p=work/('euro-'+str(start)+'.gz');a=euro_sample(path,q,p,start+2,subset,h)
   parts.append({'path':p,'qa':a,'first':start+2,'last':start+1+len(subset)})
  return parts
 p=work/'istat-prefix.gz';counts=collections.Counter();fpr=hashlib.sha256()
 with gzip.open(p,'wt',encoding='utf-8',newline='\n') as f:
  f.write(js(h)+'\n')
  for line in lines:
   k,obs,bs=json.loads(line);counts.update('missing' if v[0] in (None,'') else 'numeric' for _,v in obs);fpr.update((js([k,obs,bs])+'\n').encode());f.write(line)
 return [{'path':p,'qa':{'series':len(lines),'unique':{k:counts[k] for k in ('numeric','missing')},'semantic_sha256':fpr.hexdigest()},'first':1,'last':len(lines)}]
def verify_istat_sample(c,path,q):
 cur=c.cursor()
 with gzip.open(path,'rt',encoding='utf-8') as f:
  header=json.loads(f.readline());req(row(cur,'SELECT id,payload FROM native_scope_header')==(1,js(header)),'sample header exact')
  req(dict(cur.execute('SELECT response_sha,payload FROM native_response').fetchall())=={r['data_sha256']:js(r) for r in header['responses']},'sample responses exact')
  es=[];eo=[];eb=[];counts=collections.Counter();h=hashlib.sha256()
  for sid,line in enumerate(f,1):
   k,obs,bs=json.loads(line);key=js(k);es.append((sid,key,sha(key.encode())))
   for period,(v,a,oa,present) in obs:
    val=i.projected(v);eo.append((sid,period,v,js(a),js(oa),int(present),None if val is None else Decimal(val)));counts['missing' if v in (None,'') else 'numeric']+=1
   for r,ordinal,periods in bs:eb.append((r,ordinal,sid,js(periods)))
   h.update((js([k,obs,bs])+'\n').encode())
  for query,expected in [('SELECT sid,dimension_key,dimension_sha FROM native_series ORDER BY sid',es),('SELECT sid,period,raw_value,series_attrs,obs_attrs,present,projected FROM native_obs ORDER BY sid,period',sorted(eo)),('SELECT response_sha,ordinal,sid,periods FROM native_binding ORDER BY response_sha,ordinal',sorted(eb))]:
   req([tuple(r) for r in cur.execute(query)]==expected,'ISTAT sample exact rows')
 req(len(es)==q['series'] and h.hexdigest()==q['semantic_sha256'] and all(counts[k]==q['unique'][k] for k in ('numeric','missing')),'ISTAT sample census')
 return {'series':len(es),'counts':dict(counts),'bindings':len(eb)}
def copy_batch(cur,provider,key,no,insert):
 counts={}
 for stage,dest,colstr,textstr in SPECS[provider]:
  cols=colstr.split(',');txt=set(textstr.split(','));binary={'raw_period','native_key','raw_token'}
  cmp=','.join(('CONVERT(varbinary(max),'+v+') AS '+v+',DATALENGTH('+v+') AS len_'+v) if v in txt or v in binary else v for v in cols);target='wds.'+dest;st='cat4_stage.'+stage
  n=scalar(cur,'SELECT COUNT_BIG(*) FROM '+st)
  if insert:cur.execute('INSERT INTO '+target+' (scope_id,batch_no,'+colstr+') SELECT ?,?,'+colstr+' FROM '+st,key,no)
  req(scalar(cur,'SELECT COUNT_BIG(*) FROM '+target+' WHERE scope_id=? AND batch_no=?',key,no)==n,'canonical row count '+dest)
  a='SELECT '+cmp+' FROM '+st
  z='SELECT '+cmp+' FROM '+target+' WHERE scope_id=? AND batch_no=?'
  for left,right in ((a,z),(z,a)):
   req(scalar(cur,'SELECT COUNT_BIG(*) FROM ('+left+' EXCEPT '+right+') AS delta',key,no)==0,'canonical payload conflict '+dest)
  counts[dest]=n
 return counts
def ensure_registry(cur,inp,source):
 sid=inp['source'];got=row(cur,'SELECT source_id,category,dataset_slug,official_url FROM wds.data_sources WHERE source_id=?',sid)
 if got is None:cur.execute('INSERT INTO wds.data_sources VALUES(?,?,?,?)',source)
 else:req(got==source,'source identity conflict')
 for h,_ in inp['refs']:
  got=row(cur,'SELECT source_id,snapshot_sha256,raw_file_path FROM wds.source_snapshots WHERE source_id=? AND snapshot_sha256=?',sid,h)
  path='https://github.com/'+REPO+'/releases/download/'+OPEN_TAG+'/WDS_CAT4_OPEN_RAW.zip!/raw/'+h
  if got is None:cur.execute('INSERT INTO wds.source_snapshots VALUES(?,?,?,?,?)',sid,h,path,None,None)
  else:req(got[:2]==(sid,h) and bool(got[2]),'snapshot identity conflict')
def scope_meta(inp,parts,mode):
 euro=inp['provider']=='Eurostat';key=fp([inp['source'],inp['provider'],inp['code'],inp['pin'],mode])
 def c(p,k):return p['qa']['counts' if euro else 'unique'][k]
 values=(key,inp['source'],inp['provider'],inp['code'],inp['pin'],mode,js(inp['header']),len(parts),sum(p['qa']['series'] for p in parts),sum(c(p,'numeric') for p in parts),sum(c(p,'missing') for p in parts))
 if mode=='FULL':
  q=inp['qa'];req(values[8]==q['series'] and values[9:11]==tuple(q['counts' if euro else 'unique'][k] for k in ('numeric','missing')),'full plan census')
 return values
def ensure_scope(cur,meta,refs):
 key,sid=meta[:2];query='SELECT scope_id,scope_key,source_id,provider,scope_code,export_sha,mode,header,expected_batches,expected_series,expected_numeric,expected_missing,complete FROM wds.cat4_native_scopes WHERE scope_key=?'
 got=row(cur,query,key)
 if got is None:
  cur.execute('INSERT INTO wds.cat4_native_scopes(scope_key,source_id,provider,scope_code,export_sha,mode,header,expected_batches,expected_series,expected_numeric,expected_missing) VALUES(?,?,?,?,?,?,?,?,?,?,?)',meta)
  got=row(cur,query,key);req(got is not None,'inserted scope missing')
  cur.executemany('INSERT INTO wds.cat4_native_originals VALUES(?,?,?,?)',[(got[0],sid,h,role) for h,role in refs])
 req(got[1:-1]==meta,'scope metadata conflict')
 req(sorted(tuple(r) for r in cur.execute('SELECT original_sha,role FROM wds.cat4_native_originals WHERE scope_id=?',got[0]))==refs,'scope original binding conflict')
 return got[0]
def persist_batch(cur,scope_id,no,p,provider):
 key=scope_id;q=p['qa'];euro=provider=='Eurostat';counts=q['counts' if euro else 'unique'];identity=(key,no,p['first'],p['last'],q['series'],counts['numeric'],counts['missing'],q['matrix_sha256' if euro else 'semantic_sha256'])
 got=row(cur,'SELECT scope_id,batch_no,first_series,last_series,series_count,numeric_count,missing_count,fingerprint FROM wds.cat4_native_batches WHERE scope_id=? AND batch_no=?',key,no)
 if got is None:
  req(not scalar(cur,'SELECT complete FROM wds.cat4_native_scopes WHERE scope_id=?',key),'completed scope immutable')
  cur.execute('INSERT INTO wds.cat4_native_batches VALUES(?,?,?,?,?,?,?,?)',identity)
 else:req(got==identity,'batch identity conflict')
 rows=copy_batch(cur,provider,key,no,got is None)
 return {'inserted':sum(rows.values()) if got is None else 0,'physical_rows':rows}
def load_batch(conn,inp,source,meta,no,p,guard,inject=False):
 """Caller owns connection; one atomic batch, no stage commits."""
 cur=conn.cursor();provider=inp['provider'];euro=provider=='Eurostat';stage=StageConnection(conn);s=stage.cursor()
 try:
  cur.execute('SET XACT_ABORT ON');cur.execute('SET TRANSACTION ISOLATION LEVEL SERIALIZABLE')
  req(scalar(cur,"SELECT COUNT(*) FROM sys.objects WHERE schema_id=SCHEMA_ID('cat4_stage')")==0,'staging schema must be empty')
  for q in (e.ddl(True) if euro else i.ddl(True)):s.execute(q)
  if euro:
   loaded=e.load(stage,p['path'],p['qa'],1,True,guard,first_row=p['first']);verified=e.verify(stage,p['path'],p['qa'],1,first_row=p['first'])
   req(all(verified['counts'].get(k,0)==v for k,v in loaded.items()),'staging Eurostat parity')
  else:
   _,n=i.load(stage,p['path'],True,guard)
   verified=i.verify(stage,p['path'],p['qa']) if meta[5]=='FULL' else verify_istat_sample(stage,p['path'],p['qa'])
   req(n==sum(p['qa']['unique'].values()),'staging ISTAT census')
  ensure_registry(cur,inp,source);scope_id=ensure_scope(cur,meta,inp['refs'])
  if inject:
   if euro:cur.execute("UPDATE wds.cat4_euro_series SET geo='__CONFLICT__' WHERE scope_id=? AND batch_no=? AND row_id=?",scope_id,no,p['first'])
   else:cur.execute("UPDATE wds.cat4_istat_series SET dimension_sha=REPLICATE('0',64) WHERE scope_id=? AND batch_no=? AND sid=?",scope_id,no,p['first'])
  result=persist_batch(cur,scope_id,no,p,provider)
  req(not inject,'deliberate conflict unexpectedly accepted')
  req(persist_batch(cur,scope_id,no,p,provider)['inserted']==0,'repeat inside transaction')
  if euro:s.execute('DROP VIEW numeric_direct')
  for t in (('numeric_cell','missing_run','series','axis','flow') if euro else ('native_binding','native_obs','native_series','native_response','native_scope_header')):s.execute('DROP TABLE '+t)
  guard();conn.commit()
  return {**result,'exact_stage_readback':'PASS','canonical_readback_twice':'PASS'}
 except BaseException:
  conn.rollback();raise
def finish(conn,meta,first):
 cur=conn.cursor();key=meta[0]
 try:
  rows=[tuple(r) for r in cur.execute('SELECT batch_no,first_series,last_series,series_count,numeric_count,missing_count FROM wds.cat4_native_batches WHERE scope_id=(SELECT scope_id FROM wds.cat4_native_scopes WHERE scope_key=?) ORDER BY batch_no',key)]
  req(len(rows)==meta[7] and tuple(sum(r[j] for r in rows) for j in (3,4,5))==meta[8:11],'complete scope census')
  for no,r in enumerate(rows,1):req(r[0]==no and r[1]==first,'batch coverage');first=r[2]+1
  cur.execute('UPDATE wds.cat4_native_scopes SET complete=1 WHERE scope_key=? AND complete=0',key);conn.commit()
 except BaseException:conn.rollback();raise
def run_scope(conn,inp,source,work,guard,mode='FULL',conflict=False):
 """Reusable full loader; full mode partitions Eurostat, never exposes partial scopes."""
 req(digest(inp['path'])==inp['pin'],'input changed since preflight')
 parts=plan(inp,work,mode);meta=scope_meta(inp,parts,mode);reports=[]
 for no,p in enumerate(parts,1):
  a=load_batch(conn,inp,source,meta,no,p,guard);reports.append(a)
  if mode=='SAMPLE' and conflict and no==1 and len(parts)>1:
   try:finish(conn,meta,parts[0]['first'])
   except ValueError as ex:req('complete scope census' in str(ex),'unexpected incomplete error')
   else:raise AssertionError('incomplete scope accepted')
 finish(conn,meta,parts[0]['first'])
 # Owner sample gate replays every batch in new transactions. Full mode is
 # callable independently for production; repeated invocation verifies all rows.
 if mode=='SAMPLE':
  for no,p in enumerate(parts,1):req(load_batch(conn,inp,source,meta,no,p,guard)['inserted']==0,'committed replay not zero')
  if conflict:
   try:load_batch(conn,inp,source,meta,1,parts[0],guard,inject=True)
   except ValueError as ex:req('canonical payload conflict' in str(ex),'unexpected conflict failure '+str(ex))
   else:raise AssertionError('missing conflict rejection')
   req(load_batch(conn,inp,source,meta,1,parts[0],guard)['inserted']==0,'rollback verification')
 return {'scope':inp['code'],'provider':inp['provider'],'scope_key':meta[0],'mode':mode,'batches':len(parts),'series':meta[8],'numeric':meta[9],'missing':meta[10],'originals':len(inp['refs']),'first_load':reports,'committed_repeat_zero':mode=='SAMPLE','conflict_rollback':'PASS' if conflict else 'NOT_INJECTED'}

def selftest():
 req(stage_sql('SELECT sid,dimension_key FROM native_series ORDER BY sid')=='SELECT sid,dimension_key FROM cat4_stage.native_series ORDER BY sid','stage rewrite')
 req(stage_sql('CREATE TABLE series (fid INT REFERENCES flow(fid))')=='CREATE TABLE cat4_stage.series (fid INT REFERENCES cat4_stage.flow(fid))','stage DDL rewrite')
 req(len(DDL)==14 and len(SPECS)==2,'schema inventory')
 req(len(set(NAMES))==11,'stage table census')
 e.pieces(1,2,[[1,'0'],[2,': ']],3);i.selftest()
 print('CANONICAL_NATIVE_FIXTURE_PASS',flush=True)

def sql_gate(repo,inputs,sources,paths,out):
 import pyodbc
 req(g.docker('info','--format','{{.OSType}}')=='linux','Linux Docker required')
 image=g.docker('image','inspect',g.IMAGE,'--format','{{.Id}}');req(re.fullmatch(r'sha256:[0-9a-f]{64}',image),'image pin');req('ODBC Driver 18 for SQL Server' in pyodbc.drivers(),'ODBC 18')
 name='wds-cat4-canon-native-'+secrets.token_hex(6);pwd='Wds!'+secrets.token_urlsafe(24)+'9a';env=os.environ.copy();env['MSSQL_SA_PASSWORD']=pwd;conn=None;created=False;reports=[]
 def guard():
  free=min(shutil.disk_usage(p).free for p in paths);req(free>=12*GIB,'host free space guard')
  req(int(g.docker('exec',name,'df','-Pk','/var/opt/mssql').splitlines()[-1].split()[3])*1024>=12*GIB,'Docker free space guard');return free
 try:
  g.docker('run','-d','--name',name,'--label','wds.cat4.canonical_native=true','--memory','3g','--cpus','2','-e','ACCEPT_EULA=Y','-e','MSSQL_PID=Developer','-e','MSSQL_SA_PASSWORD','-e','MSSQL_MEMORY_LIMIT_MB=2048','-p','127.0.0.1::1433',image,env=env);created=True
  port=g.docker('port',name,'1433/tcp').rsplit(':',1)[1];end=time.monotonic()+240
  while time.monotonic()<end:
   try:conn=pyodbc.connect(f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes;DATABASE=master',timeout=3,autocommit=True);break
   except pyodbc.Error:time.sleep(3)
  req(conn is not None,'SQL startup');cur=conn.cursor();version=scalar(cur,"SELECT CONVERT(varchar(128),SERVERPROPERTY('ProductVersion'))");guard()
  cur.execute("CREATE DATABASE WDS_cat4_native ON PRIMARY (NAME=WDS_cat4_native,FILENAME='/var/opt/mssql/data/WDS_cat4_native.mdf',SIZE=64MB,FILEGROWTH=64MB,MAXSIZE=2048MB) LOG ON (NAME=WDS_cat4_native_log,FILENAME='/var/opt/mssql/data/WDS_cat4_native_log.ldf',SIZE=64MB,FILEGROWTH=64MB,MAXSIZE=1024MB)")
  cur.execute('ALTER DATABASE WDS_cat4_native SET RECOVERY SIMPLE');cur.execute('USE WDS_cat4_native');conn.autocommit=False
  cur.execute(g.blob(repo,g.PROVENANCE_BLOB).decode('utf-8'))
  for q in DDL:cur.execute(q)
  cur.execute("INSERT INTO wds.data_sources VALUES('CAT4_FIXTURE_ONLY','fixture','unrelated','https://example.invalid')")
  cur.execute("INSERT INTO wds.source_snapshots VALUES('CAT4_FIXTURE_ONLY',REPLICATE('1',64),'fixture-only',NULL,NULL)");conn.commit()
  seen=set()
  for inp in inputs:
   with tempfile.TemporaryDirectory(prefix='scope-',dir=out.parent) as tmp:
    r=run_scope(conn,inp,sources[inp['source']],Path(tmp),guard,mode='SAMPLE',conflict=inp['provider'] not in seen)
   seen.add(inp['provider']);reports.append(r)
   write(out,{'status':'PARTIAL','server_version':version,'image_id':image,'scopes':reports})
   print('CANONICAL_NATIVE_SCOPE_SAMPLE_PASS',r['provider'],r['scope'],r['series'],r['numeric'],r['missing'],flush=True)
  req(len(reports)==30 and all(x['committed_repeat_zero'] for x in reports) and sum(x['conflict_rollback']=='PASS' for x in reports)==2,'sample proof census')
  req(scalar(cur,"SELECT COUNT(*) FROM wds.cat4_native_scopes WHERE complete=1 AND mode='SAMPLE'")==30,'sample scope count')
  req(scalar(cur,'SELECT COUNT_BIG(*) FROM wds.v_cat4_euro_numeric_native')==scalar(cur,'SELECT COUNT_BIG(*) FROM wds.v_cat4_istat_numeric_native')==0,'sample leakage')
  # Isolated transactional view fixture: demonstrate both visible complete FULL
  # and invisible incomplete FULL without persisting any fabricated FULL scope.
  for provider,view in [('Eurostat','v_cat4_euro_numeric_native'),('ISTAT','v_cat4_istat_numeric_native')]:
   selected=next(r for r in reports if r['provider']==provider and r['numeric']>0);key=selected['scope_key']
   cur.execute("UPDATE wds.cat4_native_scopes SET mode='FULL' WHERE scope_key=?",key)
   req(scalar(cur,'SELECT COUNT_BIG(*) FROM wds.'+view)==selected['numeric'],'complete full view fixture')
   cur.execute('UPDATE wds.cat4_native_scopes SET complete=0 WHERE scope_key=?',key)
   req(scalar(cur,'SELECT COUNT_BIG(*) FROM wds.'+view)==0,'incomplete scope leakage')
   conn.rollback()
  req(scalar(cur,"SELECT COUNT(*) FROM wds.cat4_native_scopes WHERE complete=1 AND mode='SAMPLE'")==30,'view fixture rollback')
  req(scalar(cur,"SELECT COUNT(*) FROM wds.source_snapshots WHERE source_id='CAT4_FIXTURE_ONLY' AND raw_file_path='fixture-only'")==1,'unrelated registry')
  req(scalar(cur,'SELECT COUNT(*) FROM sys.foreign_keys WHERE is_disabled=1 OR is_not_trusted=1')==0,'FK trust')
  req(scalar(cur,'SELECT COUNT(*) FROM sys.check_constraints WHERE is_disabled=1 OR is_not_trusted=1')==0,'CHECK trust')
  write(out,{'status':'CAT4_CANONICAL_NATIVE_SAMPLE_SQL_PASS_NOT_FULL_CERTIFICATION','server_version':version,'image_id':image,'scopes':reports,'sample_leakage':'NONE','complete_full_view_fixture':'PASS','incomplete_full_view_fixture':'PASS','unrelated_registry':'PASS','final_sample_free_bytes':guard()})
 finally:
  try:
   if conn is not None:conn.close()
  finally:
   if created:g.docker('rm','-f','-v',name)

def main(repo,downloads,euro_cache,istat_cache,head):
 out=downloads/('WDS_CAT4_CANONICAL_NATIVE_'+dt.datetime.now().strftime('%Y%m%d-%H%M%S-%f'));out.mkdir();gates={};error=None
 try:
  selftest();gates['fixture']='PASS'
  paths=[downloads,euro_cache,istat_cache]
  if os.name=='nt':
   backing=Path(os.environ['LOCALAPPDATA'])/'Docker/wsl/disk/docker_data.vhdx';req(backing.is_file(),'Docker VHDX');paths.append(backing.parent)
  req(all(shutil.disk_usage(p).free>=16*GIB for p in paths),'16 GiB start guard')
  inputs,sources=read_inputs(repo,downloads,euro_cache,istat_cache);gates['input_pins']='PASS'
  write(out/'native_bindings.json',[{k:v for k,v in x.items() if k not in ('path','header','qa')} for x in inputs]);print('NATIVE_INPUT_PINS_PASS',len(inputs),flush=True)
  sql_gate(repo,inputs,sources,paths,out/'canonical_native_sql_qa.json');gates['sql']='PASS'
  with evidence(downloads,ROAD):pass
  # The exact prior evidence is small and safe to archive; no release re-upload.
  write(out/'previous_evidence_publication.json',handoff.publish_evidence(repo,downloads,head,files={ROAD[0]:ROAD[1]}));gates['archive_previous']='PASS'
 except Exception as ex:error=str(ex);print('GATE_ERROR',error,flush=True)
 status='CAT4_CANONICAL_NATIVE_OWNER_PASS_REVIEW_PENDING' if error is None and set(gates)=={'fixture','input_pins','sql','archive_previous'} else 'CAT4_CANONICAL_NATIVE_PARTIAL'
 write(out/'gate_report.json',{'status':status,'error':error,'gates':gates,'runner_sha256':digest(Path(__file__)),'outputs':[{'path':p.name,'bytes':p.stat().st_size,'sha256':digest(p)} for p in sorted(out.iterdir()) if p.is_file()]})
 zp=out.with_name(out.name+'_EVIDENCE.zip')
 with zipfile.ZipFile(zp,'x',zipfile.ZIP_DEFLATED) as z:
  for p in sorted(out.iterdir()):
   if p.is_file():z.write(p,p.name)
 with zipfile.ZipFile(zp) as z:req(z.testzip() is None,'ZIP CRC')
 print(status,'\nEVIDENCE:',zp,'\nSHA256:',digest(zp),flush=True);return 0 if error is None else 2
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--self-test',action='store_true');p.add_argument('--publish-head')
 for k in ('repo','downloads','euro-cache','istat-cache'):p.add_argument('--'+k,type=Path)
 a=p.parse_args()
 if a.self_test:selftest()
 else:req(all((a.repo,a.downloads,a.euro_cache,a.istat_cache,a.publish_head)),'required arguments');raise SystemExit(main(a.repo,a.downloads,a.euro_cache,a.istat_cache,a.publish_head))
