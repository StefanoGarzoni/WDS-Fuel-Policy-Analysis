#!/usr/bin/env python3
"""Cat4 final material delta: pinned source evidence, immutable assets, small real SQL gate."""
import argparse, collections, csv, datetime as dt, gzip, hashlib, io, json, os, re, secrets, shutil, subprocess, sys, tempfile, time, zipfile
from decimal import Decimal
from pathlib import Path
REPO='StefanoGarzoni/WDS-Fuel-Policy-Analysis'
BRANCH='work/cat4-mase-consumption-20261203'
TAG='cat4-final-material-20261208'
BASE='01-data-collection/socioeconomic-demand/'
FINAL=('WDS_CAT4_FINAL_MATERIAL_20261208-170830-897809_EVIDENCE.zip','2f48b44e806cd589872d6eb92617130d04f54ed90e62389bd1e4def6dda067a5')
MATERIAL=('WDS_CAT4_MATERIAL_REVIEW_20261207-195413-627475_EVIDENCE.zip','173f32a9a8a14952698bb24e38542e1d8b4e4044176dd8cd79c01258d8ba5504')
VISUAL='4638d453503ffed24d863b9cc9fca64b07d3f22e409f44e16044cee16f7e72f8'
OLD_DOCS_SHA='6c27fc4b8ed60a3b550ff9e1986b96977da167d6ee82bb9f14ca7c13113e9865'
MAIN='2083a2ab1ef28c2cb18389fa78153bd759888a25'
RAW_NAME='WDS_CAT4_FINAL_MATERIAL_RAW.zip'
STRUCT_NAME='WDS_CAT4_FINAL_MATERIAL_STRUCTURED.zip'
GIB=1024**3
PINS={'run_cat4_doc_oil_gate.py':'347752f001cc4bb6fe4cff96dbf931c526c00437','run_cat4_road_canonical_gate_r2.py':'3f05751c010c84160ed805a4a6bd1c23f4a2f1fb','publish_cat4_open_inputs.py':'2d31d18883802bc0995fdfc4f8d7c04ace16ee82','prepare_road_supplement.py':'747b75db82a48dc10123fd71de1d0682e8e1c865','prepare_cat4_handoff.py':'64f4c41143189e1ac4d15d1291448ccb78fe9512'}
NOTICE=re.compile(r'uso\s+(?:esclusivamente\s+)?interno|tutti\s+i\s+diritti\s+riservati|riproduzione\s+(?:\w+\s+){0,4}vietata|vietat[ao]\s+(?:la\s+)?riproduzione|all\s+rights\s+reserved|do\s+not\s+distribute|confidential|copyright|©',re.I)

def req(ok,msg):
    if not ok: raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def fp(x):return sha(js(x).encode())
def write(p,x):p.write_bytes((json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n').encode())
def run(*a,timeout=240,env=None):
    p=subprocess.run([str(x) for x in a],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout,env=env)
    if p.returncode:raise RuntimeError(str(a[0])+' '+str(a[1])+' failed: '+p.stderr.decode('utf-8','replace')[-1000:])
    return p.stdout

def verify_zip(p,pin,expected_status,gates):
    req(digest(p)==pin,'ZIP pin '+p.name)
    with zipfile.ZipFile(p) as z:
        m=json.loads(z.read('gate_report.json'));names=z.namelist()
        req(z.testzip() is None and len(names)==len(set(names)),'ZIP CRC/inventory')
        req(m['status']==expected_status and not m.get('errors') and len(m['gates'])==gates and set(m['gates'].values())=={'PASS'},'prior gate '+p.name)
        req(set(names)=={'gate_report.json'}|{x['path'] for x in m['outputs']},'manifest inventory')
        for x in m['outputs']:
            b=z.read(x['path']);req(len(b)==x['bytes'] and sha(b)==x['sha256'],'member SHA '+x['path'])
    return m

def local_inputs(downloads,bundle):
    verify_zip(downloads/FINAL[0],FINAL[1],'CAT4_FINAL_MATERIAL_OWNER_PASS_REVIEW_PENDING',5)
    verify_zip(downloads/MATERIAL[0],MATERIAL[1],'CAT4_MATERIAL_REVIEW_OWNER_PASS_REVIEW_PENDING',6)
    with zipfile.ZipFile(downloads/FINAL[0]) as z:
        m,t,r=[json.loads(z.read(n+'_candidates.json')) for n in ('macro','tourism','road')]
        idx={(x['sha256'],x['page']):x for x in json.loads(z.read('targeted_visual_index.json'))}
        p=bundle/'visual_road_rows.json';req(digest(p)==VISUAL,'manual visual selection pin');v=json.loads(p.read_bytes())
        for x in v:
            q=idx[x['source_sha256'],x['page']];req(q['sha256_png']==x['page_png_sha256']==sha(z.read(q['png'])),'visual page hash')
        rights=json.loads(z.read('source_rights_review.json'));discrepancies=json.loads(z.read('candidate_discrepancies.json'))
    with zipfile.ZipFile(downloads/MATERIAL[0]) as z:ledger=json.loads(z.read('material_ledger.json'))
    req((len(m),len(t),len(r),len(v))==(2337,155,178,32),'delta census')
    req(collections.Counter(x['state'] for x in m)=={'numeric':2120,'published_nonnumeric':217},'macro states')
    req(len({x['source_sha256'] for x in r+v})==17 and len(rights)==17,'road reports census')
    def sk(x):return tuple(x[k] for k in ('network','vehicle_class','year','start_month','end_month','benchmark_year','benchmark_start_month','benchmark_end_month'))
    req(len({sk(x) for x in r+v})==210,'road semantic duplicate')
    req(collections.Counter(x['period_kind'] for x in r+v)=={'quarter':166,'year_to_date':44},'road period census')
    for x in r+v:req(re.fullmatch(r'[+-]?\d+%',x['raw_percent']) and Decimal(x['value_percent'])==Decimal(x['raw_percent'][:-1]),'road exact percentage')
    return {'macro':m,'tourism':t,'road':r+v},rights,ledger,discrepancies

def load_helpers(repo,head,folder):
    folder.mkdir();sys.path.insert(0,str(folder))
    for name,pin in PINS.items():
        b=run('git','-C',repo,'cat-file','blob',head+':'+BASE+name)
        req(hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==pin,'helper pin '+name)
        compile(b,name,'exec');(folder/name).write_bytes(b)
    import run_cat4_doc_oil_gate as g
    import run_cat4_road_canonical_gate_r2 as r
    import publish_cat4_open_inputs as op
    return g,r,op

def git_json(repo,head,path):return json.loads(run('git','-C',repo,'cat-file','blob',head+':'+BASE+path))
def remote_release(index):
    rel=json.loads(run('gh','api','repos/'+REPO+'/releases/tags/'+index['tag']))
    req(rel['id']==index['release_id'] and not rel['draft'],'prior release identity')
    got={a['name']:a for a in rel['assets']}
    for n,v in index['assets'].items():
        x=got[n];req(x['id']==v['asset_id'] and x['size']==v['bytes'] and x['digest']=='sha256:'+v['sha256'] and x['state']=='uploaded','prior remote asset pin '+n)
    return rel

def reconstruct_baseline(a,work,g,r,op,orig,road_index):
    # Reuse the published, already verified filtered road export; no new source download.
    name='WDS_CAT4_ROAD_STRUCTURED.zip';pin=road_index['assets'][name]['sha256']
    run('gh','release','download',road_index['tag'],'--repo',REPO,'--pattern',name,'--dir',work,timeout=300)
    path=work/name;req(digest(path)==pin,'prior road structured asset pin')
    with zipfile.ZipFile(path) as z:
        op.verify(z);b=z.read('selected/road_supplement.csv.gz')
    req(sha(b)==road_index['structured_members']['selected/road_supplement.csv.gz']['sha256'],'prior road export pin')
    rr=list(csv.DictReader(io.StringIO(gzip.decompress(b).decode('utf-8'))));req(len(rr)==1131,'prior road rows')
    snapshots,objects,docs,keys=r.data_rows(a.downloads,a.cache,rr,orig)
    req(len(docs)==81149 and len(keys)==37508 and g.fp(docs)==OLD_DOCS_SHA,'prior canonical document payload pin')
    print('BASELINE_OFFLINE_EXACT_PASS',len(docs),flush=True)
    return snapshots,objects,docs

def source_plan(data,rights,ledger,base_snap,orig,g,out):
    import fitz
    inventory={x['sha256']:x for x in ledger['originals']};old={x[1]:x[2] for x in base_snap};req(len(old)==len(base_snap),'baseline raw identity not unique across sources');review={x['source_sha256']:x for x in rights}
    roots={x['parent_sha256'] for k in ('macro','tourism') for x in data[k]}|{x['source_sha256'] for x in data['road']}
    req(len(roots)==19,'delta originals census');raws={};records={};holds=[]
    for h in sorted(roots):
        a=inventory[h];req(not a['disposition'].startswith('RIGHTS_HOLD'),'rights-held source');receipts=a['receipts'];kind=receipts[0]['kind'];b,_=orig.raw(h,'final_incremental');req(sha(b)==h,'raw pin')
        rec={'sha256':h,'bytes':len(b),'receipts':receipts,'raw_path':old.get(h),'reuse_existing':h in old}
        if h in review:
            req(kind=='pdf' and all(re.fullmatch(r'https://(?:www\.)?mit\.gov\.it/[^\s]+',x['url']) for x in receipts),'MIT official URL')
            hits=[];unreadable=0
            with fitz.open(stream=b,filetype='pdf') as pdf:
                req(len(pdf)==review[h]['pages'],'PDF page count')
                for no,page in enumerate(pdf,1):
                    t=page.get_text();unreadable+=not bool(t.strip())
                    if NOTICE.search(t):hits.append(no)
            rec.update(provider='MIT',license='CC BY 3.0 IT unless otherwise stated; third-party rights prevail',legal_terms='https://www.mit.gov.it/note-legali',notice_pages=hits,textless_pages=unreadable,extraction_limitation='2022 Q2 summary text encoding corrupted; selected printed cells visually reviewed, original scan not proof of no notice' if h.startswith('826f2d6058c7') else 'Text scan is not full visual/legal review')
            if hits:holds.append(h)
            if h not in old and not hits:raws[h]=b;rec['raw_path']='https://github.com/'+REPO+'/releases/download/'+TAG+'/'+RAW_NAME+'!/raw/'+h
        else:
            req(h in old and all('istat.it/' in x['url'] for x in receipts),'ISTAT already published parent')
            rec.update(provider='ISTAT',license='CC BY 4.0 unless otherwise stated; editorial Eurostat source attribution retained',legal_terms='https://www.istat.it/note-legali/')
        records[h]=rec
    write(out/'source_dispositions.json',{'sources':records,'holds':holds,'scope':'Default provider terms, explicit notice scan and source-specific limitations; no guarantee of third-party rights. Existing ANAS/CNIT holds remain excluded.'})
    req(not holds,'new explicit rights notice; no publication or SQL for candidate scope; review holds')
    req(len(raws)==13 and all(x['raw_path'] for x in records.values()),'new raw count / prior registry reuse')
    return records,raws

def verify_visual(data,orig):
    import fitz
    groups=collections.defaultdict(list)
    for x in data['road']:
        if 'visual_locator' in x:groups[x['source_sha256']].append(x)
    for h,rr in groups.items():
        b,_=orig.raw(h,'visual_replay')
        with fitz.open(stream=b,filetype='pdf') as pdf:
            for page in {x['page'] for x in rr}:
                pix=pdf[page-1].get_pixmap(matrix=fitz.Matrix(1.7,1.7),alpha=False).tobytes('png')
                req(all(sha(pix)==x['page_png_sha256'] for x in rr if x['page']==page),'visual original raster pin')
    print('VISUAL_ORIGINAL_PAGE_REPLAY_PASS',len(groups),sum(len({x['page'] for x in rr}) for rr in groups.values()),flush=True)

def canonical_rows(data,records,g,base_snap=(),base_obj=(),base_docs=()):
    # Pure conversion using canonical document schema 079. All old objects remain immutable.
    snapshots={(r[0],r[1]):r for r in base_snap};objects={r[0]:r for r in base_obj};prior={r[0] for r in base_docs};seen=set();docs=[];new_s=set();new_o=set();physical=set()
    for kind,rr in data.items():
        for x in rr:
            source=x['source_id'];root=x['source_sha256'] if kind=='road' else x['parent_sha256'];child=root if kind=='road' else x['workbook_sha256'];member=x['report'] if kind=='road' else x['member']
            obj=g.fp([source,root,child,member]);o=(obj,source,root,child,g.width(member,500));req(obj not in objects or objects[obj]==o,'object identity conflict');objects[obj]=o;new_o.add(obj)
            sk=(source,root);s=(source,root,g.width(records[root]['raw_path'],500),None,None);req(sk not in snapshots or snapshots[sk]==s,'snapshot identity conflict');snapshots[sk]=s;new_s.add(sk)
            if kind=='road':
                loc=[x['page'],x['table'],x.get('bbox_pdf_points',x.get('visual_locator'))];state='numeric';raw=x['raw_percent'];unit='percent';value=x['value_percent'];measure='reported_change';month=x['end_month'];scope='material_road_period_change'
            else:
                loc=[x['sheet'],x['row'],x['column']];state=x.get('state','numeric');raw=x['original_value'];unit=x['unit'];value=raw if state=='numeric' else None;measure=x['measure'];month=x['month'];scope='material_'+kind
                if state=='numeric':req(Decimal(raw).is_finite() and float.fromhex(x['binary64_hex'])==float(raw),'binary64')
            cell=g.fp([obj,loc]);req(cell not in seen and cell not in prior,'duplicate/colliding old cell '+cell);seen.add(cell)
            pk=(root,child,member,js(loc));req(pk not in physical,'duplicate physical coordinate');physical.add(pk)
            payload=g.width(g.j(x),4000);projected=g.decimal_text(value) if value is not None else None
            docs.append((cell,obj,scope,int(x['year']),int(month),g.width(measure,64),state,g.width(raw,128),g.width(unit,128),projected,g.width(g.j(loc),512),payload,sha(payload.encode()),'source_native_not_harmonized'))
    req(len(docs)==2702 and len(new_s)==19,'canonical delta census')
    return sorted(snapshots[k] for k in new_s),sorted(objects[k] for k in new_o),sorted(docs)

def sql_gate(a,g,r,base,snaps,objs,docs,out):
    import pyodbc
    paths=[a.downloads,a.cache];backing=Path(os.environ['LOCALAPPDATA'])/'Docker/wsl/disk/docker_data.vhdx'
    req(backing.is_file(),'Docker VHDX pin');paths.append(backing.parent)
    req(min(shutil.disk_usage(p).free for p in paths)>=16*GIB,'16 GiB start guard')
    req(g.docker('info','--format','{{.OSType}}')=='linux' and 'ODBC Driver 18 for SQL Server' in pyodbc.drivers(),'SQL environment')
    image=g.docker('image','inspect',g.IMAGE,'--format','{{.Id}}');req(image=='sha256:4525e3efac9f3e241cb003bb2ff2a82818b502f37e12049d788b1a9fa7e13b7f','SQL image differs from prior proof')
    catalog=run('git','-C',a.repo,'cat-file','blob',MAIN+':01-data-collection/database/source_catalog.csv').decode('utf-8-sig')
    sources=sorted((x['source_id'],x['category'],x['dataset_slug'],x['official_url']) for x in csv.DictReader(io.StringIO(catalog)) if x['source_id'] in {v[0] for v in snaps});req(len(sources)==3,'source catalog')
    bs,bo,bd=base;seed={}
    for d in bd:seed.setdefault(d[1],d)
    req(len(seed)==len(bo),'baseline object seed coverage')
    name='wds-cat4-material-'+secrets.token_hex(6);pwd='Wds!'+secrets.token_urlsafe(24)+'9a';env=os.environ.copy();env['MSSQL_SA_PASSWORD']=pwd;conn=None;created=False
    def guard():
        free=min(shutil.disk_usage(p).free for p in paths);req(free>=12*GIB,'host disk guard');req(int(g.docker('exec',name,'df','-Pk','/var/opt/mssql').splitlines()[-1].split()[3])*1024>=12*GIB,'Docker disk guard');return free
    try:
        g.docker('run','-d','--name',name,'--label','wds.cat4.final.material=true','--memory','3g','--cpus','2','-e','ACCEPT_EULA=Y','-e','MSSQL_PID=Developer','-e','MSSQL_SA_PASSWORD','-e','MSSQL_MEMORY_LIMIT_MB=2048','-p','127.0.0.1::1433',image,env=env);created=True
        port=g.docker('port',name,'1433/tcp').rsplit(':',1)[1];req(port.isdigit(),'SQL port');end=time.monotonic()+240
        while time.monotonic()<end:
            try:conn=pyodbc.connect(f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes;DATABASE=master',timeout=3,autocommit=True);break
            except pyodbc.Error:time.sleep(3)
        req(conn is not None,'SQL startup');cur=conn.cursor();version=cur.execute("SELECT CONVERT(varchar(128),SERVERPROPERTY('ProductVersion'))").fetchone()[0];req(version=='16.0.4325.4','SQL version')
        cur.execute("CREATE DATABASE WDS_cat4_material ON PRIMARY (NAME=WDS_cat4_material,FILENAME='/var/opt/mssql/data/WDS_cat4_material.mdf',SIZE=64MB,FILEGROWTH=64MB,MAXSIZE=2048MB) LOG ON (NAME=WDS_cat4_material_log,FILENAME='/var/opt/mssql/data/WDS_cat4_material_log.ldf',SIZE=64MB,FILEGROWTH=64MB,MAXSIZE=1024MB)")
        cur.execute('ALTER DATABASE WDS_cat4_material SET RECOVERY SIMPLE');cur.execute('USE WDS_cat4_material');conn.autocommit=False
        cur.execute('SET XACT_ABORT ON');cur.execute('SET TRANSACTION ISOLATION LEVEL SERIALIZABLE')
        cur.execute(g.blob(a.repo,g.PROVENANCE_BLOB).decode('utf-8'))
        ddl=run('git','-C',a.repo,'cat-file','blob',a.head+':01-data-collection/database/schema/079_cat4_document_native.sql');req(hashlib.sha1(b'blob '+str(len(ddl)).encode()+b'\0'+ddl).hexdigest()=='049cace58e62bd6cb37e20b8184f024788b63c56','079 migration pin')
        statements=[s.strip() for s in re.split(r'^GO\s*$',ddl.decode('utf-8'),flags=re.M) if s.strip()];req(statements==[s.strip() for s in r.DDL],'079 migration matches tested DDL')
        for stmt in statements:cur.execute(stmt)
        conn.commit()
        def load(s,o,d):
            result={}
            for table,rows,keys,dec in [('wds.data_sources',sources,'source_id',()),('wds.source_snapshots',s,'source_id,snapshot_sha256',()),('wds.cat4_document_objects',o,'object_key',()),('wds.cat4_document_cells',d,'cell_key',(9,))]:result[table]=r.scoped_put(cur,table,rows,keys,dec,guard)
            conn.commit();return result
        before=load(bs,bo,list(seed.values()));req(before['wds.cat4_document_cells']==len(seed),'baseline seed')
        print('SQL_BASELINE_SEED_PASS',len(seed),flush=True)
        first=load(snaps,objs,docs);req(first['wds.cat4_document_cells']==2702,'delta insert census');repeat=load(snaps,objs,docs);req(not any(repeat.values()),'delta replay zero')
        bad=list(docs[0]);bad[12]='0'*64
        try:r.scoped_put(cur,'wds.cat4_document_cells',[tuple(bad)],'cell_key',(9,),guard)
        except ValueError as ex:req('existing payload conflict' in str(ex),'unexpected rollback');conn.rollback()
        else:raise AssertionError('conflict accepted')
        req(not any(load(snaps,objs,docs).values()),'rollback readback')
        req(not any(load(bs,bo,list(seed.values())).values()),'baseline seed changed')
        req(cur.execute('SELECT COUNT_BIG(*) FROM wds.cat4_document_cells').fetchone()[0]==len(seed)+2702,'SQL total census')
        eligible=sum(x[6]=='numeric' and x[9] is not None for x in docs);actual=cur.execute("SELECT COUNT_BIG(*) FROM wds.v_cat4_document_numeric_candidates WHERE scope IN ('material_macro','material_tourism','material_road_period_change')").fetchone()[0];req(actual==eligible,'delta visible projection census')
        for table in ('sys.foreign_keys','sys.check_constraints'):req(cur.execute('SELECT COUNT(*) FROM '+table+' WHERE is_disabled=1 OR is_not_trusted=1').fetchone()[0]==0,'constraint trust')
        write(out/'sql_qa.json',{'status':'CAT4_FINAL_MATERIAL_INCREMENTAL_SQL_PASS','version':version,'image':image,'first':first,'repeat':repeat,'conflict_rollback':'PASS','baseline_full_offline_cells':len(bd),'baseline_sql_seed_cells':len(seed),'baseline_sql_seed_unchanged':'PASS','delta_rows':len(docs),'delta_states':dict(collections.Counter(x[6] for x in docs)),'delta_visible_candidates':eligible,'unprojectable_numeric':sum(x[6]=='numeric' and x[9] is None for x in docs),'payload_sha256':g.fp(docs),'final_free_bytes':guard(),'scope':'001/079 actual SQL, all delta rows, one prior cell per prior object; full prior canonical data collision checked offline. No simultaneous whole-category DB claim.'})
        print('CAT4_FINAL_MATERIAL_INCREMENTAL_SQL_PASS',len(docs),eligible,flush=True)
    finally:
        try:
            if conn is not None:conn.close()
        finally:
            if created:g.docker('rm','-f','-v',name)

def publish(a,work,data,records,raws,discrepancies,g,op,out):
    # No mixed local evidence, held PDFs, or rendered page images are published.
    provenance=op.js({'source_records':records,'bindings':{k:sorted({x.get('parent_sha256',x.get('source_sha256')) for x in rr}) for k,rr in data.items()},'input_evidence_sha256':FINAL[1],'visual_selection_sha256':VISUAL,'attribution':'ISTAT, Eurostat and MIT/STM; native values, source-specific limitations, original page/sheet locators and independent period semantics retained.'})
    attribution=op.js({'ISTAT':'https://www.istat.it/note-legali/','MIT':'https://www.mit.gov.it/note-legali','Eurostat':'https://ec.europa.eu/eurostat/help/copyright-notice','conditions':'Attribute source and transformations; exceptions and third-party rights prevail. No additional reuse permission asserted.'})
    raw={'raw/'+h:op.bytes_item(b) for h,b in raws.items()}
    struct={'selected/'+k+'.json':op.bytes_item(op.js(rr)) for k,rr in data.items()}
    struct['qa/candidate_discrepancies.json']=op.bytes_item(op.js(discrepancies))
    sql=json.loads((out/'sql_qa.json').read_bytes())
    struct['qa/canonical_payload.json']=op.bytes_item(op.js({k:sql[k] for k in ('delta_rows','delta_states','delta_visible_candidates','unprojectable_numeric','payload_sha256')}))
    struct['replay/run_cat4_final_incremental.py']=op.bytes_item(Path(__file__).read_bytes())
    struct['replay/visual_road_rows.json']=op.bytes_item((a.bundle/'visual_road_rows.json').read_bytes())
    for d in (raw,struct):d['provenance/receipts.json']=op.bytes_item(provenance);d['ATTRIBUTION.json']=op.bytes_item(attribution)
    assets={}
    for name,items in ((RAW_NAME,raw),(STRUCT_NAME,struct)):
        p=work/name;m=op.package(p,items);assets[name]={'sha256':digest(p),'bytes':p.stat().st_size,'members':m}
    report={'assets':assets,'scope_counts':{k:len(v) for k,v in data.items()},'new_raw_objects':len(raws),'reused_raw_objects':len(records)-len(raws),'source_paths':{h:x['raw_path'] for h,x in records.items()},'status':'PARTIAL'}
    op.TAG=TAG;op.TARGET=a.head;op.run=lambda *args:run(*args,timeout=600)
    try:op.publish(a.repo,work,assets,report);report['status']='CAT4_FINAL_MATERIAL_PUBLICATION_PASS'
    finally:write(out/'publication_report.json',report)
    print('CAT4_FINAL_MATERIAL_PUBLICATION_PASS',len(raws),flush=True)
    return report

def archive_code_and_reports(a,out):
    # Exact lease and temporary index; no working-tree checkout or main update.
    ref='refs/heads/'+BRANCH
    def git(*args,env=None):return run('git','-C',a.repo,*args,env=env).decode().strip()
    req(git('ls-remote','origin',ref).split()==[a.head,ref],'remote branch moved')
    entries={BASE+'run_cat4_final_incremental.py':Path(__file__),BASE+'material_final_visual_20261208.json':a.bundle/'visual_road_rows.json',BASE+'material_final_publication_20261208.json':out/'publication_report.json',BASE+'material_final_sql_20261208.json':out/'sql_qa.json'}
    with tempfile.TemporaryDirectory() as t:
        env=os.environ.copy();env['GIT_INDEX_FILE']=str(Path(t)/'index');git('read-tree',a.head,env=env);pins={}
        for path,p in entries.items():
            oid=git('hash-object','--no-filters','-w','--',str(p));pins[path]=oid;git('update-index','--add','--cacheinfo','100644,'+oid+','+path,env=env)
        tree=git('write-tree',env=env);commit=git('commit-tree',tree,'-p',a.head,'-m','Cat4: publish final incremental material scope and SQL evidence',env=env)
        git('push','origin',commit+':'+ref);req(git('ls-remote','origin',ref).split()==[commit,ref],'remote push verification')
        for path,oid in pins.items():req(git('rev-parse',commit+':'+path)==oid,'archived file pin')
    write(out/'archive_qa.json',{'status':'PASS','commit':commit,'git_blobs':pins});print('ARCHIVE_PASS',commit,flush=True)

def main(a):
    out=a.downloads/('WDS_CAT4_FINAL_INCREMENTAL_'+dt.datetime.now().strftime('%Y%m%d-%H%M%S-%f'));out.mkdir();gates={};error=None;orig=None
    try:
        data,rights,ledger,discrepancies=local_inputs(a.downloads,a.bundle);gates['inputs']='PASS';print('FINAL_INPUTS_PASS',flush=True)
        with tempfile.TemporaryDirectory(prefix='cat4-final-incremental-',dir=a.downloads) as td:
            work=Path(td);g,r,op=load_helpers(a.repo,a.head,work/'helpers');gates['helpers']='PASS'
            openidx=git_json(a.repo,a.head,'open_publication_20261207.json');roadidx=git_json(a.repo,a.head,'road_publication_20261207.json');remote_release(openidx);remote_release(roadidx);gates['prior_remote']='PASS'
            orig=g.Originals(a.downloads);base=reconstruct_baseline(a,work,g,r,op,orig,roadidx);gates['baseline']='PASS'
            records,raws=source_plan(data,rights,ledger,base[0],orig,g,out);verify_visual(data,orig);gates['originals_rights']='PASS'
            snaps,objs,docs=canonical_rows(data,records,g,*base);gates['lineage']='PASS'
            sql_gate(a,g,r,base,snaps,objs,docs,out);gates['sql']='PASS'
            publish(a,work,data,records,raws,discrepancies,g,op,out);gates['publication']='PASS'
            archive_code_and_reports(a,out);gates['archive']='PASS'
    except Exception as e:error=str(e);print('GATE_ERROR',error,flush=True)
    finally:
        if orig is not None:orig.close()
    status='CAT4_FINAL_INCREMENTAL_OWNER_PASS_REVIEW_PENDING' if len(gates)==9 and set(gates.values())=={'PASS'} and error is None else 'CAT4_FINAL_INCREMENTAL_PARTIAL'
    write(out/'gate_report.json',{'status':status,'error':error,'gates':gates,'runner_sha256':digest(Path(__file__)),'outputs':[{'path':p.name,'bytes':p.stat().st_size,'sha256':digest(p)} for p in sorted(out.iterdir()) if p.is_file()]})
    zp=out.with_name(out.name+'_EVIDENCE.zip')
    with zipfile.ZipFile(zp,'x',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(out.iterdir()):
            if p.is_file():z.write(p,p.name)
    with zipfile.ZipFile(zp) as z:req(z.testzip() is None,'ZIP CRC')
    print(status,'\nEVIDENCE:',zp,'\nSHA256:',digest(zp),flush=True);return 0 if error is None else 2

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('repo','downloads','cache','bundle'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--head',required=True);p.add_argument('--preflight-only',action='store_true');a=p.parse_args()
    if a.preflight_only:
        d,*_=local_inputs(a.downloads,a.bundle);print('FINAL_INPUTS_PASS',{k:len(v) for k,v in d.items()})
    else:raise SystemExit(main(a))
