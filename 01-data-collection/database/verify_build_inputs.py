#!/usr/bin/env python3
"""B01 byte retrieval and B02 disposable schema gate; never load source facts."""
import argparse, csv, datetime as dt, hashlib, io, json, os, re, secrets, shutil, subprocess, sys, tempfile, time, types, zipfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = 'StefanoGarzoni/WDS-Fuel-Policy-Analysis'
REMOTE = 'https://github.com/'+REPO+'.git'
DB = '01-data-collection/database/'
INVENTORY_REF = '624a3c4d4e2ad751566e2886ac85bdde3d84dcee'
PINS = {'build_scope_20261203.json':'0b27ad063d830cb3af01a0b74a68e06aed6fc7f9', 'build_assets_20261203.json':'f0f2c804b122936f4abb0825ace2f4d1cb7a8272'}
BLOCK = 1024*1024
HEX40 = re.compile(r'[0-9a-f]{40}\Z')
HEX64 = re.compile(r'[0-9a-f]{64}\Z')
SAFE = re.compile(r'[A-Za-z0-9][A-Za-z0-9._ -]*\Z')

def req(ok, msg):
    if not ok: raise ValueError(msg)

def now(): return dt.datetime.now(dt.timezone.utc).isoformat()
def jb(x): return (json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2,default=str)+'\n').encode('utf-8')
def put(p,x):
    p=Path(p); p.parent.mkdir(parents=True,exist_ok=True)
    t=p.with_name(p.name+'.tmp'); t.write_bytes(jb(x)); os.replace(t,p)
def read(p): return json.loads(Path(p).read_bytes())
def blob_id(b): return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def sha_file(p):
    h=hashlib.sha256(); n=0
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(BLOCK),b''): h.update(b); n+=len(b)
    return n,h.hexdigest()
def cmd(*args,env=None):
    a=[str(x) for x in args]; r=subprocess.run(a,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env)
    if r.returncode: raise RuntimeError(f'{Path(a[0]).name} {a[1]} failed ({r.returncode}): '+r.stderr.decode('utf-8','replace')[-1000:])
    return r.stdout
def git(repo,*args): return cmd('git','-C',repo,*args)
def oid(repo,spec):
    v=git(repo,'rev-parse','--verify',spec).decode('ascii').strip(); req(HEX40.fullmatch(v),'invalid Git object id'); return v
def git_bytes(repo,ref,path,expected=None):
    h=oid(repo,ref+':'+path); b=git(repo,'cat-file','blob',h)
    req(blob_id(b)==h and (expected is None or h==expected),'Git blob mismatch: '+path); return b
def walk(x):
    if isinstance(x,dict):
        yield x
        for v in x.values(): yield from walk(v)
    elif isinstance(x,list):
        for v in x: yield from walk(v)
def manifest_match(raw,ref,a):
    if ref.endswith('.md'):
        s=raw.decode('utf-8-sig'); return all(x in s for x in (a['name'],a['sha256'],f"{a['bytes']:,}",str(a['asset_id'])))
    return any(o.get('name')==a['name'] and o.get('sha256')==a['sha256'] and o.get('bytes',o.get('size_bytes',o.get('size')))==a['bytes'] and o.get('asset_id',a['asset_id'])==a['asset_id'] and o.get('tag',o.get('release_tag',a['tag']))==a['tag'] for o in walk(json.loads(raw)))
def inventory(repo):
    s,a=[json.loads(git_bytes(repo,INVENTORY_REF,DB+n,h)) for n,h in PINS.items()]
    req(s['repository']==a['repository']==REPO and s['base_commit']==a['base_commit'] and s['private'] is True,'inventory identity')
    req(len(s['datasets'])==31 and len({i for d in s['datasets'] for i in d['source_ids']})==40,'source census')
    req(len(a['assets'])==a['asset_count']==129 and len({v['asset_id'] for v in a['assets']})==129 and len({(v['tag'],v['name']) for v in a['assets']})==129 and sum(v['bytes'] for v in a['assets'])==a['total_bytes']==9651195400 and len({v['tag'] for v in a['assets']})==28,'asset census')
    req(len(s['canonical_migrations'])==67,'migration census'); return s,a

def init_cache(cache,scope):
    marker=cache/'cache_identity.json'; wanted={'repository':REPO,'base_commit':scope['base_commit'],'inventory_commit':INVENTORY_REF}
    if cache.exists(): req(marker.is_file() and read(marker)==wanted or not any(cache.iterdir()),'cache is not owned by this frozen build')
    cache.mkdir(parents=True,exist_ok=True)
    if not marker.exists(): put(marker,wanted)

def fetch_ref(bare,remote,commit,tree,label):
    receipt=bare.parent/(label+'_git_receipt.json'); ref='refs/wds/'+label
    if receipt.exists():
        r=read(receipt); req(r['commit']==commit and r['tree']==tree and r['remote']==remote,'Git receipt mismatch')
        req(oid(bare,ref)==commit and oid(bare,commit+'^{tree}')==tree,'cached Git identity mismatch'); return 'verified_cache'
    git(bare,'fetch','--depth=1','--no-tags',remote,commit)
    req(oid(bare,'FETCH_HEAD')==commit and oid(bare,commit+'^{tree}')==tree,'fresh Git identity mismatch')
    git(bare,'update-ref',ref,commit); put(receipt,{'remote':remote,'commit':commit,'tree':tree,'retrieved_utc':now()}); return 'fresh_remote'

def tree_entries(repo,ref):
    rows=[]
    for x in git(repo,'ls-tree','-r','-l','-z',ref).split(b'\0'):
        if not x: continue
        meta,path=x.split(b'\t',1); mode,kind,h,size=meta.decode('ascii').split()
        req(kind=='blob' and mode in ('100644','100755') and HEX40.fullmatch(h) and size.isdigit(),'unsupported Git tree entry')
        rows.append({'path':path.decode('utf-8'),'blob':h,'bytes':int(size)})
    req(rows and len({r['path'] for r in rows})==len(rows),'Git tree census'); return rows

def audit_blobs(repo,rows):
    seen={}; proc=subprocess.Popen(['git','-C',str(repo),'cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    ok=False
    try:
        for r in rows:
            h=r['blob']; size=r['bytes']
            if h not in seen:
                proc.stdin.write(h.encode()+b'\n'); proc.stdin.flush()
                head=proc.stdout.readline().split(); req(head==[h.encode(),b'blob',str(size).encode()],'invalid Git batch header')
                g=hashlib.sha1(b'blob '+str(size).encode()+b'\0'); s=hashlib.sha256(); remaining=size; first=True; lfs=False
                while remaining:
                    b=proc.stdout.read(min(BLOCK,remaining)); req(b,'short Git blob read'); remaining-=len(b); g.update(b); s.update(b)
                    if first: lfs=b.startswith(b'version https://git-lfs.github.com/spec/v1'); first=False
                req(proc.stdout.read(1)==b'\n' and g.hexdigest()==h,'Git blob SHA mismatch')
                seen[h]=(size,s.hexdigest(),lfs)
            n,d,lfs=seen[h]; req(n==size,'Git blob size mismatch'); r.update(sha256=d,lfs_pointer=lfs)
        ok=True
    finally:
        proc.stdin.close()
        if not ok: proc.kill()
        rc=proc.wait(); proc.stdout.close()
        if ok: req(rc==0,'Git batch failed')
    return rows

def verify_git(cache,scope,out,remote=REMOTE):
    bare=cache/'git_objects'; bare.mkdir(exist_ok=True)
    if not (bare/'HEAD').exists(): cmd('git','init','--bare',bare)
    base=scope['base_commit']; ex=scope['extra_git_archive']
    modes={'base':fetch_ref(bare,remote,base,scope['base_tree'],'base'),'archive':fetch_ref(bare,remote,ex['commit'],ex['tree'],'archive')}
    rows=audit_blobs(bare,tree_entries(bare,base)); index={r['path']:r for r in rows}
    if base=='6af98d24e3026a4698dde1df9d6cf500c663b886': req(len(rows)==1980 and sum(r['bytes'] for r in rows)==817135457,'frozen root census')
    for t in scope['trees']:
        sub=[r for r in rows if r['path'].startswith(t['path']+'/')]
        req(oid(bare,base+':'+t['path'])==t['tree'] and len(sub)==t['files'] and sum(r['bytes'] for r in sub)==t['bytes'],'subtree census '+t['path'])
        req(not any(r['lfs_pointer'] for r in sub),'unmaterialized LFS pointer '+t['path'])
    for r in scope['canonical_migrations']:
        a=index[r['path']]; req(a['blob']==r['blob'] and a['bytes']==r['bytes'],'migration pin '+r['path'])
    req(index[scope['catalog']['path']]['blob']==scope['catalog']['blob'],'catalog pin')
    extra=audit_blobs(bare,tree_entries(bare,ex['commit'])); ix={r['path']:r for r in extra}
    req(ix['manifest.json']['blob']==ex['manifest_git_blob'],'CIF manifest pin')
    req(len(ex['parts'])==7 and [p['name'] for p in ex['parts']]==[f'part-{i:03}.bin' for i in range(1,8)],'CIF part order')
    dest=cache/ex['archive_filename']; temp=dest.with_name(dest.name+'.tmp')
    with temp.open('wb') as f:
        for p in ex['parts']:
            r=ix[p['name']]; req((r['blob'],r['bytes'],r['sha256'])==(p['git_blob'],p['bytes'],p['sha256']),'CIF part pin')
            b=git_bytes(bare,ex['commit'],p['name'],p['git_blob']); f.write(b)
    req(sha_file(temp)==(ex['archive_bytes'],ex['archive_sha256']),'CIF reassembly hash')
    with zipfile.ZipFile(temp) as z: req(z.testzip() is None,'CIF archive CRC')
    os.replace(temp,dest)
    put(out/'git_audit.json',{'status':'PASS','modes':modes,'base_commit':base,'files':rows,'extra_commit':ex['commit'],'extra_files':extra,'cif_archive_sha256':ex['archive_sha256']})
    print('B01_GIT_PASS',len(rows),'files',sum(r['bytes'] for r in rows),'bytes; CIF 7 parts PASS',flush=True); return bare

def release_metadata(assets):
    req(json.loads(cmd('gh','api','repos/'+REPO))['private'] is True,'repository must remain private')
    found={}; page=1
    while True:
        items=json.loads(cmd('gh','api',f'repos/{REPO}/releases?per_page=100&page={page}'))
        for r in items:
            for a in r['assets']:
                found[a['id']]=(r['tag_name'],a['name'],a['size'],a.get('digest'),a['state'],r['draft'])
        if len(items)<100: break
        page+=1
    for a in assets: req(found.get(a['asset_id'])==(a['tag'],a['name'],a['bytes'],'sha256:'+a['sha256'],'uploaded',False),'live asset metadata mismatch '+a['name'])
    return len(found)

def retrieve_asset(cache,a,download):
    req(SAFE.fullmatch(a['tag']) and SAFE.fullmatch(a['name']) and not a['name'].endswith((' ','.')) and HEX64.fullmatch(a['sha256']),'unsafe asset metadata')
    folder=cache/'releases'/a['tag']; folder.mkdir(parents=True,exist_ok=True); dest=folder/a['name']; receipt=dest.with_name(dest.name+'.receipt.json')
    identity={k:a[k] for k in ('tag','asset_id','name','bytes','sha256')}
    if dest.is_file() and receipt.is_file():
        old=read(receipt)
        if old.get('identity')==identity and old.get('retrieved_utc') and sha_file(dest)==(a['bytes'],a['sha256']): return {**old,'mode':'verified_cache'}
    req(shutil.disk_usage(folder).free>=a['bytes']+BLOCK,'insufficient cache disk space')
    with tempfile.TemporaryDirectory(prefix='download_',dir=folder) as temp:
        p=Path(temp)/a['name']; download(a,Path(temp)); req(p.is_file() and sha_file(p)==(a['bytes'],a['sha256']),'downloaded asset hash/size mismatch '+a['name']); os.replace(p,dest)
    r={'identity':identity,'retrieved_utc':now()}; put(receipt,r); return {**r,'mode':'fresh_remote'}

def gh_download(a,temp): cmd('gh','release','download',a['tag'],'--repo',REPO,'--pattern',a['name'],'--dir',temp)

def verify_assets(bare,scope,inventory_,cache,out):
    assets=inventory_['assets']; live=release_metadata(assets); refs={}; base=scope['base_commit']; results=[]; errors=[]
    for a in assets:
        try:
            for r in a['references']:
                k=r['path']; refs.setdefault(k,git_bytes(bare,base,k,r['blob']) if k not in refs else refs[k])
            req(any(manifest_match(refs[r['path']],r['path'],a) for r in a['references']),'no matching versioned asset reference '+a['name'])
            result=retrieve_asset(cache,a,gh_download); results.append(result)
            print('B01_ASSET',len(results),'/',len(assets),result['mode'],a['name'],flush=True)
        except Exception as e:
            errors.append({'asset_id':a['asset_id'],'name':a['name'],'error':str(e)}); print('B01_ASSET_FAIL',a['name'],str(e)[:200],flush=True)
            break
        finally: put(out/'asset_audit.json',{'status':'PARTIAL','live_metadata_assets':live,'verified':results,'errors':errors})
    req(not errors and len(results)==len(assets),'B01 retrieval incomplete; verified receipts retained')
    put(out/'asset_audit.json',{'status':'PASS','live_metadata_assets':live,'verified':results,'bytes':sum(x['identity']['bytes'] for x in results),'modes':dict(Counter(x['mode'] for x in results)),'errors':[]})
    print('B01_RELEASES_PASS',len(results),inventory_['total_bytes'],flush=True)

PRIOR_EVIDENCE_SHA = '4f0376269fcadce75878e2c42ffae9600f52c4d2f3e6d0a713582fb18ec6d1a9'
INITIALIZER_BLOB = 'cf101b04cfc0d400fb500d1ded709da22030ec4b'


def resume_b01(cache,scope,assets,prior,out):
    # Resume ONLY the reviewed B01 execution. Do not fetch or rehash Release
    # payloads here: B01 proved their bytes, B03 must verify before consuming.
    req(sha_file(prior)[1]==PRIOR_EVIDENCE_SHA,'prior evidence ZIP pin mismatch')
    with zipfile.ZipFile(prior) as z:
        req(z.testzip() is None and sorted(z.namelist())==['asset_audit.json','capacity.json','git_audit.json','summary.json'],'prior evidence shape')
        summary=json.loads(z.read('summary.json')); ga=json.loads(z.read('git_audit.json')); aa=json.loads(z.read('asset_audit.json'))
    req(summary['inventory_commit']==INVENTORY_REF and summary['gates']['git']=='PASS' and summary['gates']['releases']=='PASS','prior B01 status')
    ex=scope['extra_git_archive']; base=scope['base_commit']
    req(ga['status']=='PASS' and ga['base_commit']==base and ga['extra_commit']==ex['commit'] and ga['cif_archive_sha256']==ex['archive_sha256'],'prior Git identity')
    req(len(ga['files'])==1980 and sum(x['bytes'] for x in ga['files'])==817135457 and not any(x['lfs_pointer'] for x in ga['files']),'prior Git census')
    fields=('tag','asset_id','name','bytes','sha256')
    expected={a['asset_id']:{k:a[k] for k in fields} for a in assets['assets']}
    received={r['identity']['asset_id']:r for r in aa['verified']}
    req(aa['status']=='PASS' and aa['errors']==[] and aa['bytes']==assets['total_bytes'] and len(aa['verified'])==len(received)==len(expected)==129,'prior asset census')
    req({i:r['identity'] for i,r in received.items()}==expected,'prior asset identity mismatch')
    req(read(cache/'cache_identity.json')=={'repository':REPO,'base_commit':base,'inventory_commit':INVENTORY_REF},'cache identity mismatch')
    bare=cache/'git_objects'
    for label,commit,tree in [('base',base,scope['base_tree']),('archive',ex['commit'],ex['tree'])]:
        req(oid(bare,'refs/wds/'+label)==commit and oid(bare,commit+'^{tree}')==tree,'cached Git identity mismatch '+label)
    cif=cache/ex['archive_filename']; req(cif.is_file() and cif.stat().st_size==ex['archive_bytes'],'CIF cache absent or size changed')
    for i,a in expected.items():
        dest=cache/'releases'/a['tag']/a['name']; receipt=dest.with_name(dest.name+'.receipt.json')
        req(dest.is_file() and dest.stat().st_size==a['bytes'] and receipt.is_file(),'cached asset absent or size changed '+a['name'])
        r=read(receipt); req(r=={'identity':a,'retrieved_utc':received[i]['retrieved_utc']},'cache receipt mismatch '+a['name'])
    put(out/'prior_b01_receipt.json',{'status':'PASS','prior_evidence_sha256':PRIOR_EVIDENCE_SHA,'prior_git_files':1980,'prior_release_assets':129,'prior_release_bytes':aa['bytes'],'cache_receipts_and_sizes_checked':129,'release_payloads_rehashed_this_run':False,'release_downloads_this_run':0,'cached_git_refs_checked':True,'scope':'B01 historical verified retrieval, B02 resume only; rehash payloads before B03 consumption'})
    print('B01_PRIOR_EVIDENCE_PASS 1980 Git files, 129 assets; no repeat download',flush=True)
    return bare


def reconcile_objects(objects,proof,tables_direct,views_direct):
    tables={x['name'] for x in objects if x['type'].strip()=='U'}
    views={x['name'] for x in objects if x['type'].strip()=='V'}
    req(tables and views,'empty table/view census')
    req(tables=={x['name'] for x in objects if x['type_desc'].strip()=='USER_TABLE'},'table type/type_desc mismatch')
    req(views=={x['name'] for x in objects if x['type_desc'].strip()=='VIEW'},'view type/type_desc mismatch')
    req(tables==set(tables_direct) and views==set(views_direct),'sys.tables/sys.views mismatch')
    req(tables=={x['name'] for x in proof['objects'] if x['type'].strip()=='USER_TABLE'} and views=={x['name'] for x in proof['objects'] if x['type'].strip()=='VIEW'},'initializer vs fresh connection census mismatch')
    return tables,sorted(views)


def metadata_self_test():
    t={'name':'data_sources','type':'U ','type_desc':'USER_TABLE'}; v={'name':'v_example','type':'V ','type_desc':'VIEW'}; f={'name':'known_at','type':'IF','type_desc':'SQL_INLINE_TABLE_VALUED_FUNCTION'}
    proof={'objects':[{'name':'data_sources','type':'USER_TABLE'},{'name':'v_example','type':'VIEW'}]}
    for pad in (True,False):
        rows=[dict(x,type=x['type'] if pad else x['type'].strip()) for x in (t,v,f)]
        req(reconcile_objects(rows,proof,['data_sources'],['v_example'])==({'data_sources'},['v_example']),'metadata fixture')
    negatives=[([],proof,[],[]),([dict(t,type_desc='VIEW'),v],proof,['data_sources'],['v_example']),([t,v],proof,['other'],['v_example']),([t,v],{'objects':[]},['data_sources'],['v_example'])]
    for args in negatives:
        try: reconcile_objects(*args)
        except ValueError: pass
        else: raise AssertionError('metadata negative accepted')
    print('B02_METADATA_SELF_TEST_PASS 2 positive, 4 negative',flush=True)


def schema_gate(bare,scope,out,initializer_raw):
    metadata_self_test()
    import pyodbc
    req('ODBC Driver 18 for SQL Server' in pyodbc.drivers(),'ODBC Driver 18 missing')
    req(cmd('docker','info','--format','{{.OSType}}').decode().strip()=='linux','Linux Docker required')
    image='mcr.microsoft.com/mssql/server:2022-latest'; image_id=cmd('docker','image','inspect',image,'--format','{{.Id}}').decode().strip()
    base=scope['base_commit']; m=types.ModuleType('wds_frozen_initializer'); m.__file__='initialize_schema.py'
    req(blob_id(initializer_raw)==INITIALIZER_BLOB,'corrected initializer blob mismatch')
    exec(compile(initializer_raw,m.__file__,'exec'),m.__dict__)
    commit,entries=m.plan(bare,base); req(commit==base and [(i['path'],i['blob']) for i,_ in entries]==[(i['path'],i['blob']) for i in scope['canonical_migrations']],'full migration plan mismatch')
    req(sum(len(b) for _,b in entries)==116,'frozen SQL batch census')
    put(out/'schema_plan.json',{'commit':commit,'initializer_blob':INITIALIZER_BLOB,'migrations':[i for i,_ in entries],'batch_count':sum(len(b) for _,b in entries)})
    print('B02_DDL_PLAN_PASS',len(entries),sum(len(b) for _,b in entries),flush=True)
    name='wds-integrated-schema-'+secrets.token_hex(6); db='WDS_build_'+secrets.token_hex(8); pwd='Wds!A9'+secrets.token_urlsafe(24); env=os.environ.copy(); env['MSSQL_SA_PASSWORD']=pwd; conn=None; started=False
    try:
        cmd('docker','run','--rm','-d','--name',name,'-p','127.0.0.1::1433','-e','ACCEPT_EULA=Y','-e','MSSQL_PID=Developer','-e','MSSQL_SA_PASSWORD',image,env=env); started=True
        port=cmd('docker','port',name,'1433/tcp').decode().splitlines()[0].rsplit(':',1)[1]
        def cs(d): return f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};DATABASE={d};UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes'
        for i in range(90):
            try: conn=pyodbc.connect(cs('master'),timeout=4,autocommit=True); break
            except pyodbc.Error:
                if i%10==0: print('B02_SQL_READINESS',i,flush=True)
                time.sleep(2)
        req(conn is not None,'SQL readiness timeout'); major,version,edition=conn.cursor().execute("SELECT CONVERT(int,SERVERPROPERTY('ProductMajorVersion')),CONVERT(nvarchar(128),SERVERPROPERTY('ProductVersion')),CONVERT(nvarchar(128),SERVERPROPERTY('Edition'))").fetchone(); req(major==16 and 'Developer' in edition,'SQL Server 2022 Developer required'); conn.close(); conn=None
        proof=m.apply(entries,db,cs('master')); conn=pyodbc.connect(cs(db),autocommit=True,timeout=10); cur=conn.cursor()
        def query(sql):
            c=cur.execute(sql); keys=[x[0] for x in c.description]; return [dict(zip(keys,r)) for r in c.fetchall()]
        objects=query("SELECT name,type,type_desc FROM sys.objects WHERE schema_id=SCHEMA_ID('wds') AND type IN ('U','V','FN','IF','TF','P') ORDER BY name")
        database_actual=cur.execute('SELECT DB_NAME()').fetchone()[0]
        tables_direct=[x['name'] for x in query("SELECT name FROM sys.tables WHERE schema_id=SCHEMA_ID('wds') ORDER BY name")]
        views_direct=[x['name'] for x in query("SELECT name FROM sys.views WHERE schema_id=SCHEMA_ID('wds') ORDER BY name")]
        probe=query("SELECT CAST('U' AS char(2)) AS table_code, CAST('V' AS char(2)) AS view_code")
        put(out/'schema_metadata_raw.json',{'database_expected':db,'database_actual':database_actual,'initializer':proof,'objects':objects,'tables_direct':tables_direct,'views_direct':views_direct,'char_probe':probe})
        req(database_actual==db,'unexpected database connection')
        tables,views=reconcile_objects(objects,proof,tables_direct,views_direct)
        print('B02_METADATA_CENSUS_PASS',len(tables),'tables',len(views),'views',flush=True)
        catalog=list(csv.DictReader(io.StringIO(git_bytes(bare,base,scope['catalog']['path'],scope['catalog']['blob']).decode('utf-8-sig')))); required={t.strip().removeprefix('wds.') for r in catalog if r['design_status']=='ddl_defined' for t in r['sql_target'].split('+')}; req(required<=tables,'missing catalog targets '+str(sorted(required-tables)))
        def ident(s): req(re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*',s),'unexpected SQL identifier'); return '[wds].['+s+']'
        counts={t:cur.execute('SELECT COUNT_BIG(*) FROM '+ident(t)).fetchone()[0] for t in sorted(tables)}
        for v in views: cur.execute('SELECT TOP (0) * FROM '+ident(v)); cur.fetchall()
        checks=query("SELECT OBJECT_NAME(parent_object_id) AS table_name,name,is_disabled,is_not_trusted,definition FROM sys.check_constraints WHERE OBJECT_SCHEMA_NAME(parent_object_id)='wds' ORDER BY table_name,name")
        fks=query("SELECT OBJECT_NAME(parent_object_id) AS table_name,name,OBJECT_NAME(referenced_object_id) AS referenced_table,is_disabled,is_not_trusted FROM sys.foreign_keys WHERE OBJECT_SCHEMA_NAME(parent_object_id)='wds' ORDER BY table_name,name")
        req(all(not x['is_disabled'] and not x['is_not_trusted'] for x in checks+fks),'untrusted/disabled constraints')
        columns=query("SELECT o.name AS object_name,c.column_id,c.name,t.name AS type_name,c.max_length,c.precision,c.scale,c.is_nullable,c.is_identity,c.is_computed,c.collation_name FROM sys.columns c JOIN sys.objects o ON o.object_id=c.object_id JOIN sys.types t ON t.user_type_id=c.user_type_id WHERE o.schema_id=SCHEMA_ID('wds') AND o.type IN ('U','V') ORDER BY o.name,c.column_id")
        keys=query("SELECT OBJECT_NAME(i.object_id) AS table_name,i.name,i.is_unique,i.is_primary_key,i.is_unique_constraint,i.is_disabled,i.filter_definition,c.name AS column_name,ic.key_ordinal,ic.is_included_column FROM sys.indexes i JOIN sys.index_columns ic ON i.object_id=ic.object_id AND i.index_id=ic.index_id JOIN sys.columns c ON c.object_id=ic.object_id AND c.column_id=ic.column_id WHERE OBJECT_SCHEMA_NAME(i.object_id)='wds' ORDER BY table_name,i.name,ic.index_column_id")
        fk_columns=query("SELECT OBJECT_NAME(f.parent_object_id) AS table_name,OBJECT_NAME(f.constraint_object_id) AS constraint_name,f.constraint_column_id,COL_NAME(f.parent_object_id,f.parent_column_id) AS parent_column,OBJECT_NAME(f.referenced_object_id) AS referenced_table,COL_NAME(f.referenced_object_id,f.referenced_column_id) AS referenced_column FROM sys.foreign_key_columns f WHERE OBJECT_SCHEMA_NAME(f.parent_object_id)='wds' ORDER BY table_name,constraint_name,f.constraint_column_id")
        modules=query("SELECT o.name,o.type,m.definition FROM sys.sql_modules m JOIN sys.objects o ON o.object_id=m.object_id WHERE o.schema_id=SCHEMA_ID('wds') ORDER BY o.name")
        seeds=query('SELECT source_id,category,dataset_slug,official_url FROM wds.data_sources ORDER BY source_id'); lookup={r['source_id']:r for r in catalog}; req(all(x['source_id'] in lookup and (x['category'],x['dataset_slug'])==(lookup[x['source_id']]['category'],lookup[x['source_id']]['dataset_slug']) for x in seeds),'seed registry mismatch')
        disk=cmd('docker','exec',name,'df','-Pk','/var/opt/mssql').decode('utf-8','replace')
        put(out/'schema_evidence.json',{'status':'PASS','scope':'schema only, no source facts loaded by runner','commit':commit,'server_version':version,'edition':edition,'docker_image_id':image_id,'initializer':proof,'objects':objects,'columns':columns,'keys':keys,'foreign_keys':fks,'foreign_key_columns':fk_columns,'checks':checks,'modules':modules,'table_counts_after_migrations':counts,'views_bound':views,'catalog_targets':sorted(required),'source_seeds':seeds,'docker_filesystem_df':disk})
        print('B02_SCHEMA_PASS',len(tables),'tables',len(views),'views',len(checks),'CHECK',len(fks),'FK',flush=True)
    except Exception as e: raise RuntimeError(str(e).replace(pwd,'[REDACTED]')) from None
    finally:
        if conn: conn.close()
        if started:
            r=subprocess.run(['docker','rm','-f',name],capture_output=True); names=cmd('docker','ps','-a','--filter','name='+name,'--format','{{.Names}}').decode().splitlines(); req(name not in names,'disposable container cleanup failed')
            put(out/'schema_cleanup.json',{'container':name,'removed':True,'remove_return_code':r.returncode})

def self_test():
    with tempfile.TemporaryDirectory() as d:
        root=Path(d); r=root/'repo'; cmd('git','init',r); git(r,'config','core.autocrlf','false'); git(r,'config','commit.gpgsign','false'); (root/'empty_attributes').write_bytes(b''); git(r,'config','core.attributesFile',root/'empty_attributes'); git(r,'config','user.name','WDS fixture'); git(r,'config','user.email','fixture@example.invalid'); b=b'abc\r\n\x00\xff'; (r/'raw.bin').write_bytes(b); (r/'a.txt').write_bytes(b'alpha\n'); git(r,'add','.'); git(r,'commit','-m','fixture'); c=oid(r,'HEAD'); tree=oid(r,c+'^{tree}')
        bare=root/'bare'; cmd('git','init','--bare',bare); req(fetch_ref(bare,str(r),c,tree,'fixture')=='fresh_remote','fresh Git fixture'); req(fetch_ref(bare,str(r),c,tree,'fixture')=='verified_cache','resume Git fixture'); rows=audit_blobs(bare,tree_entries(bare,c)); req(len(rows)==2 and next(x for x in rows if x['path']=='raw.bin')['sha256']==hashlib.sha256(b).hexdigest(),'binary Git fixture')
        a={'tag':'fixture','asset_id':1,'name':'file.bin','bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}; req(manifest_match(jb({'assets':[a]}),'m.json',a),'manifest fixture'); req(not manifest_match(jb({'assets':[{**a,'bytes':99}]}),'m.json',a),'bad manifest fixture'); hits=[]
        def dl(a,t): hits.append(1); (t/a['name']).write_bytes(b)
        cache=root/'cache'; req(retrieve_asset(cache,a,dl)['mode']=='fresh_remote','fresh asset fixture'); req(retrieve_asset(cache,a,dl)['mode']=='verified_cache' and len(hits)==1,'resume asset fixture'); (cache/'releases'/'fixture'/'file.bin').write_bytes(b'bad'); req(retrieve_asset(cache,a,dl)['mode']=='fresh_remote' and len(hits)==2,'corrupt cache fixture')
        try: retrieve_asset(cache,{**a,'name':'wrong.bin'},lambda a,t:(t/a['name']).write_bytes(b'wrong'))
        except ValueError: pass
        else: raise AssertionError('bad download accepted')
        # Exercise the production Git/reassembly path against a local remote with
        # an unrelated archive root, binary parts and exact subtree census.
        (r/'data').mkdir(); (r/'data'/'sample.bin').write_bytes(b); git(r,'add','.'); git(r,'commit','-m','base tree'); base=oid(r,'HEAD'); base_tree=oid(r,base+'^{tree}'); data_tree=oid(r,base+':data')
        zbuf=io.BytesIO()
        with zipfile.ZipFile(zbuf,'w') as z: z.writestr('sample.bin',b)
        zbytes=zbuf.getvalue(); step=(len(zbytes)+6)//7; parts=[]
        git(r,'checkout','--orphan','archive-fixture'); git(r,'rm','-rf','.')
        for i in range(7):
            v=zbytes[i*step:(i+1)*step]; name=f'part-{i+1:03}.bin'; (r/name).write_bytes(v); parts.append({'name':name,'bytes':len(v),'sha256':hashlib.sha256(v).hexdigest(),'git_blob':blob_id(v)})
        (r/'manifest.json').write_bytes(jb({'parts':parts})); git(r,'add','.'); git(r,'commit','-m','archive tree'); ac=oid(r,'HEAD')
        ex={'commit':ac,'tree':oid(r,ac+'^{tree}'),'manifest_git_blob':oid(r,ac+':manifest.json'),'parts':parts,'archive_filename':'fixture.zip','archive_bytes':len(zbytes),'archive_sha256':hashlib.sha256(zbytes).hexdigest()}
        scope={'base_commit':base,'base_tree':base_tree,'extra_git_archive':ex,'trees':[{'path':'data','tree':data_tree,'files':1,'bytes':len(b)}],'canonical_migrations':[],'catalog':{'path':'a.txt','blob':oid(r,base+':a.txt')}}
        ccache=root/'full_cache'; ccache.mkdir(); out=root/'proof'; out.mkdir(); verify_git(ccache,scope,out,remote=str(r)); req((ccache/'fixture.zip').read_bytes()==zbytes,'full reassembly fixture'); verify_git(ccache,scope,out,remote=str(r)); req(read(out/'git_audit.json')['modes']=={'base':'verified_cache','archive':'verified_cache'},'full resume fixture')
    print('B01_B02_SELF_TEST_PASS',flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--repo',type=Path); p.add_argument('--cache',type=Path); p.add_argument('--out',type=Path); p.add_argument('--self-test',action='store_true'); p.add_argument('--prior-evidence',type=Path,help='Resume B02 from exact reviewed B01 evidence'); q=p.parse_args()
    if q.self_test: self_test(); metadata_self_test(); return
    req(q.repo and q.cache and q.out and not q.out.exists(),'repo, dedicated cache and fresh out required'); q.out.mkdir(parents=True); status={}
    try:
        scope,assets=inventory(q.repo)
        initializer_raw=git(q.repo,'cat-file','blob',INITIALIZER_BLOB)
        req(blob_id(initializer_raw)==INITIALIZER_BLOB,'corrected initializer unavailable or corrupt')
        if q.prior_evidence:
            bare=resume_b01(q.cache,scope,assets,q.prior_evidence,q.out)
            status['git']='PASS'; status['releases']='PASS'
            try:
                schema_gate(bare,scope,q.out,initializer_raw); status['schema']='PASS'
            except Exception as e:
                status['schema']={'status':'FAIL','error':str(e)}; print('GATE_FAIL schema',str(e),flush=True)
        else:
            self_test(); init_cache(q.cache,scope)
            have=sum(a['bytes'] for a in assets['assets'] if (q.cache/'releases'/a['tag']/a['name']).is_file() and (q.cache/'releases'/a['tag']/a['name']).stat().st_size==a['bytes'] and (q.cache/'releases'/a['tag']/(a['name']+'.receipt.json')).is_file())
            reserve=assets['total_bytes']-have+2*scope['extra_git_archive']['archive_bytes']+sum(t['bytes'] for t in scope['trees'])+1024**3
            free=shutil.disk_usage(q.cache).free; put(q.out/'capacity.json',{'cache_free_bytes':free,'release_bytes':assets['total_bytes'],'size_matching_receipted_cache_bytes':have,'conservative_cache_reserve_bytes':reserve,'not_a_database_capacity_estimate':True}); req(free>=reserve,'insufficient free disk for frozen retrieval cache')
            bare=verify_git(q.cache,scope,q.out); status['git']='PASS'
            with ThreadPoolExecutor(max_workers=2) as pool:
                futures={'releases':pool.submit(verify_assets,bare,scope,assets,q.cache,q.out),'schema':pool.submit(schema_gate,bare,scope,q.out,initializer_raw)}
                for name,f in futures.items():
                    try: f.result(); status[name]='PASS'
                    except Exception as e: status[name]={'status':'FAIL','error':str(e)}; print('GATE_FAIL',name,str(e),flush=True)
    except Exception as e: status['preflight']={'status':'FAIL','error':str(e)}; print('PREFLIGHT_FAIL',str(e),flush=True)
    passed=all(status.get(k)=='PASS' for k in ('git','releases','schema')); put(q.out/'summary.json',{'status':'PASS' if passed else 'PARTIAL','scope':'B01 byte retrieval and B02 schema only; B03/B04 full replay and loading not performed','inventory_commit':INVENTORY_REF,'gates':status,'finished_utc':now()})
    zpath=q.out/'WDS_B01_B02_EVIDENCE.zip'
    with zipfile.ZipFile(zpath,'x',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(q.out.glob('*.json')): z.write(f,f.name)
        if q.prior_evidence and status.get('git')=='PASS' and status.get('releases')=='PASS':
            z.write(q.prior_evidence,'prior_B01_EVIDENCE.zip')
    with zipfile.ZipFile(zpath) as z: req(z.testzip() is None,'evidence ZIP CRC')
    print('B01_B02_EVIDENCE',zpath,sha_file(zpath)[1],flush=True); print('B01_B02_PASS' if passed else 'B01_B02_PARTIAL',flush=True)
    if not passed: sys.exit(2)

if __name__=='__main__': main()
