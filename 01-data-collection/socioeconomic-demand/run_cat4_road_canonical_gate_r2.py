#!/usr/bin/env python3
"""Cat4 selected MIT/CNIT release and canonical document loader owner gate."""
import argparse, collections, csv, datetime as dt, gzip, hashlib, io, json, os, re, secrets, shutil, subprocess, tempfile, time, zipfile
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlparse
import run_cat4_doc_oil_gate as g
import publish_cat4_open_inputs as op
import prepare_cat4_handoff as handoff
import prepare_road_supplement as road

OPEN_EVIDENCE=('WDS_CAT4_OPEN_PUBLICATION_20261207-093434-284044_EVIDENCE.zip','f0a34fe2dc576efc9af29c6ecf1021fd993db0c536e5a8571e2c1c4591c0d8dd')
ROAD_EVIDENCE=('WDS_CAT4_ROAD_REVIEW_20261206-220417-684041_EVIDENCE.zip',road.PIN)
HIST=op.HIST
OPEN_TAG='cat4-open-statistical-inputs-20261207'
TAG='cat4-selected-road-inputs-20261207'
TARGET='f72fcd096227d8c329b699f0ea589f1ec09248b0'
BRANCH='work/cat4-mase-consumption-20261203'
PINS={
 'cnit_2005':'2d325afaef7868af55ba7d3cb51ffa81cfb6f910a4d32cc1b81d18e4860e6c3b',
 'cnit_2008':'1f8ce36baf641a8d6309104d98f1b6bb33b3a08d0ccda520f1fee5363674392c',
 'cnit_2022_23':'3173133f770b8cbf6d995f01d4d3c50830d7d2c9ddd8a031289c64c8ffb2fd3e',
 'cnit_2023_24':'ec4bcc884ef551745e1f1a63f169af71317f8cd6488853c1030d44cc5c61296d',
 'mit_2025q2':'50d91b5ed6b6aae329cfa0393e9bb692ee91989e631cbe0875bbab802c34d95d',
 'mit_2025q3':'d9951ef3e7dd55190a29a88501b5b646e13a6ce1a948aa4013b427ead1e26784',
 'mit_2025q4':'96204f6cff53d61ee1c217d00873688eda4d722d686111b32bdeb1951e9e31d2',
 'mit_2026q1':'260f6a48825c34e6c32cd7d68843b2cf073a3918d0f5f90e81b0d624b4488f30',
 'mit_2026q2':'8a86a38e7b3ecf7f95172740a9f7bf89a6cf07e99f69ad11148cc2d007291f46',
}
LEGAL='https://www.mit.gov.it/note-legali'
HELD_NAMES={'cnit_2005','cnit_2008'}
HELD_PINS={PINS[n] for n in HELD_NAMES}
PUBLISHED_PINS=set(PINS.values())-HELD_PINS
PARTIAL_EVIDENCE=('WDS_CAT4_ROAD_CANONICAL_20261207-102442-276159_EVIDENCE.zip','be5b103ebb76fdbbfeb734569ea0e2bf6006efcfa0ce9dc32887775940db5f82')
NOTICE=re.compile(r'uso\s+(?:esclusivamente\s+)?interno|tutti\s+i\s+diritti\s+riservati|riproduzione\s+(?:\w+\s+){0,4}vietata|vietat[ao]\s+(?:la\s+)?riproduzione|all\s+rights\s+reserved|do\s+not\s+distribute|confidential|copyright|©',re.I)
ROLES=('source_native_not_harmonized','native_candidate','reported_estimate','context_only_no_stock_duplication','unit_conflict_hold')
DDL=[
 g.DDL[0],
 """CREATE TABLE wds.cat4_document_cells(cell_key CHAR(64) PRIMARY KEY, object_key CHAR(64) NOT NULL REFERENCES wds.cat4_document_objects(object_key), scope VARCHAR(64) NOT NULL, ref_year INT NOT NULL CHECK(ref_year BETWEEN 1900 AND 2100), ref_month INT NOT NULL CHECK(ref_month BETWEEN 0 AND 12), measure NVARCHAR(64) NOT NULL, state VARCHAR(32) NOT NULL CHECK(state IN ('numeric','missing','outside_published_scope','published_nonnumeric')), raw_value NVARCHAR(128) NOT NULL, unit NVARCHAR(128) NOT NULL, projected DECIMAL(38,12) NULL, locator NVARCHAR(512) NOT NULL, payload NVARCHAR(4000) NOT NULL CHECK(ISJSON(payload)=1), payload_sha CHAR(64) NOT NULL, analytical_role VARCHAR(64) NOT NULL CHECK(analytical_role IN ('source_native_not_harmonized','native_candidate','reported_estimate','context_only_no_stock_duplication','unit_conflict_hold')), CHECK(state='numeric' OR projected IS NULL))""",
 """CREATE VIEW wds.v_cat4_document_numeric_candidates AS SELECT c.*,o.source_id,o.parent_sha,o.object_sha,o.member FROM wds.cat4_document_cells c JOIN wds.cat4_document_objects o ON c.object_key=o.object_key WHERE c.state='numeric' AND c.projected IS NOT NULL AND c.analytical_role NOT IN ('unit_conflict_hold','context_only_no_stock_duplication')""",
]
def req(ok,msg):g.req(ok,msg)
def sha(b):return g.sha(b)
def write(p,x):g.write(p,x)
def json_rows(path):
 with gzip.open(path,'rt',encoding='utf-8',newline='') as f:
  r=csv.DictReader(f);req(r.fieldnames and len(set(r.fieldnames))==len(r.fieldnames),'CSV header');return list(r)
def official(url):
 u=urlparse(url);return u.scheme in ('http','https') and u.hostname in ('www.mit.gov.it','mit.gov.it') and not u.username and not u.password
def live_run(*args):
 transfer=args[:2] in [('gh','release')] and len(args)>2 and args[2] in ('upload','download')
 if transfer:
  print('TRANSFER_START',args[2],args[3],flush=True)
  subprocess.run([str(x) for x in args],check=True,timeout=1800)
  print('TRANSFER_DONE',args[2],args[3],flush=True)
  return b''
 return op_run(*args)
op_run=op.run

def check_open_remote(repo,downloads):
 n,h=OPEN_EVIDENCE;req(g.digest(downloads/n)==h,'open evidence pin')
 origin=op.run('git','-C',repo,'remote','get-url','origin').decode().strip()
 req(origin in ('https://github.com/'+op.REPO,'https://github.com/'+op.REPO+'.git','git@github.com:'+op.REPO+'.git','ssh://git@github.com:'+op.REPO+'.git'),'unexpected origin')
 meta=json.loads(op.run('gh','api','repos/'+op.REPO));req(meta['private'] and meta.get('permissions',{}).get('push'),'private writable repository required')
 with zipfile.ZipFile(downloads/n) as z:
  req(z.testzip() is None and z.namelist()==['publication_report.json'],'open evidence inventory')
  r=json.loads(z.read('publication_report.json'))
 req(r['status']=='CAT4_OPEN_PUBLICATION_PASS' and r['tag']==OPEN_TAG and len(r['published'])==2,'open publication status')
 rel=json.loads(op.run('gh','api','repos/'+op.REPO+'/releases/tags/'+OPEN_TAG))
 req(rel['id']==r['release_id'] and not rel['draft'],'open release identity')
 assets={a['name']:a for a in rel['assets']}
 for name,p in r['published'].items():
  a=assets.get(name)
  req(a and a['state']=='uploaded' and a['id']==p['id'] and a['size']==p['bytes'] and a.get('digest')=='sha256:'+p['sha256'],'open remote asset '+name)
 return {'release':OPEN_TAG,'assets':2,'status':'PASS'}

def archive_open(repo,downloads,expected):
 n,h=OPEN_EVIDENCE;req(g.digest(downloads/n)==h,'open evidence pin')
 ref='refs/heads/'+BRANCH
 remote=op.run('git','-C',repo,'ls-remote','origin',ref).decode().split()
 req(len(remote)==2 and remote[1]==ref,'remote ref')
 head=remote[0];op.run('git','-C',repo,'fetch','origin',BRANCH)
 path='01-data-collection/socioeconomic-demand/evidence/'+n
 existing=op.run('git','-C',repo,'ls-tree',head,'--',path).decode().strip()
 if existing:
  oid=existing.split()[2];req(sha(g.blob(repo,oid))==h,'existing evidence conflict')
  return {'status':'PASS','commit':head,'existing':True,'git_blob':oid,'path':path}
 req(head==expected,'unexpected remote branch head')
 return handoff.publish_evidence(repo,downloads,expected,files={n:h})

def review_originals(orig,pins):
 import fitz
 records={};raws={}
 for name,h in sorted(pins.items()):
  valid=[(label,rid,r) for label,rid,r in orig.by_sha.get(h,[]) if r.get('kind')=='pdf' and official(r.get('url','')) and official(r.get('final_url',r.get('url',''))) and 'anas' not in str(r.get('family','')).lower()]
  req(valid,'selected official PDF receipt '+name)
  label,rid,r=valid[0];b=orig.z[label].read(r['path']);req(len(b)==r['size_bytes'] and sha(b)==h and b.startswith(b'%PDF'),'PDF original pin '+name)
  hits=[];textless=[]
  with fitz.open(stream=b,filetype='pdf') as pdf:
   req(not pdf.needs_pass,'encrypted PDF')
   for page_no,page in enumerate(pdf,1):
    t=' '.join(page.get_text().split())
    if not t:textless.append(page_no)
    for m in NOTICE.finditer(t):hits.append({'page':page_no,'notice':t[max(0,m.start()-80):m.end()+100]})
   records[name]={'sha256':h,'bytes':len(b),'pages':len(pdf),'textless_pages':textless,'notice_candidates':hits,'receipts':[{'archive':a,'receipt_id':i,'receipt':v} for a,i,v in valid],'basis':LEGAL,'status':'HOLD_NOTICE_REVIEW' if hits else 'DEFAULT_MIT_LICENSE_NO_TEXT_NOTICE_FOUND'}
  raws[h]=b
 return records,raws

def partition_road(rows):
 held=[r for r in rows if r['source_sha256'] in HELD_PINS]
 keep=[r for r in rows if r['source_sha256'] in PUBLISHED_PINS]
 req(len(held)==326 and len(keep)==1131 and len(rows)==len(held)+len(keep),'road rights partition census')
 req(collections.Counter(r['report'] for r in held)=={'cnit_2005':157,'cnit_2008':169} and all(1990<=int(r['year'])<=2008 for r in held),'held historical scope')
 req({r['source_sha256'] for r in held}==HELD_PINS,'held identity')
 return keep,held

def csv_gzip(rows):
 req(bool(rows),'empty CSV')
 f=io.StringIO(newline='');w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 return gzip.compress(f.getvalue().encode('utf-8'),compresslevel=9,mtime=0)

def save_immutable(path,data):
 if path.exists():req(path.read_bytes()==data,'existing local file differs '+str(path))
 else:
  with path.open('xb') as f:f.write(data)
 req(g.digest(path)==sha(data),'local readback')

def build_road(repo,downloads,cache,work,orig,out,report):
 n,h=ROAD_EVIDENCE;req(g.digest(downloads/n)==h,'road evidence pin')
 road.run(downloads/n,work)
 qa=json.loads((work/'road_supplement_qa.json').read_text(encoding='utf-8'))
 rp=work/'road_supplement.csv.gz';req(qa['rows']==1457 and qa['csv_content_sha256']=='ce9140b1dc5f139d81589847593d1a946244cf99ecc223d47f150138c2c35872' and sha(gzip.decompress(rp.read_bytes()))==qa['csv_content_sha256'],'road content pin')
 mit=g.rows_from_cache(cache,'mit');rr=json_rows(rp)
 refs={r['snapshot_sha256'] for r in mit}|{r['source_sha256'] for r in rr}
 req(refs==set(PINS.values()) and len(mit)==260 and len(rr)==1457,'road original/export census')
 pn,ph=PARTIAL_EVIDENCE;req(g.digest(downloads/pn)==ph,'prior rights evidence pin')
 with zipfile.ZipFile(downloads/pn) as z:
  req(z.testzip() is None,'prior rights evidence CRC');previous=json.loads(z.read('road_rights_review.json'))
 records,raws=review_originals(orig,PINS)
 write(out/'road_rights_review.json',records)
 req(set(records)==set(previous) and all(records[n]['sha256']==previous[n]['sha256'] and records[n]['notice_candidates']==previous[n]['notice_candidates'] for n in records),'rights review changed')
 req({n for n,r in records.items() if r['notice_candidates']}==HELD_NAMES and all(len(records[n]['notice_candidates'])==3 and all(x['page']==2 for x in records[n]['notice_candidates']) for n in HELD_NAMES),'unexpected notice scope')
 rr,held=partition_road(rr)
 req(not ({r['snapshot_sha256'] for r in mit}&HELD_PINS),'MIT baseline contains held original')
 local=cache/'road-rights-hold-20261207.csv.gz';held_bytes=csv_gzip(held);save_immutable(local,held_bytes)
 filtered=csv_gzip(rr)
 q={'status':'ROAD_SELECTED_RIGHTS_FILTERED_LOCAL_PASS','full_normalizer_csv_sha256':qa['csv_sha256'],'full_normalizer_csv_content_sha256':qa['csv_content_sha256'],'rows':len(rr),'held_rows':len(held),'held_sources':sorted(HELD_PINS),'held_year_min':min(int(r['year']) for r in held),'held_year_max':max(int(r['year']) for r in held),'csv_sha256':sha(filtered),'csv_content_sha256':sha(gzip.decompress(filtered)),'roles':dict(collections.Counter(r['analytical_role'] for r in rr)),'sql_server':'NOT_RUN','note':'Full original extraction retained locally; no held raw PDF or held structured rows in release.'}
 report['rights_disposition']=q;write(out/'road_filtered_qa.json',q)
 report['held_local_csv']={'name':local.name,'bytes':len(held_bytes),'sha256':sha(held_bytes)}
 print('ROAD_RIGHTS_PARTITION_PASS',len(rr),len(held),flush=True)
 receipt=op.js({'source':'MIT, original CNIT and quarterly reports','license_default':'CC BY 3.0 Italy, unless otherwise stated','legal_terms':LEGAL,'limitations':'General license applied to official MIT publications; source-specific exceptions and third-party rights prevail. Text scan is not a legal guarantee or visual review of textless pages. No separately acquired ANAS PDF.','documents':{n:r for n,r in records.items() if n not in HELD_NAMES},'excluded_documents':{n:{'sha256':records[n]['sha256'],'decision':'HOLD_ORIGINAL_AND_DERIVED_ROWS_OUTSIDE_CERTIFIED_SCOPE','source_url':records[n]['receipts'][0]['receipt']['url']} for n in sorted(HELD_NAMES)},'bindings':{'selected/mit_road_summary.csv':sorted({r['snapshot_sha256'] for r in mit}),'selected/road_supplement.csv.gz':sorted({r['source_sha256'] for r in rr})}})
 attribution=op.js({'source':'Ministero delle infrastrutture e dei trasporti (MIT), CNIT / STM reports, source URLs and SHA-256 in provenance/receipts.json','license':'CC BY 3.0 IT unless otherwise specified','license_url':'https://creativecommons.org/licenses/by/3.0/it/','legal_terms':LEGAL,'transformations':'Project extraction of published values; original units, sources and conflicts retained; no additional rights asserted.'})
 raw={'raw/'+h:op.bytes_item(b) for h,b in raws.items() if h in PUBLISHED_PINS}
 req(len(raw)==7,'publishable original census')
 selected={'selected/road_supplement.csv.gz':op.bytes_item(filtered),'qa/road_filtered_qa.json':op.bytes_item(op.js(q))}
 for f in sorted(cache.glob('mit-*/mit_road_summary.csv')):
  if f.is_file() and g.digest(f)==g.EXPORTS['mit'][1]:selected['selected/mit_road_summary.csv']=op.bytes_item(f.read_bytes());break
 req('selected/mit_road_summary.csv' in selected,'MIT cached pin')
 for x in (raw,selected):x['provenance/receipts.json']=op.bytes_item(receipt);x['ATTRIBUTION.json']=op.bytes_item(attribution)
 assets={}
 for name,items in [('WDS_CAT4_ROAD_RAW.zip',raw),('WDS_CAT4_ROAD_STRUCTURED.zip',selected)]:
  m=op.package(work/name,items);assets[name]={'sha256':g.digest(work/name),'bytes':(work/name).stat().st_size,'members':m}
 report['assets']=assets;op.TAG=TAG;op.TARGET=TARGET;op.run=live_run
 op.publish(repo,work,assets,report)
 return rr

def data_rows(downloads,cache,road_rows,orig):
 n,h=HIST;req(g.digest(downloads/n)==h,'historical addendum pin')
 with zipfile.ZipFile(downloads/n) as z:
  m=op.verify(z);name='historical_supplement.csv.gz'
  req(sha(gzip.decompress(z.read(name)))==op.HIST_CONTENT,'historical CSV content')
  hist=list(op.rows(z,name))
 req(len(hist)==42510,'historical census')
 snapshots={};objects,base,counts=g.document_rows({k:g.rows_from_cache(cache,k) for k in ('historical_macro','historical_tourism','mit')},orig,snapshots)
 docs=[(*r,'source_native_not_harmonized') for r in base];base_keys={r[0] for r in docs};objects={r[0]:r for r in objects};seen=set(base_keys);roots={}
 def obj(s,root,child,member):
  k=g.fp([s,root,child,member])
  if k not in objects:
   if root not in roots:roots[root]=orig.raw(root,'canonical_document')
   raw,path=roots[root];snapshots[s,root]=(s,root,path,None,None)
   if child!=root:
    with zipfile.ZipFile(io.BytesIO(raw)) as z:req(sha(z.read(member))==child,'nested workbook pin')
   objects[k]=(k,s,root,child,g.width(member,500))
  return k
 def add(r,kind,object_key,loc,year,month,measure,state,raw,unit,analytic,role):
  k=g.fp([object_key,loc]);req(k not in seen,'duplicate physical document coordinate');seen.add(k)
  req(role in ROLES and 1900<=year<=2100 and 0<=month<=12,'document role/period')
  val=g.decimal_text(analytic) if analytic is not None else None
  payload=g.width(g.j(r),4000)
  docs.append((k,object_key,kind,year,month,g.width(measure,64),state,g.width(raw,128),g.width(unit,128),val,g.width(g.j(loc),512),payload,sha(payload.encode()),role))
 for r in hist:
  s=r['source_id'];req(s in (g.PREFIX+'ECONOMIC_CONTROLS',g.PREFIX+'TOURISM_SEASONALITY'),'historical source')
  k=obj(s,r['parent_sha256'],r['workbook_sha256'],r['member']);state=r['state'];req(state in ('numeric','published_nonnumeric'),'historical state')
  add(r,'historical_supplement',k,[r['sheet'],int(r['row']),int(r['column'])],int(r['year']),int(r['month']),r['measure'],state,r['original_value'],r['unit'],r['original_value'] if state=='numeric' else None,'source_native_not_harmonized')
 for r in road_rows:
  s=r['source_id'];req(s==g.PREFIX+'TRAFFIC_ACTIVITY' and r['source_sha256'] in PUBLISHED_PINS,'road source')
  k=obj(s,r['source_sha256'],r['source_sha256'],r['report'])
  add(r,'road_supplement',k,[int(r['page']),r['table'],r['locator']],int(r['year']),0,r['measure'],'numeric',r['raw_token'],r['unit_printed'],r['value_decimal'],r['analytical_role'])
 req(len(docs)==81149 and len(base_keys)==37508,'canonical document census')
 # Immutable snapshot keys resolve to the actual published source asset members.
 with zipfile.ZipFile(downloads/OPEN_EVIDENCE[0]) as z:open_pins=set(json.loads(z.read('publication_report.json'))['inventory']['raw_objects'])
 for key,row in list(snapshots.items()):
  s,h,*_=row;req(h in open_pins or h in PUBLISHED_PINS,'snapshot not published')
  tag,asset=(TAG,'WDS_CAT4_ROAD_RAW.zip') if h in PUBLISHED_PINS else (OPEN_TAG,'WDS_CAT4_OPEN_RAW.zip')
  path='https://github.com/'+op.REPO+'/releases/download/'+tag+'/'+asset+'!/raw/'+h
  snapshots[key]=(s,h,g.width(path,500),None,None)
 return sorted(snapshots.values()),sorted(objects.values()),sorted(docs),base_keys

def scoped_put(cur,table,rows,keycols,dec_cols=(),guard=lambda:None):
 """Transactional additive loader: no internal commits, preserves unrelated rows."""
 if not rows:return 0
 cols=keycols.split(',');indexes={'wds.data_sources':(0,),'wds.source_snapshots':(0,1),'wds.cat4_document_objects':(0,),'wds.cat4_document_cells':(0,)}[table]
 def key(row):return tuple(row[i] for i in indexes)
 want={key(r):tuple(Decimal(v) if i in dec_cols and v is not None else v for i,v in enumerate(r)) for r in rows}
 req(len(want)==len(rows),'duplicate expected key')
 stage='wds.cat4_stage_'+secrets.token_hex(8)
 cur.execute('SELECT TOP (0) * INTO '+stage+' FROM '+table)
 g.put(cur,stage,rows,keycols,dec_cols,guard=guard)
 join=' AND '.join('a.'+c+'=s.'+c for c in cols)
 query='SELECT a.* FROM '+table+' a JOIN '+stage+' s ON '+join
 before={}
 for got in cur.execute(query):
  row=tuple(got);k=key(row);req(k in want and k not in before,'unexpected joined key')
  if table=='wds.source_snapshots':
   req(row[0:2]==want[k][0:2] and bool(row[2]),'snapshot identity conflict')
  else:req(row==want[k],'existing payload conflict '+table+' '+str(k))
  before[k]=row
 cur.execute('INSERT INTO '+table+' SELECT s.* FROM '+stage+' s WHERE NOT EXISTS (SELECT 1 FROM '+table+' a WHERE '+join+')')
 after={}
 for got in cur.execute(query):
  row=tuple(got);k=key(row);req(k in want and k not in after,'joined readback key')
  req(row==before.get(k,want[k]),'joined readback payload '+table+' '+str(k));after[k]=row
 req(len(after)==len(want),'joined readback census')
 cur.execute('DROP TABLE '+stage);guard()
 return len(want)-len(before)

def sql_gate(repo,paths,out,snapshots,objects,docs,base_keys):
 import pyodbc
 req(g.docker('info','--format','{{.OSType}}')=='linux','Linux Docker required')
 image=g.docker('image','inspect',g.IMAGE,'--format','{{.Id}}');req(re.fullmatch(r'sha256:[0-9a-f]{64}',image),'image pin')
 req('ODBC Driver 18 for SQL Server' in pyodbc.drivers(),'ODBC 18')
 source_ids={r[0] for r in snapshots}
 catalog=subprocess.check_output(['git','-C',str(repo),'cat-file','blob',g.MAIN_PIN+':01-data-collection/database/source_catalog.csv']).decode('utf-8-sig')
 sources=sorted((r['source_id'],r['category'],r['dataset_slug'],r['official_url']) for r in csv.DictReader(io.StringIO(catalog)) if r['source_id'] in source_ids)
 req(len(sources)==len(source_ids),'canonical source catalog')
 base_docs=[r for r in docs if r[0] in base_keys];base_obj_keys={v[1] for v in base_docs};base_objects=[r for r in objects if r[0] in base_obj_keys];base_snap_keys={(o[1],o[2]) for o in base_objects};base_snap=[r for r in snapshots if r[:2] in base_snap_keys]
 name='wds-cat4-canonical-doc-'+secrets.token_hex(6);pwd='Wds!'+secrets.token_urlsafe(24)+'9a';env=os.environ.copy();env['MSSQL_SA_PASSWORD']=pwd;conn=None;created=False
 def guard():
  free=min(shutil.disk_usage(p).free for p in paths);req(free>=12*g.GIB,'host disk guard')
  req(int(g.docker('exec',name,'df','-Pk','/var/opt/mssql').splitlines()[-1].split()[3])*1024>=12*g.GIB,'Docker disk guard');return free
 try:
  g.docker('run','-d','--name',name,'--label','wds.cat4.canonical_docs=true','--memory','3g','--cpus','2','-e','ACCEPT_EULA=Y','-e','MSSQL_PID=Developer','-e','MSSQL_SA_PASSWORD','-e','MSSQL_MEMORY_LIMIT_MB=2048','-p','127.0.0.1::1433',image,env=env);created=True
  port=g.docker('port',name,'1433/tcp').rsplit(':',1)[1];end=time.monotonic()+240
  while time.monotonic()<end:
   try:conn=pyodbc.connect(f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes;DATABASE=master',timeout=3,autocommit=True);break
   except pyodbc.Error:time.sleep(3)
  req(conn is not None,'SQL startup');cur=conn.cursor();version=cur.execute("SELECT CONVERT(varchar(128),SERVERPROPERTY('ProductVersion'))").fetchone()[0];guard()
  cur.execute("CREATE DATABASE WDS_cat4_docs ON PRIMARY (NAME=WDS_cat4_docs,FILENAME='/var/opt/mssql/data/WDS_cat4_docs.mdf',SIZE=64MB,FILEGROWTH=64MB,MAXSIZE=2048MB) LOG ON (NAME=WDS_cat4_docs_log,FILENAME='/var/opt/mssql/data/WDS_cat4_docs_log.ldf',SIZE=64MB,FILEGROWTH=64MB,MAXSIZE=1024MB)")
  cur.execute('ALTER DATABASE WDS_cat4_docs SET RECOVERY SIMPLE');cur.execute('USE WDS_cat4_docs');conn.autocommit=False
  cur.execute('SET XACT_ABORT ON');cur.execute('SET TRANSACTION ISOLATION LEVEL SERIALIZABLE')
  cur.execute(g.blob(repo,g.PROVENANCE_BLOB).decode('utf-8'))
  for q in DDL:cur.execute(q)
  cur.execute("INSERT INTO wds.data_sources VALUES('CAT4_FIXTURE_ONLY','fixture','unrelated','https://example.invalid')")
  cur.execute("INSERT INTO wds.source_snapshots VALUES('CAT4_FIXTURE_ONLY',REPLICATE('1',64),'fixture-only',NULL,NULL)")
  conn.commit()
  def load(snap,obj,doc):
   result={}
   for t,r,k,dc in [('wds.data_sources',sources,'source_id',()),('wds.source_snapshots',snap,'source_id,snapshot_sha256',()),('wds.cat4_document_objects',obj,'object_key',()),('wds.cat4_document_cells',doc,'cell_key',(9,))]:
    result[t]=scoped_put(cur,t,r,k,dc,guard)
   conn.commit();return result
  first=load(base_snap,base_objects,base_docs);req(first['wds.cat4_document_cells']==37508,'base load')
  print('CANONICAL_DOC_BASE_PASS',first,flush=True)
  second=load(snapshots,objects,docs);req(second['wds.cat4_document_cells']==43641,'additive load')
  print('CANONICAL_DOC_ADDENDUM_PASS',second,flush=True)
  repeat=load(snapshots,objects,docs);req(not any(repeat.values()),'repeat-zero');print('CANONICAL_DOC_REPEAT_ZERO_PASS',flush=True)
  cur.execute("UPDATE wds.source_snapshots SET raw_file_path='conflict-test' WHERE source_id='CAT4_FIXTURE_ONLY'")
  altered=list(docs[0]);altered[12]='0'*64
  try:scoped_put(cur,'wds.cat4_document_cells',[tuple(altered)],'cell_key',(9,),guard)
  except ValueError as exc:
   req('existing payload conflict' in str(exc),'unexpected conflict failure');conn.rollback()
  else:raise AssertionError('conflict accepted')
  req(cur.execute("SELECT raw_file_path FROM wds.source_snapshots WHERE source_id='CAT4_FIXTURE_ONLY'").fetchone()[0]=='fixture-only','unrelated rollback')
  req(cur.execute('SELECT COUNT_BIG(*) FROM wds.cat4_document_cells').fetchone()[0]==len(docs),'canonical census')
  eligible=sum(r[6]=='numeric' and r[9] is not None and r[13] not in ROLES[-2:] for r in docs)
  req(cur.execute('SELECT COUNT_BIG(*) FROM wds.v_cat4_document_numeric_candidates').fetchone()[0]==eligible,'view census')
  req(cur.execute("SELECT COUNT_BIG(*) FROM wds.cat4_document_cells WHERE analytical_role='unit_conflict_hold'").fetchone()[0]==8,'unit hold')
  req(cur.execute("SELECT COUNT_BIG(*) FROM wds.cat4_document_cells WHERE analytical_role='context_only_no_stock_duplication'").fetchone()[0]==16,'context hold')
  req(cur.execute("SELECT COUNT_BIG(*) FROM wds.v_cat4_document_numeric_candidates WHERE analytical_role IN ('unit_conflict_hold','context_only_no_stock_duplication')").fetchone()[0]==0,'hold leaked')
  req(cur.execute('SELECT COUNT(*) FROM sys.foreign_keys WHERE is_disabled=1 OR is_not_trusted=1').fetchone()[0]==0,'FK trust')
  req(cur.execute('SELECT COUNT(*) FROM sys.check_constraints WHERE is_disabled=1 OR is_not_trusted=1').fetchone()[0]==0,'CHECK trust')
  write(out,{'status':'CAT4_CANONICAL_DOCUMENT_SQL_PASS','server_version':version,'image_id':image,'first':first,'additive':second,'repeat':repeat,'rows':len(docs),'view_candidates':eligible,'roles':dict(collections.Counter(r[13] for r in docs)),'states':dict(collections.Counter(r[6] for r in docs)),'unprojectable_numeric':sum(r[6]=='numeric' and r[9] is None for r in docs),'conflict_rollback':'PASS','unrelated_registry':'PASS','hold_exclusion':'PASS','final_sample_free_bytes':guard()})
 finally:
  try:
   if conn is not None:conn.close()
  finally:
   if created:g.docker('rm','-f','-v',name)

def selftest():
 req(official('https://www.mit.gov.it/file.pdf') and not official('https://mit.gov.it.example.org/file.pdf'),'official host')
 req(NOTICE.search('Riproduzione   vietata') and not NOTICE.search('licenza ferroviaria'),'notice fixture')
 req(len(PINS)==len(set(PINS.values()))==9 and len(PUBLISHED_PINS)==7 and len(HELD_PINS)==2 and len(DDL)==3,'schema fixture')
 try:req(False,'rejection fixture')
 except ValueError:pass
 else:raise AssertionError('missing failure guard')
 fixture=[{'source_sha256':PINS[n],'report':n,'year':'2005'} for n,count in [('cnit_2005',157),('cnit_2008',169),('cnit_2022_23',1131)] for _ in range(count)]
 keep,held=partition_road(fixture);req(len(keep)==1131 and len(held)==326 and csv_gzip(held)==csv_gzip(held),'partition fixture')
 try:partition_road(fixture[:-1])
 except ValueError:pass
 else:raise AssertionError('partition accepted missing row')
 op.selftest();print('ROAD_CANONICAL_FIXTURE_PASS',flush=True)
def main(repo,downloads,cache,expected):
 stamp=dt.datetime.now().strftime('%Y%m%d-%H%M%S-%f');out=downloads/('WDS_CAT4_ROAD_CANONICAL_'+stamp);out.mkdir();gates={};error=None;orig=None;report={}
 try:
  selftest();gates['fixture']='PASS'
  paths=[downloads,cache]
  if os.name=='nt':
   backing=Path(os.environ['LOCALAPPDATA'])/'Docker/wsl/disk/docker_data.vhdx';req(backing.is_file(),'Docker VHDX');paths.append(backing.parent)
  req(all(shutil.disk_usage(p).free>=16*g.GIB for p in paths),'16 GiB start guard')
  report['open_remote_recheck']=check_open_remote(repo,downloads);report['open_evidence_archive']=archive_open(repo,downloads,expected);gates['open_evidence_archive']='PASS'
  print('OPEN_EVIDENCE_ARCHIVE_PASS',report['open_evidence_archive'],flush=True)
  orig=g.Originals(downloads)
  with tempfile.TemporaryDirectory(prefix='cat4-road-canonical-',dir=downloads) as tmp:
   rr=build_road(repo,downloads,cache,Path(tmp),orig,out,report);gates['road_publication']='PASS'
  snapshots,objects,docs,bkeys=data_rows(downloads,cache,rr,orig);gates['lineage']='PASS'
  write(out/'canonical_document_qa.json',{'sources':len(set(r[0] for r in snapshots)),'snapshots':len(snapshots),'objects':len(objects),'documents':len(docs),'base':len(bkeys),'added':len(docs)-len(bkeys),'payload_sha256':g.fp(docs)})
  sql_gate(repo,paths,out/'canonical_sql_qa.json',snapshots,objects,docs,bkeys);gates['sql']='PASS'
 except Exception as e:error=str(e);print('GATE_ERROR',error,flush=True)
 finally:
  if orig is not None:orig.close()
  write(out/'publication_report.json',report)
 status='CAT4_ROAD_CANONICAL_OWNER_PASS_REVIEW_PENDING' if error is None and set(gates)=={'fixture','open_evidence_archive','road_publication','lineage','sql'} else 'CAT4_ROAD_CANONICAL_PARTIAL'
 write(out/'gate_report.json',{'status':status,'error':error,'gates':gates,'runner_sha256':g.digest(Path(__file__)),'outputs':[{'path':p.name,'bytes':p.stat().st_size,'sha256':g.digest(p)} for p in sorted(out.iterdir()) if p.is_file()]})
 zp=out.with_name(out.name+'_EVIDENCE.zip')
 with zipfile.ZipFile(zp,'x',zipfile.ZIP_DEFLATED) as z:
  for p in sorted(out.iterdir()):
   if p.is_file():z.write(p,p.name)
 with zipfile.ZipFile(zp) as z:req(z.testzip() is None,'evidence CRC')
 print(status,'\nEVIDENCE:',zp,'\nSHA256:',g.digest(zp),flush=True);return 0 if error is None else 2
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--self-test',action='store_true');p.add_argument('--publish-head')
 for k in ('repo','downloads','cache'):p.add_argument('--'+k,type=Path)
 a=p.parse_args()
 if a.self_test:selftest()
 else:req(all((a.repo,a.downloads,a.cache,a.publish_head)),'required arguments');raise SystemExit(main(a.repo,a.downloads,a.cache,a.publish_head))
