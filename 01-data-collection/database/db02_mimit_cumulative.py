#!/usr/bin/env python3
"""DB01/DB02: reconcile the frozen source handoff and load ALL 47 historical MIMIT pairs.
Existing B03E2 instance only. No deletion of source data, database, or previous evidence.
Default is read-only planning; --apply authorizes a guarded, resumable cumulative load.
"""
from __future__ import annotations
import argparse, concurrent.futures, datetime as dt, hashlib, json, os, re, shutil, subprocess, sys, time, types, zipfile, zlib
from pathlib import Path

REF = 'e85cda202976db76ccf9fabd025a7d8edf4eac9d'
DB = '01-data-collection/database/'
GAP = '01-data-collection/gap-audit/'
ROUTES = {
    'PHASE1_GLOBAL_HANDOFF_INDEX_20261208.json':'f78b6b303c07bccf396e42f0ac4efadbc359254a',
    'M4_C1_C3_EXACT_LOAD_ROUTES_20261208.json':'2d0b381b2c911bda4b0662dc647f527b687515f3',
    'M4_C2_EXACT_LOAD_ROUTES_20261208.json':'098228173d4d0f93471c20c6665d92e65904cd8f',
    'M4_C5_EXACT_LOAD_ROUTES_20261208.json':'eefad69a450f8e0db4f48dacab84a7b6e1eb12dd',
    'CAT4_REMOTE_STAGE_MANIFEST_20261208.json':'448d19bfcbc5acde8775b4ef822dac802a5ca10c',
    'M4_MIMIT_REPLAY_PINS_20261208.json':'943a967cd96633b6758314723d1f932447ed92c2',
}
F1REF = '23fed00c74ba057ba1fcf7178bd1cef382204c58'
F1BLOB = 'ec7c6c6580ddfbd1bb1d909e21ba4edfbfacf7cf'
E2REF = '9178f01bf55142bf3ba3a0c9e8d32b54d54d3c26'
E2BLOB = 'af988209284764897f38b6e77f700db4cb5705f0'
PRICE = 'FUEL_MARKET__MIMIT_STATION_PRICES'
REG = 'FUEL_MARKET__MIMIT_STATION_REGISTRY'
IDS = (PRICE,REG)
PT = 'station_fuel_prices'
RT = 'station_registry_snapshots'
FULL = {PT:385935154,RT:94609790}
GIB = 1024**3
FLOOR = 30*GIB
SQL_OPTIONS = 'SET XACT_ABORT ON; SET NOCOUNT OFF; SET ANSI_NULLS ON; SET ANSI_PADDING ON; SET ANSI_WARNINGS ON; SET ARITHABORT ON; SET CONCAT_NULL_YIELDS_NULL ON; SET QUOTED_IDENTIFIER ON; SET NUMERIC_ROUNDABORT OFF'
REPO = 'StefanoGarzoni/WDS-Fuel-Policy-Analysis'

def req(ok,msg):
    if not ok: raise ValueError(msg)
def read(p): return json.loads(Path(p).read_bytes())
def put(p,x):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    t=p.with_name(p.name+'.tmp')
    t.write_text(json.dumps(x,indent=2,sort_keys=True,ensure_ascii=False,default=str)+'\n',encoding='utf8')
    os.replace(t,p)
def sha(p):
    with open(p,'rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def blob(raw): return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
def git(repo,*args): return subprocess.check_output(['git','-C',str(repo),*args])
def pinned_bytes(repo,ref,path,expected):
    raw=git(repo,'cat-file','blob',ref+':'+path)
    req(blob(raw)==expected,'Git byte pin: '+path)
    return raw
def helper(repo,ref,name,pin):
    raw=pinned_bytes(repo,ref,DB+name,pin)
    m=types.ModuleType(name[:-3]);exec(compile(raw,name,'exec'),m.__dict__);return m
def git_tree(repo,ref):
    result={}
    for entry in git(repo,'ls-tree','-r','-z',ref).split(b'\0'):
        if not entry:continue
        meta,path=entry.split(b'\t',1);mode,kind,oid=meta.decode().split()
        if kind=='blob':result[path.decode()]=oid
    return result
def refs(obj):
    if isinstance(obj,dict):
        if isinstance(obj.get('path'),str) and obj['path'].startswith('01-data-collection/') and isinstance(obj.get('git_blob'),str):
            yield obj['path'],obj['git_blob']
        for v in obj.values():yield from refs(v)
    elif isinstance(obj,list):
        for v in obj:yield from refs(v)
def bounds(q):
    req(re.fullmatch(r'20[0-9]{2}Q[1-4]',q) is not None,'quarter identity')
    y=int(q[:4]);n=int(q[-1]);start=dt.date(y,3*n-2,1);end=dt.date(y+1,1,1) if n==4 else dt.date(y,3*n+1,1)
    return start.isoformat(),end.isoformat()
def validate_manifest(m):
    quarters=m['quarters'];expected=[f'{y}Q{n}' for y in range(2015,2027) for n in range(1,5) if (y,n)<=(2026,3)]
    req([q['quarter'] for q in quarters]==expected,'47 ordered quarters')
    for key,total in [('prices',FULL[PT]),('registry',FULL[RT])]:
        req(sum(q[key]['canonical_rows'] for q in quarters)==total,'full source rows '+key)
        for q in quarters:
            v=q[key];r=v['raw']
            req(v['original_rows']==v['canonical_rows']+v['quarantine']+v['duplicates'],'source conservation '+q['quarter'])
            req(re.fullmatch(r'[0-9a-f]{64}',r['sha256']) and re.fullmatch(r'[0-9a-f]{64}',v['normalized_sha256']) and r['bytes']>0,'raw/normalized identity')
            req(Path(r['name']).name==r['name'] and re.fullmatch(r'mimit-archivi-\d{4}',r['tag']),'safe asset path')
    raw=[q[k]['raw'] for q in quarters for k in ('prices','registry')]
    req(len({r['asset_id'] for r in raw})==94 and len({r['sha256'] for r in raw})==94 and sum(r['bytes'] for r in raw)==7455296144,'94 originals')
    return quarters
def validate_handoff(repo):
    tree=git_tree(repo,REF);docs={n:json.loads(pinned_bytes(repo,REF,GAP+n,p)) for n,p in ROUTES.items()}
    checks=[pair for d in docs.values() for pair in refs(d)]
    req(len(checks)==1392 and len({p for p,h in checks})==1025,'handoff reference census')
    req(all(tree.get(p)==h for p,h in checks),'handoff path/blob mismatch')
    m=docs[next(iter(ROUTES))];mig=m['ordered_migrations']
    numbered=sorted(p for p in tree if re.fullmatch(DB+r'schema/\d{3}_.+\.sql',p))
    req(len(mig)==len(numbered)==81,'81 migrations')
    for i,(p,r) in enumerate(zip(numbered,mig),1):
        req(p==r['path'] and int(Path(p).name[:3])==i and tree[p]==r['git_blob'],'migration '+p)
    # Only the small migration blobs need byte-size reads; no full-tree blob hydration.
    for r in mig:
        req(int(git(repo,'cat-file','-s',r['git_blob']).decode().strip())==r['bytes'],'migration object size '+r['path'])
    frozen=json.loads(git(repo,'cat-file','blob',REF+':'+DB+'build_scope_20261203.json'))['canonical_migrations']
    req(len(frozen)==67 and all((x['path'],x['blob'],x['bytes'])==(y['path'],y['git_blob'],y['bytes']) for x,y in zip(frozen,mig)) and mig[67]['git_blob']=='e15048d3bb31e78f6bb48e2649d027115be833db','B03E2 migration prefix changed')
    req(m['status']=='GLOBAL_SOURCE_HANDOFF_ACCEPTANCE_PASS' and sum(x['status']=='S09_ACTIVE' for x in m['datasets'])==42 and len(m['assets'])==151 and m['counts']['tables']==95,'final scope')
    quarters=validate_manifest(docs['M4_MIMIT_REPLAY_PINS_20261208.json'])
    assets={x['asset_id']:x for x in m['assets']}
    for q in quarters:
        for key in ('prices','registry'):
            r=q[key]['raw'];x=assets[r['asset_id']]
            req(all(x[k]==r[k] for k in ('name','tag','bytes','sha256')) and x['role']=='BLOCK_REQUIRED_INPUT','global asset binding')
    return quarters,{'status':'PASS_STATIC','source_commit':REF,'route_blobs':ROUTES,'path_blob_references':len(checks),'distinct_paths':1025,'datasets':42,'migrations':81,'prior_migrations_identical':68,'table_definitions':95,'assets':151,'mimit_totals':docs['M4_MIMIT_REPLAY_PINS_20261208.json']['totals'],'limits':['Git identity verification, not new SQL or fresh download of every asset','69-81 migrations reserved for subsequent category integration']}
def backing_disks(explicit):
    # Physical VHDX location matters: Docker's virtual df alone is not host capacity.
    if explicit:
        p=explicit.resolve();req(p.exists(),'explicit Docker storage path absent')
        return [p.parent if p.is_file() else p],{'method':'owner-specified backing path','paths':[str(p)]}
    if os.name!='nt':
        return [Path('/var/lib/docker') if Path('/var/lib/docker').is_dir() else Path('/')],{'method':'native Linux default path; custom data-root requires explicit override'}
    local=Path(os.environ['LOCALAPPDATA']);app=Path(os.environ['APPDATA'])
    roots=[local/'Docker'/'wsl']
    for name in ('settings-store.json','settings.json'):
        p=app/'Docker'/name
        if p.is_file():
            conf=read(p)
            for k in ('diskImageLocation','dataFolder'):
                v=conf.get(k)
                if isinstance(v,str) and v and Path(v).is_absolute():roots.append(Path(v))
    roots.append(Path(os.environ.get('PROGRAMDATA',r'C:\ProgramData'))/'DockerDesktop'/'vm-data')
    disks=set()
    for r in roots:
        if r.is_file() and r.suffix.lower()=='.vhdx':disks.add(r.resolve())
        elif r.is_dir():
            for pattern in ('*.vhdx','*/*.vhdx','*/*/*.vhdx'):
                disks.update(p.resolve() for p in r.glob(pattern) if p.is_file())
    req(disks,'Docker physical VHDX not located; specify --docker-disk-root after inspection')
    preferred={p for p in disks if p.name.lower() in ('docker_data.vhdx','dockerdesktop.vhdx')}
    selected=preferred or disks
    # Multiple physical drives: guard every candidate instead of guessing.
    roots=sorted({p.parent for p in selected},key=str)
    return roots,{'method':'Docker Desktop settings and bounded VHDX discovery','paths':[str(p) for p in sorted(selected,key=str)],'bytes':[p.stat().st_size for p in sorted(selected,key=str)]}
def capacity(a,cache,out,st,*,roots,minimum=FLOOR,docker=True):
    req(isinstance(roots,(list,tuple)) and bool(roots) and all(isinstance(p,Path) for p in roots),'physical backing path list required')
    paths=[cache,out,*roots];free={str(p):shutil.disk_usage(p).free for p in paths}
    virtual=None
    if docker:
        line=a.cmd('docker','exec',st['container_id'],'df','-Pk','/var/opt/mssql').decode().strip().splitlines()[-1].split()
        virtual=int(line[3])*1024
    req(min([*free.values()]+([virtual] if virtual is not None else []))>=minimum,'capacity guard bytes '+repr({'free':free,'docker':virtual,'minimum':minimum}))
    return {'physical_free':free,'docker_virtual_free':virtual,'minimum_bytes':minimum,'backing_free':min(shutil.disk_usage(p).free for p in roots)}
def cached_asset(cache,r):
    p=cache/'releases'/r['tag']/r['name']
    req(p.is_file() and p.stat().st_size==r['bytes'] and sha(p)==r['sha256'],'missing/changed B01 cache asset '+r['name'])
    identity={k:r[k] for k in ('tag','asset_id','name','bytes','sha256')}
    req(read(p.with_name(p.name+'.receipt.json'))['identity']==identity,'B01 receipt mismatch '+r['name'])
    return p
def verify_normalized(q,key,folder):
    x=q[key];isprice=key=='prices';stem='price' if isprice else 'registry'
    n=folder/(key+'.csv.gz');ledger=folder/(stem+'_exceptions.jsonl.gz');qa=read(folder/(stem+'_qa.json'))
    req(sha(n)==x['normalized_sha256'],'normalized gzip pin '+q['quarter']+' '+key)
    counts=qa['counts']
    if isprice:
        req(qa['original_archive_sha256']==x['raw']['sha256'] and qa['normalized_full_fuel_csv_sha256']==x['normalized_sha256'] and qa['source_exceptions_jsonl_gz_sha256']==x['exception_ledger_sha256']==sha(ledger),'price QA/ledger identity')
        values=(counts['original_source_rows'],counts['normalized_source_rows'],counts.get('source_rows_quarantined',0),counts.get('identical_duplicate_source_price_rows',0))
    else:
        req(qa['source_archive_sha256']==x['raw']['sha256'] and qa['normalized_csv_sha256']==x['normalized_sha256'] and qa['source_anomaly_ledger_sha256']==sha(ledger) and counts.get('recovered_rows',0)==x['reconstructed'],'registry QA/reconstruction identity')
        values=(counts['source_rows'],counts['normalized_rows'],counts.get('quarantined_rows',0),counts.get('duplicate_exact_rows',0))
    req(values==tuple(x[k] for k in ('original_rows','canonical_rows','quarantine','duplicates')),'original conservation '+q['quarter']+' '+key)
    return n,qa
def prepare(q,folder,root,p,a,cache,pilot):
    folder.mkdir(parents=True,exist_ok=True)
    paths={k:cached_asset(cache,q[k]['raw']) for k in ('prices','registry')}
    def norm(k):
        isprice=k=='prices';stem='price' if isprice else 'registry'
        names=(k+'.csv.gz',stem+'_qa.json',stem+'_exceptions.jsonl.gz')
        if all((folder/n).is_file() for n in names):
            return verify_normalized(q,k,folder)
        if q['quarter']=='2019Q1' and pilot and all((pilot/n).is_file() for n in names):
            verify_normalized(q,k,pilot)
            for n in names:shutil.copy2(pilot/n,folder/n)
        else:
            script=root/(p.P+'normalize_full_original_price_quarter.py' if isprice else p.R+'normalize_registry_quarter.py')
            cmd=[sys.executable,'-B',str(script),'--archive',str(paths[k]),'--expected-sha256',q[k]['raw']['sha256'],'--out-csv',str(folder/names[0]),'--qa',str(folder/names[1]),'--exceptions' if isprice else '--quarantine',str(folder/names[2])]
            subprocess.run(cmd,check=True)
        return verify_normalized(q,k,folder)
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        futures={k:pool.submit(norm,k) for k in paths}
        result={k:f.result() for k,f in futures.items()}
    return result
def snapshots(c,wanted,write=None):
    rows={r[0]:tuple(r) for r in c.execute('SELECT source_id,category,dataset_slug,official_url FROM wds.data_sources WHERE source_id IN (?,?)',*IDS)}
    desired={PRICE:(PRICE,'fuel-market','mimit-station-prices','https://www.mimit.gov.it/it/open-data/elenco-dataset/carburanti-archivio-prezzi'),REG:(REG,'fuel-market','mimit-station-registry','https://www.mimit.gov.it/it/open-data/elenco-dataset/carburanti-prezzi-praticati-e-anagrafica-degli-impianti')}
    got={(r[0],r[1]):tuple(r) for r in c.execute('SELECT source_id,snapshot_sha256,raw_file_path,retrieved_at,published_at FROM wds.source_snapshots WHERE source_id IN (?,?)',*IDS)}
    req(all(desired.get(k)==v for k,v in rows.items()) and all(wanted.get(k)==v for k,v in got.items()),'historical source/snapshot identity mismatch')
    if write is not None:
        for k,r in desired.items():
            if k not in rows:c.execute('INSERT INTO wds.data_sources(source_id,category,dataset_slug,official_url) VALUES(?,?,?,?)',*r)
        for key in write:
            if key not in got:c.execute('INSERT INTO wds.source_snapshots(source_id,snapshot_sha256,raw_file_path,retrieved_at,published_at) VALUES(?,?,?,?,?)',*wanted[key])
        rows,got=snapshots(c,wanted)
        req(set(rows)==set(IDS) and set(write)<=set(got),'source snapshot insertion')
    return rows,got
def snapshot_plan(root,p,quarters):
    hist=read(root/p.P/'manifest/github_release_assets.json')['assets']
    lookup={(r['year'],r['quarter'],r['kind']):r for r in hist}
    out={}
    for q in quarters:
        y,n=int(q['quarter'][:4]),int(q['quarter'][-1])
        for k,sid,kind in [('prices',PRICE,'prezzi'),('registry',REG,'anagrafica')]:
            r=q[k]['raw'];x=lookup[y,n,kind]
            req((x['name'],x['release_tag'],x['sha256'],x['size_bytes'])==(r['name'],r['tag'],r['sha256'],r['bytes']),'snapshot original manifest binding')
            out[sid,r['sha256']]=(sid,r['sha256'],x['github_url'],None,None)
    req(len(out)==94,'snapshot plan');return out
def day_counts(c,table,sid,q,key):
    start,end=bounds(q['quarter']);expected=q[key]['raw']['sha256'];result={}
    for r in c.execute('SELECT snapshot_date,source_snapshot_sha256,COUNT_BIG(*) FROM wds.['+table+'] WHERE source_id=? AND snapshot_date>=? AND snapshot_date<? GROUP BY snapshot_date,source_snapshot_sha256',sid,start,end):
        d=r[0].isoformat();req(r[1]==expected and d not in result,'wrong original source SHA or duplicate day '+d);result[d]=int(r[2])
    return result
def day_plan(pc,rc,q):
    start,end=bounds(q['quarter']);days=sorted(set(pc)|set(rc))
    req(days and all(start<=d<end for d in days),'original date outside quarter')
    req(len(pc)==q['prices']['days'] and sum(pc.values())==q['prices']['canonical_rows'] and sum(rc.values())==q['registry']['canonical_rows'],'quarter source day census')
    return {d:(pc.get(d,0),rc.get(d,0)) for d in days}
def require_complete_or_empty(actual,expected,day):
    req(actual==(0,0) or actual==expected,'partial/inconsistent committed day '+day)
    return actual==expected
def insert_fast(cur,sql,rows,batch):
    if not rows:return
    cur.fast_executemany=True
    try:
        for i in range(0,len(rows),batch):cur.executemany(sql,rows[i:i+batch])
    finally:cur.fast_executemany=False
def price_key(r):
    return r[4],hashlib.sha256(r[5].encode('utf-16le')).digest(),r[9]
def join_day(c,day,pn,matched):
    row=c.execute('SELECT COUNT_BIG(*),COALESCE(SUM(CONVERT(bigint,has_same_day_registry)),0) FROM wds.v_station_prices_with_registry WHERE snapshot_date=?',day).fetchone()
    req(tuple(row)==(pn,matched),'same-day join '+day)
def verify_receipt(c,q,r,st):
    req(r['status']=='PASS' and r['quarter']==q['quarter'] and r['source_commit']==REF and r['instance_token']==st['token'] and r['pins']==q,'quarter receipt binding')
    req(r['first_exact']==r['second_exact']=={PT:q['prices']['canonical_rows'],RT:q['registry']['canonical_rows']} and r['second_inserted']==0,'quarter exact readback receipt')
    days=r['days'];pc={k:v['prices'] for k,v in days.items() if v['prices']};rc={k:v['registry'] for k,v in days.items() if v['registry']}
    req(day_plan(pc,rc,q)=={k:(v['prices'],v['registry']) for k,v in days.items()} and all(0<=v['matched']<=v['prices'] for v in days.values()),'receipt day conservation')
    req(day_counts(c,PT,PRICE,q,'prices')==pc and day_counts(c,RT,REG,q,'registry')==rc,'committed quarter SQL census changed')
    req(r['station_ids']==sorted(set(r['station_ids'])) and all(isinstance(v,int) and v>0 for v in r['station_ids']),'quarter station set')
    return r
def load_quarter(q,folder,p,a,f1,c,con,st,cache,out,roots,wanted,station_set,root,pilot,receipt):
    started=time.monotonic();qid=q['quarter']
    print('DB02_PREPARE',qid,flush=True)
    cap=capacity(a,cache,out,st,roots=roots,minimum=40*GIB)
    prepared=prepare(q,folder,root,p,a,cache,pilot)
    import normalize_full_original_price_quarter as pn
    import verify_original_price_sql_quarter_daily_bounded as pv
    import verify_real_price_sql_day as pd
    import load_registry_sqlserver as rv
    # Separate temporary spool: regenerate from verified gzip, never trust interrupted spool files.
    spool=folder/'spool'
    if spool.exists():shutil.rmtree(spool)
    (spool/'p').mkdir(parents=True);(spool/'r').mkdir()
    pp,pc,_=pv.source_spool(*prepared['prices'],spool/'p')
    rp,rc,ids=rv.spool(*prepared['registry'],spool/'r')
    plan=day_plan(pc,rc,q)
    req(len(rc)==prepared['registry'][1]['usable_source_days'],'registry usable day census')
    capacity(a,cache,out,st,roots=roots,minimum=35*GIB)
    pdays=day_counts(c,PT,PRICE,q,'prices');rdays=day_counts(c,RT,REG,q,'registry')
    req(set(pdays)|set(rdays)<=set(plan),'unexpected live original day')
    for day in plan:require_complete_or_empty((pdays.get(day,0),rdays.get(day,0)),plan[day],day)
    cur=con.cursor();cur.execute(SQL_OPTIONS)
    keys=[(PRICE,q['prices']['raw']['sha256']),(REG,q['registry']['raw']['sha256'])]
    snapshots(cur,wanted,keys);con.commit()
    rsql='INSERT INTO wds.station_registry_snapshots ('+','.join(rv.SQL_COLS)+') VALUES ('+','.join('?' for _ in rv.SQL_COLS)+')'
    psql='INSERT INTO wds.station_fuel_prices ('+','.join(pn.SQL_COLUMNS)+') VALUES ('+','.join('?' for _ in pn.SQL_COLUMNS)+')'
    first={PT:0,RT:0};second={PT:0,RT:0};added={PT:0,RT:0};days={}
    load_start=time.monotonic()
    for i,(day,(np,nr)) in enumerate(plan.items(),1):
        capacity(a,cache,out,st,roots=roots,minimum=FLOOR,docker=False)
        rrows=rv.expected_for_day(rp[day]) if day in rp else []
        prows=pv.load_day(pp[day]) if day in pp else {}
        req(len(rrows)==nr and len(prows)==np,'spool daily census')
        req(all(r[0]==REG and r[1]==q['registry']['raw']['sha256'] and r[3].isoformat()==day for r in rrows),'registry original row identity')
        req(all(r[0]==PRICE and r[1]==q['prices']['raw']['sha256'] and r[3].isoformat()==day for r in prows.values()),'price original row identity')
        rids={r[4] for r in rrows};missing=sorted(rids-station_set)
        existing=require_complete_or_empty((pdays.get(day,0),rdays.get(day,0)),(np,nr),day)
        matched=sum(r[4] in rids for r in prows.values())
        if existing:
            req(not missing,'existing registry station dimension absent')
        else:
            if missing:rv.insert_rows(cur,'INSERT INTO wds.stations(station_id) VALUES (?)',[(v,) for v in missing])
            rv.insert_rows(cur,rsql,rrows)
            insert_fast(cur,psql,sorted(prows.values(),key=price_key),1200)
        first[RT]+=rv.check_day(cur,day,rrows);first[PT]+=pd.compare(cur,day,prows)
        join_day(cur,day,np,matched);con.commit();station_set.update(missing)
        # Second, committed readback is the guarded zero-insert path.
        second[RT]+=rv.check_day(cur,day,rrows);second[PT]+=pd.compare(cur,day,prows)
        join_day(cur,day,np,matched);con.commit()
        if not existing:added[PT]+=np;added[RT]+=nr
        days[day]={'prices':np,'registry':nr,'matched':matched,'inserted_this_run':not existing}
        if i%5==0 or i==len(plan):
            c.execute('CHECKPOINT')
            cap=capacity(a,cache,out,st,roots=roots)
            print('DB02_LOAD',qid,i,len(plan),first,added,'rows_per_second_including_verification',round(sum(first.values())/max(1,time.monotonic()-load_start)),flush=True)
            put(out/'progress.json',{'quarter':qid,'day':day,'verified_twice':dict(second),'inserted_this_run':dict(added),'capacity':cap})
    req(first==second=={PT:q['prices']['canonical_rows'],RT:q['registry']['canonical_rows']},'exact quarter verification')
    req(day_counts(c,PT,PRICE,q,'prices')==dict(pc) and day_counts(c,RT,REG,q,'registry')==dict(rc),'quarter SQL census')
    req(ids<=station_set,'registry station union')
    # Preserve QA and all exceptional source records in durable evidence; large normalizations/spool reproducible.
    small=receipt.parent/qid;small.mkdir(exist_ok=True)
    artifacts={}
    for name in ('price_qa.json','registry_qa.json','price_exceptions.jsonl.gz','registry_exceptions.jsonl.gz'):
        shutil.copy2(folder/name,small/name);artifacts[name]={'bytes':(small/name).stat().st_size,'sha256':sha(small/name)}
    r={'status':'PASS','quarter':qid,'source_commit':REF,'instance_token':st['token'],'pins':q,'first_exact':first,'second_exact':second,'second_inserted':0,'inserted_this_run':added,'days':days,'station_ids':sorted(ids),'unmatched':sum(v['prices']-v['matched'] for v in days.values()),'source_evidence':artifacts,'seconds':round(time.monotonic()-started,2),'load_verify_seconds':round(time.monotonic()-load_start,2)}
    verify_receipt(c,q,r,st)
    check_receipt_files(receipt,r)
    put(receipt,r)
    shutil.rmtree(folder)
    return r
def check_receipt_files(receipt,r):
    folder=receipt.parent/r['quarter']
    for n,x in r['source_evidence'].items():
        req(n in ('price_qa.json','registry_qa.json','price_exceptions.jsonl.gz','registry_exceptions.jsonl.gz'),'unexpected receipt artifact')
        p=folder/n;req(p.is_file() and p.stat().st_size==x['bytes'] and sha(p)==x['sha256'],'completed quarter evidence changed')
    req(len(r['source_evidence'])==4,'completed quarter source evidence')
def projection(p,c,baseline,totals,cap,f0):
    fp=p.footprint(c);out={}
    for t in (PT,RT):
        # On resume, SQL may already contain later completed or partial quarters.
        # Use the actual index census, not the prefix of receipts seen this run.
        done=fp[t]['rows']-baseline['footprint'][t]['rows']
        req(totals[t]<=done<=FULL[t],'projection historical row census')
        delta=max(0,fp[t]['reserved_bytes']-baseline['footprint'][t]['reserved_bytes'])
        pilot=f0['projection.json']['tables'][t]['page_bytes_per_row']
        measured=delta/max(1,done)
        rate=max(pilot,measured)
        out[t]={'loaded_rows':done,'receipts_verified_rows':totals[t],'remaining_rows':FULL[t]-done,'measured_increment_bytes':delta,'measured_bytes_per_row':measured,'pilot_bytes_per_row':pilot,'estimated_remaining_bytes':round(rate*(FULL[t]-done))}
    remaining=sum(v['estimated_remaining_bytes'] for v in out.values())
    minimum=round(1.3*remaining)+FLOOR
    available=min(cap['backing_free'],cap['docker_virtual_free'])
    return {'tables':out,'remaining_estimated_bytes':remaining,'required_with_margin_and_reserve':minimum,'available_backing_or_virtual_bytes':available,'continue':available>=minimum,'estimate_not_full_capacity_proof':True,'footprint':fp,'capacity':cap}
def prior_check(f1,e2,d,c,old,marker):
    fp=f1.prior_fingerprints(c)
    req(all(v['rows']==old['counts'][t] for t,v in fp.items()),'prior non-historical rows')
    if marker: req(fp==marker['prior_fingerprints'],'prior station/shared fingerprint changed')
    req({t:e2.prior_shared(c,t,e2.IDS+IDS) for t in old['prior_shared_sha256']}==old['prior_shared_sha256'],'B03E2 shared provenance fingerprint')
    req({t:d.fingerprint(c,t,True) for t in old['policy_sha256']}==old['policy_sha256'],'B03E2 policy fingerprint')
    req({t:e2.table_fingerprint(c,t,old['schema_after']) for t in old['iea_sha256']}==old['iea_sha256'],'B03E2 IEA fingerprint')
    return fp
def self_test():
    req(bounds('2020Q4')==('2020-10-01','2021-01-01'),'quarter boundary')
    q={'quarter':'2019Q1','prices':{'canonical_rows':3,'days':2},'registry':{'canonical_rows':5}}
    plan=day_plan({'2019-01-01':2,'2019-01-02':1},{'2019-01-01':3,'2019-01-03':2},q)
    req(plan=={'2019-01-01':(2,3),'2019-01-02':(1,0),'2019-01-03':(0,2)},'asymmetric source calendar')
    req(not require_complete_or_empty((0,0),(2,0),'x') and require_complete_or_empty((2,0),(2,0),'x'),'empty and existing')
    for actual in ((1,0),(2,1)):
        try:require_complete_or_empty(actual,(2,0),'x')
        except ValueError:pass
        else:raise AssertionError('partial day accepted')
    try:day_plan({'2018-12-31':2,'2019-01-02':1},{'2019-01-03':5},q)
    except ValueError:pass
    else:raise AssertionError('quarter boundary accepted')
    req(sum(FULL.values())==480544944,'scope arithmetic')
    # A resumed prefix must use the live census rather than only receipts seen so far.
    class FixtureFootprint:
        @staticmethod
        def footprint(c):return {t:{'rows':110,'reserved_bytes':1200} for t in (PT,RT)}
    baseline={'footprint':{t:{'rows':10,'reserved_bytes':200} for t in (PT,RT)}}
    cap={'backing_free':10**15,'docker_virtual_free':10**15}
    pilot={'projection.json':{'tables':{t:{'page_bytes_per_row':9} for t in (PT,RT)}}}
    est=projection(FixtureFootprint,None,baseline,{PT:20,RT:30},cap,pilot)
    req(all(v['loaded_rows']==100 and v['measured_bytes_per_row']==10 for v in est['tables'].values()),'resume projection fixture')
    # Exercise the actual capacity signature, real physical path list, mocked Docker df.
    import tempfile, ast, inspect
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        class FixtureDocker:
            @staticmethod
            def cmd(*args):
                return b'Filesystem 1024-blocks Used Available Capacity Mounted on\nfixture 100 1 99 1% /var/opt/mssql\n'
        cap=capacity(FixtureDocker,root,root,{'container_id':'fixture'},roots=[root],minimum=0)
        req(cap['docker_virtual_free']==99*1024 and cap['backing_free']>=0,'capacity real-path fixture')
        try:capacity(FixtureDocker,root,root,{'container_id':'fixture'},roots=1,minimum=0)
        except ValueError:pass
        else:raise AssertionError('invalid physical roots accepted')
        try:capacity(FixtureDocker,root,root,{'container_id':'fixture'},roots=[root],minimum=100*1024)
        except ValueError:pass
        else:raise AssertionError('virtual capacity floor ignored')
    # Inspect every real capacity call in the runner, not only isolated happy-path fixtures.
    tree=ast.parse(Path(__file__).read_text(encoding='utf8'))
    calls=[x for x in ast.walk(tree) if isinstance(x,ast.Call) and isinstance(x.func,ast.Name) and x.func.id=='capacity']
    req(len(calls)>=11 and all(len(x.args)==4 and any(k.arg=='roots' for k in x.keywords) for x in calls),'all capacity call sites keyword-bound')
    print('DB02_SELF_TEST_PASS',flush=True)
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for n in ('repo','cache','b02','b03e2','b03f0','out','docker-disk-root'):parser.add_argument('--'+n,type=Path)
    parser.add_argument('--apply',action='store_true');parser.add_argument('--self-test',action='store_true');q=parser.parse_args();self_test()
    if q.self_test:return
    req(q.repo and q.out and not q.out.exists(),'repo and fresh out required')
    q.repo=q.repo.resolve();q.out=q.out.resolve();req(not q.out.is_relative_to(q.repo),'evidence outside repository')
    q.out.mkdir(parents=True);status={};pwd=None;admin=con=None;lock=None;locked=False;state=None
    try:
        quarters,handoff=validate_handoff(q.repo);put(q.out/'handoff.json',handoff);status['static_handoff']='PASS'
        print('DB01_STATIC_PASS',handoff['path_blob_references'],handoff['migrations'],flush=True)
        if not q.apply:
            status['mode']='PLAN_ONLY'
        else:
            req(all((q.cache,q.b02,q.b03e2,q.b03f0)),'existing build inputs required')
            q.cache=q.cache.resolve();req(q.cache.is_dir() and not q.cache.is_relative_to(q.repo),'existing external cache')
            import pyodbc
            pyodbc.pooling=False;req(sys.version_info[:2]==(3,11) and pyodbc.version=='5.5.0','certified Python/ODBC runtime')
            f1=helper(q.repo,F1REF,'build_integrated_f1.py',F1BLOB);p=f1.pinned(q.repo,f1.PREF,'b03f_capacity_pilot.py',f1.PBLOB)
            a=p.helper(q.repo,p.AREF,'build_integrated_a.py',p.ABLOB);d=p.helper(q.repo,p.DREF,'build_integrated_d.py',p.DBLOB);e2=helper(q.repo,E2REF,'build_integrated_e2.py',E2BLOB)
            lock=q.cache/'b03_lock';lock.mkdir();locked=True
            e,_,ga=a.load_evidence(q.b02);old,st=p.evidence(q.b03e2);f0=f1.pilot_evidence(q.b03f0)
            req(old['counts']==old['expected']==f0['after.json']['counts'] and len(old['counts'])==64 and sum(old['counts'].values())==13748528,'prior certified census')
            req(st==a.read(q.cache/'b03_instance.json'),'persistent instance identity')
            bare=q.cache/'git_objects';req(a.oid(bare,'refs/wds/base')==p.BASE,'frozen B01 cache')
            root=q.out/'frozen';proof=p.stage(a,bare,ga,root)
            for r in proof:req(a.oid(q.repo,REF+':'+r['path'])==r['blob'],'final MIMIT source module changed')
            wanted=snapshot_plan(root,p,quarters);roots,diskinfo=backing_disks(q.docker_disk_root)
            actual,port,pwd=a.instance(q.cache,e);req(actual==st,'persistent instance changed')
            def connect(auto):
                return pyodbc.connect(f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};DATABASE={st["database"]};UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes;UseFMTONLY=Yes;',autocommit=auto,timeout=10)
            for _ in range(90):
                try:admin=connect(True);break
                except pyodbc.Error:time.sleep(2)
            req(admin is not None,'SQL unavailable')
            c=admin.cursor();c.execute(SQL_OPTIONS)
            req(tuple(c.execute("SELECT DB_NAME(),CONVERT(nvarchar(128),SERVERPROPERTY('ProductVersion')),recovery_model_desc FROM sys.databases WHERE database_id=DB_ID()").fetchone())==(st['database'],e['server_version'],'SIMPLE'),'SQL instance/version/recovery')
            # Application lock plus the existing filesystem lock; never modify another WDS instance.
            ret=c.execute("DECLARE @r int; EXEC @r=sys.sp_getapplock @Resource=N'WDS_DB02_HISTORICAL_MIMIT',@LockMode='Exclusive',@LockOwner='Session',@LockTimeout=0; SELECT @r").fetchone()
            req(ret is not None and ret[0]>=0,'SQL exclusive application lock')
            schema=d.schema_snapshot(a,c);req(schema==old['schema_after'] and schema['untrusted'][0]['n']==0,'B03E2 schema/trust')
            state=q.cache/'db02_history_20261209';state.mkdir(exist_ok=True);identity=state/'identity.json'
            ident={'source_commit':REF,'pins':ROUTES,'instance':st,'b03e2_sha256':p.E2,'b03f0_sha256':f1.F0,'contract':'DB02-v1'}
            if identity.exists():req(read(identity)==ident,'existing history state identity')
            else:put(identity,ident)
            mark=q.cache/'b03f1_checkpoint.json';marker=read(mark) if mark.is_file() else None
            sources,snaps=snapshots(c,wanted)
            counts=d.totals(c,old['counts']);stations=f1.station_ids(c)
            if marker is None:
                req(counts==old['counts'] and not sources and not snaps,'uncheckpointed or changed persistent database')
            else:
                req(set(marker['prior_station_ids'])<=stations,'prior dimension missing')
                for t,n in old['counts'].items():
                    if t not in (PT,RT,'stations','data_sources','source_snapshots'):req(counts[t]==n,'untouched table changed '+t)
                req(counts['data_sources']==old['counts']['data_sources']+len(sources) and counts['source_snapshots']==old['counts']['source_snapshots']+len(snaps),'prior provenance census')
            for t,sid,other in ((PT,PRICE,REG),(RT,REG,PRICE)):
                req(c.execute('SELECT COUNT_BIG(*) FROM wds.['+t+'] WHERE source_id=?',other).fetchone()[0]==0,'crossed historical source '+t)
                req(c.execute("SELECT COUNT_BIG(*) FROM wds.["+t+"] WHERE source_id=? AND (snapshot_date<'20150101' OR snapshot_date>='20261001')",sid).fetchone()[0]==0,'historical date outside scope')
                req(old['counts'][t]<=counts[t]<=old['counts'][t]+FULL[t],'historical total beyond certified scope')
            fp=prior_check(f1,e2,d,c,old,marker)
            cap=capacity(a,q.cache,q.out,st,roots=roots,minimum=40*GIB)
            put(q.out/'preflight.json',{'counts':counts,'schema_equal':True,'prior_fingerprints':fp,'instance':st,'capacity':cap,'docker_storage':diskinfo,'python':sys.version,'zlib':zlib.ZLIB_RUNTIME_VERSION,'source_pins':proof})
            status['live_preflight']='PASS';print('DB01_LIVE_PASS',sum(counts.values()),len(counts),flush=True)
            if marker is None:
                req(cap['backing_free']>=round(1.3*f0['projection.json']['estimated_page_bytes'])+FLOOR,'initial estimated MIMIT space insufficient')
            marker=f1.checkpoint(p,a,d,c,st,q.cache,q.out,old,marker,fp,stations);status['checkpoint']='PASS'
            initial=set(marker['prior_station_ids'])
            req(len(initial)==old['counts']['stations'],'prior station dimension size')
            for t in (PT,RT):
                modes={x['compression'] for x in p.footprint(c)[t]['indexes']}
                if modes=={'PAGE'}:continue
                req(modes=={'NONE'} and counts[t]==old['counts'][t],'unexpected existing history/compression')
                c.execute('ALTER INDEX ALL ON wds.['+t+'] REBUILD WITH (DATA_COMPRESSION=PAGE,MAXDOP=2)')
            req(all(x['compression']=='PAGE' for t in (PT,RT) for x in p.footprint(c)[t]['indexes']) and f1.prior_fingerprints(c)==fp and d.schema_snapshot(a,c)==schema,'compression/schema prior regression')
            if 'compressed_baseline' not in marker:
                req(counts[PT]==old['counts'][PT] and counts[RT]==old['counts'][RT],'missing compressed pre-history baseline')
                marker['compressed_baseline']={'footprint':p.footprint(c),'database_files':f1.file_sizes(c),'capacity':capacity(a,q.cache,q.out,st,roots=roots)}
                put(mark,marker)
            base=marker['compressed_baseline'];put(q.out/'compressed_baseline.json',base);status['compression']='PASS'
            sys.path.insert(0,str(root/p.R));sys.path.insert(0,str(root/p.P))
            con=connect(False);con.cursor().execute(SQL_OPTIONS);con.commit()
            completed={};totals={PT:0,RT:0};allids=set(initial);receipts=state/'quarters';receipts.mkdir(exist_ok=True)
            work=state/'work';work.mkdir(exist_ok=True);pilot=q.b03f0.parent/'work'
            ordered=sorted(quarters,key=lambda x:(x['quarter']!='2019Q1',x['quarter']))
            for i,quarter in enumerate(ordered,1):
                qid=quarter['quarter'];receipt=receipts/(qid+'.json')
                if receipt.is_file():
                    r=verify_receipt(c,quarter,read(receipt),st);check_receipt_files(receipt,r)
                    print('DB02_RESUME_VERIFIED',qid,flush=True)
                    # A crash after receipt but before scratch cleanup is harmless; only this owned reproducible folder.
                    if (work/qid).exists():shutil.rmtree(work/qid)
                else:
                    r=load_quarter(quarter,work/qid,p,a,f1,c,con,st,q.cache,q.out,roots,wanted,stations,root,pilot,receipt)
                completed[qid]=r
                for t in totals:totals[t]+=r['first_exact'][t]
                allids.update(r['station_ids'])
                cap=capacity(a,q.cache,q.out,st,roots=roots)
                est=projection(p,c,base,totals,cap,f0)
                put(q.out/'aggregate.json',{'quarters':list(completed),'counts':totals,'projection':est,'database_files':f1.file_sizes(c),'elapsed_quarter_seconds':{k:v['seconds'] for k,v in completed.items()}})
                print('DB02_QUARTER_PASS',i,47,qid,totals,'projected_remaining_GiB',round(est['remaining_estimated_bytes']/GIB,2),'physical_free_GiB',round(cap['backing_free']/GIB,2),flush=True)
                # First quarter and every later quarter: empirical growth gate, no operator approval on PASS.
                req(est['continue'],'full-history capacity projection failed; committed quarters retained')
            req(totals==FULL and len(completed)==47,'full historical scope')
            rows,snaps=snapshots(c,wanted);req(set(rows)==set(IDS) and snaps==wanted,'94 exact historical snapshots')
            req(f1.station_ids(c)==allids,'exact union of prior and all original station IDs')
            expected=dict(old['counts']);expected[PT]+=FULL[PT];expected[RT]+=FULL[RT];expected['stations']+=len(allids-initial);expected['data_sources']+=2;expected['source_snapshots']+=94
            final=d.totals(c,old['counts']);req(final==expected,'all-table persistent census')
            req(d.schema_snapshot(a,c)==schema and prior_check(f1,e2,d,c,old,marker)==fp,'prior schema/content preservation')
            req(all(x['compression']=='PAGE' for t in (PT,RT) for x in p.footprint(c)[t]['indexes']),'final PAGE metadata')
            req(sum(r['first_exact'][PT] for r in completed.values())==FULL[PT] and sum(r['second_exact'][RT] for r in completed.values())==FULL[RT],'exact receipt totals')
            # No claim of whole-phase B04: historical facts verified per day; integrated final checks remain separate.
            put(q.out/'final_census.json',{'counts':final,'expected':expected,'schema_after':schema,'prior_counts':old['counts'],'prior_fingerprints':fp,'instance':st,'historical_rows':totals,'quarters':47,'new_stations':len(allids-initial),'historical_snapshots':94,'unmatched_price_rows':sum(r['unmatched'] for r in completed.values()),'database_files':f1.file_sizes(c),'capacity':capacity(a,q.cache,q.out,st,roots=roots),'footprint':p.footprint(c),'second_inserted':0,'scope':'B03F historical MIMIT complete; C4/C5 and B04-B06 open'})
            status['history_integration']='PASS';print('DB02_MIMIT_ALL_47_PASS',totals,sum(final.values()),flush=True)
    except (Exception,KeyboardInterrupt) as exc:
        import traceback
        if con is not None:
            try:con.rollback()
            except Exception:status['rollback_error']='inspect SQL state before retry'
        msg=str(exc) or type(exc).__name__;trace=traceback.format_exc()
        if pwd:msg=msg.replace(pwd,'[REDACTED]');trace=trace.replace(pwd,'[REDACTED]')
        status['error']=msg;put(q.out/'error.json',{'error':msg,'traceback':trace});print('DB02_STOP',msg,flush=True)
    finally:
        if con is not None:con.close()
        if admin is not None:admin.close()
        if locked:lock.rmdir()
    passed='error' not in status and (status.get('history_integration')=='PASS' if q.apply else status.get('static_handoff')=='PASS')
    put(q.out/'summary.json',{'status':'PASS' if passed else 'PARTIAL','gates':status,'source_commit':REF,'mode':'APPLY' if q.apply else 'PLAN','partial_day_commits_possible':True,'whole_database_certified':False})
    zip_path=q.out/'WDS_DB02_EVIDENCE.zip'
    with zipfile.ZipFile(zip_path,'x',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(q.out.glob('*.json')):z.write(f,f.name)
        if state and (state/'quarters').is_dir():
            for f in sorted((state/'quarters').rglob('*')):
                if f.is_file() and f.suffix!='.tmp':z.write(f,'quarters/'+f.relative_to(state/'quarters').as_posix())
    with zipfile.ZipFile(zip_path) as z:req(z.testzip() is None,'evidence CRC')
    print('DB02_EVIDENCE',zip_path,sha(zip_path),flush=True)
    print('DB02_PASS' if passed else 'DB02_PARTIAL',flush=True)
    if not passed:sys.exit(2)
if __name__=='__main__':main()
