#!/usr/bin/env python3
"""B03A: eight certified fuel sources in one isolated, resumable local SQL build."""
import argparse, csv, gzip, hashlib, importlib.util, io, json, os, re, secrets, shutil, subprocess, sys, tempfile, time, types, zipfile
from pathlib import Path

BASE='6af98d24e3026a4698dde1df9d6cf500c663b886'
EVIDENCE='257bee78c1b69519392d9fb6c94e11f8669109462d2e08178084ff33c304c6d2'
INIT='cf101b04cfc0d400fb500d1ded709da22030ec4b'
DB='01-data-collection/database/'
FUEL='01-data-collection/fuel-market/'
BLOCK=1024**2
SPECS=[('mase-monthly-prices','load_canonical_sqlserver.py','MASE_MONTHLY_FUEL_PRICES',{'fuel_prices':740}),('mase-weekly-prices','load_weekly_sqlserver.py','FUEL_MARKET__MASE_WEEKLY_PRICES',{'fuel_prices':2206}),('ecb-fx','load_ecb_sqlserver.py','FUEL_MARKET__ECB_FX',{'exchange_rates':7141}),('brent-crude','load_brent_sqlserver.py','FUEL_MARKET__BRENT_CRUDE',{'oil_market_prices':9132}),('eu-oil-bulletin','load_bulletin_sqlserver.py','FUEL_MARKET__EU_OIL_BULLETIN',{'eu_oil_bulletin_prices':288711,'eu_oil_bulletin_fx_references':30754}),('opec-production','load_eia_production_sqlserver.py','FUEL_MARKET__OPEC_PRODUCTION',{'oil_production_series':522,'oil_production':117527}),('refinery-capacity','load_undata_sqlserver.py','FUEL_MARKET__REFINERY_CAPACITY',{'refinery_capacity':4045}),('oil-imports-stocks','load_eurostat_sqlserver.py','FUEL_MARKET__OIL_IMPORTS_STOCKS',{'oil_supply_nonzero':2938609,'oil_supply_zero_runs':832628})]

def req(ok,msg):
    if not ok: raise ValueError(msg)
def read(p): return json.loads(Path(p).read_bytes())
def put(p,obj):
    p=Path(p); t=p.with_name(p.name+'.tmp'); t.write_text(json.dumps(obj,indent=2,ensure_ascii=False,sort_keys=True,default=str)+'\n',encoding='utf-8'); os.replace(t,p)
def sha_stream(f):
    h=hashlib.sha256(); n=0
    for b in iter(lambda:f.read(BLOCK),b''): h.update(b); n+=len(b)
    return n,h.hexdigest()
def sha(p):
    with Path(p).open('rb') as f: return sha_stream(f)[1]
def blob(b): return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def cmd(*args,env=None):
    r=subprocess.run([str(x) for x in args],capture_output=True,env=env)
    if r.returncode: raise RuntimeError(f'{args[0]} {args[1]} failed ({r.returncode}): '+r.stderr.decode('utf-8','replace')[-1000:])
    return r.stdout
def git(repo,*args): return cmd('git','-C',repo,*args)
def oid(repo,spec): return git(repo,'rev-parse','--verify',spec).decode().strip()
def qrows(cur,sql,*params):
    r=cur.execute(sql,*params); cols=[x[0] for x in r.description]; return [dict(zip(cols,x)) for x in r.fetchall()]
def ident(s):
    req(re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*',s),'unsafe identifier'); return '[wds].['+s+']'

def load_evidence(path):
    req(sha(path)==EVIDENCE,'B02 evidence SHA mismatch')
    with zipfile.ZipFile(path) as z:
        req(z.testzip() is None,'B02 ZIP CRC'); s=json.loads(z.read('schema_evidence.json')); p=json.loads(z.read('schema_plan.json')); prior=z.read('prior_B01_EVIDENCE.zip')
        req(json.loads(z.read('summary.json'))['status']=='PASS','B02 status')
    req(hashlib.sha256(prior).hexdigest()=='4f0376269fcadce75878e2c42ffae9600f52c4d2f3e6d0a713582fb18ec6d1a9','B01 nested pin')
    with zipfile.ZipFile(io.BytesIO(prior)) as z:
        req(z.testzip() is None,'B01 ZIP CRC'); ga=json.loads(z.read('git_audit.json'))
    req(s['status']=='PASS' and s['commit']==p['commit']==ga['base_commit']==BASE and p['initializer_blob']==INIT and len(p['migrations'])==67 and p['batch_count']==116 and len(ga['files'])==1980,'evidence contract')
    return s,p,ga

def stage(bare,ga,root):
    prefixes=tuple(FUEL+x[0]+'/' for x in SPECS)
    rows=[r for r in ga['files'] if r['path'].startswith(prefixes)]
    req(rows and all(not r['lfs_pointer'] for r in rows),'missing staging inputs')
    actual={}
    for x in git(bare,'ls-tree','-r','-z',BASE,'--',*prefixes).split(b'\0'):
        if x:
            meta,path=x.split(b'\t',1); mode,kind,h=meta.decode().split(); req(kind=='blob' and mode in ('100644','100755'),'bad Git type'); actual[path.decode()]=h
    req(actual=={r['path']:r['blob'] for r in rows},'stage tree mismatch')
    for r in rows:
        p=root/r['path']; req(p.resolve().is_relative_to(root.resolve()),'unsafe source path'); p.parent.mkdir(parents=True,exist_ok=True)
        b=git(bare,'cat-file','blob',r['blob']); req(len(b)==r['bytes'] and blob(b)==r['blob'] and hashlib.sha256(b).hexdigest()==r['sha256'],'source object mismatch '+r['path']); p.write_bytes(b); req(sha(p)==r['sha256'],'staged disk mismatch')
    return {'files':len(rows),'bytes':sum(x['bytes'] for x in rows),'source':'frozen Git bytes, no Release payload used'}

def instance(cache,expected):
    statefile=cache/'b03_instance.json'; image=expected['docker_image_id']; req(cmd('docker','info','--format','{{.OSType}}').decode().strip()=='linux','Linux Docker required'); req(cmd('docker','image','inspect',image,'--format','{{.Id}}').decode().strip()==image,'B02 image unavailable')
    if statefile.exists():
        st=read(statefile); req(st['base_commit']==BASE and st['b02_sha256']==EVIDENCE and st['image']==image,'build identity mismatch')
    else:
        token=secrets.token_hex(8); st={'base_commit':BASE,'b02_sha256':EVIDENCE,'image':image,'token':token,'name':'wds-build-'+token,'volume':'wds-build-'+token+'-data','database':'WDS_build_'+token}
        env=os.environ.copy(); env['MSSQL_SA_PASSWORD']='Wds!A9'+secrets.token_urlsafe(24)
        # Never pass the generated password on the command line or in evidence.
        cmd('docker','volume','create','--label','org.wds.integration='+token,st['volume'])
        st['container_id']=cmd('docker','create','--name',st['name'],'--label','org.wds.integration='+token,'--mount','type=volume,source='+st['volume']+',target=/var/opt/mssql','-p','127.0.0.1::1433','-e','ACCEPT_EULA=Y','-e','MSSQL_PID=Developer','-e','MSSQL_SA_PASSWORD',image,env=env).decode().strip(); put(statefile,st)
    req(re.fullmatch(r'[0-9a-f]{16}',st['token']) and st['name']=='wds-build-'+st['token'] and st['volume']==st['name']+'-data' and st['database']=='WDS_build_'+st['token'],'unsafe build state')
    obj=json.loads(cmd('docker','inspect',st['container_id']))[0]; req(obj['Id']==st['container_id'] and obj['Name']=='/'+st['name'] and obj['Image']==image and obj['Config']['Labels']['org.wds.integration']==st['token'],'container identity mismatch')
    req(any(m['Type']=='volume' and m['Name']==st['volume'] and m['Destination']=='/var/opt/mssql' for m in obj['Mounts']),'volume identity mismatch'); vol=json.loads(cmd('docker','volume','inspect',st['volume']))[0]; req(vol['Labels']['org.wds.integration']==st['token'],'volume ownership mismatch')
    if not obj['State']['Running']: cmd('docker','start',st['container_id'])
    obj=json.loads(cmd('docker','inspect',st['container_id']))[0]; ports=obj['NetworkSettings']['Ports']['1433/tcp']; req(len(ports)==1 and ports[0]['HostIp']=='127.0.0.1','SQL port not loopback-only'); password=next(x.split('=',1)[1] for x in obj['Config']['Env'] if x.startswith('MSSQL_SA_PASSWORD=')); return st,ports[0]['HostPort'],password

def bootstrap(repo,bare,expected,plan,st,port,pwd):
    import pyodbc
    def connect(d,auto=True): return pyodbc.connect(f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};DATABASE={d};UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes;',autocommit=auto,timeout=5)
    con=None
    for i in range(90):
        try: con=connect('master'); break
        except pyodbc.Error:
            if i%10==0: print('B03_SQL_READINESS',i,flush=True)
            time.sleep(2)
    req(con is not None,'SQL readiness timeout'); cur=con.cursor(); ver=cur.execute("SELECT CONVERT(nvarchar(128),SERVERPROPERTY('ProductVersion')),CONVERT(nvarchar(128),SERVERPROPERTY('Edition'))").fetchone(); req(tuple(ver)==(expected['server_version'],expected['edition']),'SQL version mismatch'); exists=cur.execute('SELECT DB_ID(?)',st['database']).fetchone()[0] is not None; con.close()
    raw=git(repo,'cat-file','blob',INIT); req(blob(raw)==INIT,'initializer pin'); m=types.ModuleType('initializer'); exec(compile(raw,'initialize_schema.py','exec'),m.__dict__); ref,entries=m.plan(bare,BASE); req(ref==BASE and [x for x,_ in entries]==plan['migrations'],'migration plan differs from B02')
    if not exists:
        cs=f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};DATABASE=master;UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes;'; m.apply(entries,st['database'],cs)
    con=connect(st['database']); req(con.cursor().execute('SELECT DB_NAME()').fetchone()[0]==st['database'],'wrong database'); con.cursor().execute('ALTER DATABASE ['+st['database']+'] SET RECOVERY SIMPLE'); con.close(); return connect

def generated_keys(rows):
    return {(r['table_name'],r['name']) for r in rows if r['is_primary_key'] and r['name'] and re.fullmatch(r'PK__[^\n]+__[0-9A-Fa-f]{16}',r['name'])}

def normalize_keys(rows,generated):
    out=[]
    for r in rows:
        x=dict(r)
        if (x['table_name'],x['name']) in generated:
            req(x['is_primary_key'],'generated constraint is not primary key'); x['name']='<system-generated-PK>'
        out.append(x)
    return sorted(out,key=lambda x:json.dumps(x,sort_keys=True,ensure_ascii=False))

def schema_check(cur,e):
    queries={
      'objects':"SELECT name,type,type_desc FROM sys.objects WHERE schema_id=SCHEMA_ID('wds') AND type IN ('U','V','FN','IF','TF','P') ORDER BY name",
      'columns':"SELECT o.name AS object_name,c.column_id,c.name,t.name AS type_name,c.max_length,c.precision,c.scale,c.is_nullable,c.is_identity,c.is_computed,c.collation_name FROM sys.columns c JOIN sys.objects o ON o.object_id=c.object_id JOIN sys.types t ON t.user_type_id=c.user_type_id WHERE o.schema_id=SCHEMA_ID('wds') AND o.type IN ('U','V') ORDER BY o.name,c.column_id",
      'keys':"SELECT OBJECT_NAME(i.object_id) AS table_name,i.name,i.is_unique,i.is_primary_key,i.is_unique_constraint,i.is_disabled,i.filter_definition,c.name AS column_name,ic.key_ordinal,ic.is_included_column FROM sys.indexes i JOIN sys.index_columns ic ON i.object_id=ic.object_id AND i.index_id=ic.index_id JOIN sys.columns c ON c.object_id=ic.object_id AND c.column_id=ic.column_id WHERE OBJECT_SCHEMA_NAME(i.object_id)='wds' ORDER BY table_name,i.name,ic.index_column_id",
      'checks':"SELECT OBJECT_NAME(parent_object_id) AS table_name,name,is_disabled,is_not_trusted,definition FROM sys.check_constraints WHERE OBJECT_SCHEMA_NAME(parent_object_id)='wds' ORDER BY table_name,name",
      'foreign_keys':"SELECT OBJECT_NAME(parent_object_id) AS table_name,name,OBJECT_NAME(referenced_object_id) AS referenced_table,is_disabled,is_not_trusted FROM sys.foreign_keys WHERE OBJECT_SCHEMA_NAME(parent_object_id)='wds' ORDER BY table_name,name",
      'foreign_key_columns':"SELECT OBJECT_NAME(f.parent_object_id) AS table_name,OBJECT_NAME(f.constraint_object_id) AS constraint_name,f.constraint_column_id,COL_NAME(f.parent_object_id,f.parent_column_id) AS parent_column,OBJECT_NAME(f.referenced_object_id) AS referenced_table,COL_NAME(f.referenced_object_id,f.referenced_column_id) AS referenced_column FROM sys.foreign_key_columns f WHERE OBJECT_SCHEMA_NAME(f.parent_object_id)='wds' ORDER BY table_name,constraint_name,f.constraint_column_id",
      'modules':"SELECT o.name,o.type,m.definition FROM sys.sql_modules m JOIN sys.objects o ON o.object_id=m.object_id WHERE o.schema_id=SCHEMA_ID('wds') ORDER BY o.name"}
    for k,sql in queries.items():
        got=qrows(cur,sql); want=e[k]
        if k=='keys':
            a={(x['table_name'],x['name']) for x in qrows(cur,"SELECT OBJECT_NAME(parent_object_id) AS table_name,name FROM sys.key_constraints WHERE OBJECT_SCHEMA_NAME(parent_object_id)='wds' AND type='PK' AND is_system_named=1")}; b=generated_keys(want)
            req({x[0] for x in a}=={x[0] for x in b}=={'aci_source_sheets','reported_fuel_market_observations','reported_fuel_market_recovery_observations'} and len(a)==len(b)==3,'system-generated PK census'); got=normalize_keys(got,a); want=normalize_keys(want,b)
        req(got==want,'schema fingerprint mismatch '+k)
    return {k:len(e[k]) for k in queries}

def module(path):
    sys.path.insert(0,str(path.parent)); spec=importlib.util.spec_from_file_location('wds_'+path.stem,path); m=importlib.util.module_from_spec(spec); sys.modules[spec.name]=m; spec.loader.exec_module(m); return m

def compare_replay(original,replayed):
    if original.suffix=='.gz':
        with gzip.open(original,'rb') as a,gzip.open(replayed,'rb') as b: req(sha_stream(a)==sha_stream(b),'decompressed CSV differs '+original.name)
    else: req(read(original)==read(replayed),'source QA differs '+original.name)

def frozen_replay_parser(parser, expected_sha, acquired_on):
    from datetime import date
    reference=date.fromisoformat(acquired_on)
    def replay(original):
        req(hashlib.sha256(original).hexdigest()==expected_sha,'frozen parser input SHA mismatch')
        return parser(original,today=reference)
    return replay

def adapter(root,spec):
    slug,filename,source,targets=spec; path=root/FUEL/slug; m=module(path/filename); req(m.SOURCE_ID==source,'adapter source identity')
    # Full schema is already verified. Only disable legacy per-source DDL installation.
    for name in ('install_schema','install_weekly_schema','install'):
        if hasattr(m,name): setattr(m,name,lambda cur:None)
    if slug=='mase-monthly-prices':
        prep=module(path/'prepare_dataset.py'); want,_,qa=prep.analyze(m.SOURCE,2019,2025,prep.DEFAULT_CORRECTIONS)
        with m.CSV_FILE.open(encoding='utf-8-sig',newline='') as f: req(list(csv.DictReader(f))==want,'MASE monthly raw replay')
        rows,saved=m.validated_rows(); req({k:v for k,v in saved.items() if k!='generated_at_utc'}=={k:v for k,v in qa.items() if k!='generated_at_utc'},'MASE monthly QA replay'); args=(rows,); fn=m.run_database
    elif slug in ('mase-weekly-prices','ecb-fx','brent-crude'):
        # Frozen loaders retain all their original validations. Bind the clock
        # only to the independently certified SHA and original acquisition day.
        if slug=='ecb-fx':
            m.parse_zip=frozen_replay_parser(m.parse_zip,'e9eb14dc6b891d182675809374bcc34f2afb3418d1142a3e05fa0bd13637804e','2026-11-22')
        elif slug=='brent-crude':
            m.analyze=frozen_replay_parser(m.analyze,'099cc50c88f3f28452b597744ca4c79147211cf15f9bbe3d7e232107d4e94672','2026-11-22')
        rows,_=m.validated_rows(); args=(rows,); fn=m.run_database
    elif slug=='eu-oil-bulletin':
        prices,fx,_=m.validated_rows(); args=(prices,fx); fn=m.run_database
    elif slug=='opec-production':
        with tempfile.TemporaryDirectory() as t:
            t=Path(t); m.process(m.RAW,t)
            for f in ('source_quality.json','eia_crude_production_series_all.csv.gz','eia_crude_production_observations_all.csv.gz'): compare_replay(m.OUT/f,t/f)
        args=(m.source_series(),m.source_facts()); fn=m.run_db
    elif slug=='refinery-capacity':
        man=read(m.MANIFEST); req(sha(m.ORIGINAL)==man['raw_zip_sha256'],'UNdata original hash')
        with tempfile.TemporaryDirectory() as t:
            t=Path(t); qa=m.normalized(t)
            for f in ('source_quality.json','undata_refinery_capacity_1990_2024_all.csv.gz'): compare_replay(m.OUT/f,t/f)
        rows=m.source_facts(); req(all(x[1]==man['raw_zip_sha256'] and x[2]==man['original_csv_member_sha256'] for x in rows),'UNdata row provenance'); args=(rows,man,qa); fn=m.run
    elif slug=='oil-imports-stocks':
        prep=module(path/'prepare_eurostat.py'); saved=m.validate_raw_qa()
        with tempfile.TemporaryDirectory() as t:
            t=Path(t); q=prep.prepare_all(m.RAW,t)
            for code in saved:
                q[code]['original_relative_path']=q[code]['original_relative_path'].replace('\\','/'); req(q[code]==saved[code],'Eurostat full source QA differs '+code)
                for kind in m.TYPES:
                    f=code+'_'+kind+'_all.csv.gz'; compare_replay(m.PROCESSED/f,t/f)
        args=(saved,); fn=m.run_db
    else: raise ValueError('unknown adapter')
    print('B03_RAW_REPLAY_PASS',slug,flush=True); return fn,args

def insertion_counts(result):
    found=[]
    def walk(x):
        if isinstance(x,dict):
            for k,v in x.items():
                if (k=='inserted' or k.startswith('inserted_')) and type(v)==int: found.append(v)
                else: walk(v)
        elif isinstance(x,list):
            for v in x: walk(v)
    walk(result); req(found and all(x>=0 for x in found),'missing insert counters'); return sum(found)

def count_scope(cur,spec):
    return {t:cur.execute('SELECT COUNT_BIG(*) FROM '+ident(t)+' WHERE source_id=?',spec[2]).fetchone()[0] for t in spec[3]}

def final_checks(cur,e,ga):
    totals={t:0 for t in e['table_counts_after_migrations']}; allowed={x[2] for x in SPECS}
    for spec in SPECS:
        req(count_scope(cur,spec)==spec[3],'final source census '+spec[0])
        for t,n in spec[3].items(): totals[t]+=n
    totals.update(data_sources=8,source_snapshots=9,oil_supply_month_calendar=392)
    got={t:cur.execute('SELECT COUNT_BIG(*) FROM '+ident(t)).fetchone()[0] for t in sorted(totals)}; req(got==totals,'global table census mismatch '+str({t:[totals[t],got[t]] for t in totals if got[t]!=totals[t]}))
    sources=qrows(cur,'SELECT source_id,category,dataset_slug FROM wds.data_sources ORDER BY source_id'); req({(x['source_id'],x['category'],x['dataset_slug']) for x in sources}=={(x[2],'fuel-market',x[0]) for x in SPECS},'source registry mismatch')
    snaps=qrows(cur,'SELECT source_id,snapshot_sha256,raw_file_path FROM wds.source_snapshots ORDER BY source_id,snapshot_sha256'); idx={x['path']:x['sha256'] for x in ga['files']}; req(all(x['source_id'] in allowed and idx.get(x['raw_file_path'])==x['snapshot_sha256'] for x in snaps),'snapshot original path/hash mismatch')
    checks={
      'mase_ecb_month_pairs':("SELECT COUNT_BIG(*) FROM wds.v_fuel_prices_monthly p JOIN wds.v_exchange_rates_monthly e ON p.period_start=e.period_start WHERE p.source_id='MASE_MONTHLY_FUEL_PRICES' AND e.source_id='FUEL_MARKET__ECB_FX'",668),
      'mase_brent_month_pairs':("SELECT COUNT_BIG(*) FROM wds.v_fuel_prices_monthly p JOIN wds.v_brent_monthly b ON p.period_start=b.period_start WHERE p.source_id='MASE_MONTHLY_FUEL_PRICES'",740),
      'brent_ecb_daily_pairs':("SELECT COUNT_BIG(ecb_snapshot_sha256) FROM wds.v_brent_eur_daily",6642),
      'brent_daily_total':("SELECT COUNT_BIG(*) FROM wds.v_brent_eur_daily",9132),
      'mase_eu_week_pairs':("SELECT COUNT_BIG(*) FROM wds.v_fuel_prices_weekly p JOIN wds.v_eu_oil_bulletin_road_fuels b ON p.period_start=b.period_start AND b.geography_code='IT' AND b.product_code=CASE p.fuel_type WHEN 'petrol' THEN 'euro95' WHEN 'diesel' THEN 'diesel' END WHERE p.source_id='FUEL_MARKET__MASE_WEEKLY_PRICES' AND p.country_code='IT' AND b.source_id='FUEL_MARKET__EU_OIL_BULLETIN' AND b.with_tax_eur_l IS NOT NULL",2122),
      'oil_expanded_numeric':("SELECT COUNT_BIG(*) FROM wds.v_oil_supply_all_observed",32320255)}
    joins={k:cur.execute(sql).fetchone()[0] for k,(sql,_) in checks.items()}; req(all(joins[k]==v for k,(_,v) in checks.items()),'cross-source join census '+str(joins)); return {'counts':got,'source_registry':sources,'snapshots':snaps,'joins':joins,'fact_and_series_rows':sum(sum(x[3].values()) for x in SPECS)}

def self_test():
    req(sum(sum(x[3].values()) for x in SPECS)==4232015 and len({x[2] for x in SPECS})==8,'scope census'); req(insertion_counts({'inserted':5,'children':{'inserted_price_rows':7,'ignored':4}})==12,'counter fixture')
    with tempfile.TemporaryDirectory() as t:
        p=Path(t); a=p/'a.gz'; b=p/'b.gz'; a.write_bytes(gzip.compress(b'abc',mtime=0)); b.write_bytes(gzip.compress(b'abc',mtime=1)); compare_replay(a,b); b.write_bytes(gzip.compress(b'bad'))
        try: compare_replay(a,b)
        except ValueError: pass
        else: raise AssertionError('corrupt replay accepted')
    for v in ({}, {'inserted':-1}):
        try: insertion_counts(v)
        except ValueError: pass
        else: raise AssertionError('invalid insert count accepted')
    k={'table_name':'example','name':'PK__example__1234567890ABCDEF','is_primary_key':True,'column_name':'id'}; other=dict(k,name='PK__example__8765432112345678'); g=generated_keys([k]); req(normalize_keys([k],g)==normalize_keys([other],generated_keys([other])),'generated PK rename'); req(normalize_keys([k],g)!=normalize_keys([dict(k,column_name='wrong')],g),'generated PK column mutation'); req(normalize_keys([k],g)!=normalize_keys([other],set()),'explicit PK rename')
    from datetime import date
    raw=b'frozen fixture'; calls=[]
    def parser(original,*,today):
        calls.append((original,today)); return ('rows','qa')
    replay=frozen_replay_parser(parser,hashlib.sha256(raw).hexdigest(),'2026-11-22')
    req(replay(raw)==('rows','qa') and calls==[(raw,date(2026,11,22))],'frozen parser clock fixture')
    try: replay(raw+b'changed')
    except ValueError: pass
    else: raise AssertionError('mutated frozen parser bytes accepted')
    req(len(calls)==1,'mutated bytes reached parser')
    print('B03A_SELF_TEST_PASS',flush=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('--repo',type=Path); ap.add_argument('--cache',type=Path); ap.add_argument('--evidence',type=Path); ap.add_argument('--out',type=Path); ap.add_argument('--self-test',action='store_true'); a=ap.parse_args(); self_test()
    if a.self_test:return
    req(a.repo and a.cache and a.evidence and a.out and not a.out.exists(),'fresh out and exact inputs required'); a.out.mkdir(parents=True); lock=a.cache/'b03_lock'; locked=False; pwd=None; status={}; st=None
    try:
        lock.mkdir(); locked=True
        import pyodbc, xlrd, openpyxl
        req(sys.version_info[:2]==(3,11) and pyodbc.version=='5.5.0' and xlrd.__version__=='2.0.1' and openpyxl.__version__=='3.1.5','dependency versions'); req(shutil.disk_usage(a.cache).free>=40*1024**3,'less than 40 GiB host cache disk free; no load started')
        e,plan,ga=load_evidence(a.evidence); bare=a.cache/'git_objects'; req(oid(bare,'refs/wds/base')==BASE,'cached Git commit'); root=a.out/'staged'; put(a.out/'staging.json',stage(bare,ga,root)); st,port,pwd=instance(a.cache,e); connect=bootstrap(a.repo,bare,e,plan,st,port,pwd); os.environ.update(WDS_DB_SERVER='127.0.0.1,'+port,WDS_DB_NAME=st['database'],WDS_DB_USER='sa',WDS_DB_PASSWORD=pwd,WDS_DB_DRIVER='ODBC Driver 18 for SQL Server',WDS_DB_ENCRYPT='yes',WDS_DB_TRUST_SERVER_CERTIFICATE='yes')
        con=connect(st['database']); put(a.out/'schema_before.json',schema_check(con.cursor(),e)); con.close(); put(a.out/'instance.json',st)
        for spec in SPECS:
            slug=spec[0]; t0=time.monotonic(); phase='raw_replay'; fn=args=None
            try:
                fn,args=adapter(root,spec); phase='before_census'
                con=connect(st['database'])
                try: before=count_scope(con.cursor(),spec)
                finally: con.close()
                req(all(before[k] in (0,v) for k,v in spec[3].items()),'partial source rows '+slug)
                phase='apply_first'; first=fn('apply',*args); put(a.out/(slug+'_first.json'),{'first':first,'expected_counts':spec[3],'before':before})
                phase='apply_second'; second=fn('apply',*args); req(insertion_counts(first)==sum(spec[3].values())-sum(before.values()) and insertion_counts(second)==0,'idempotence '+slug)
                phase='postverify'; con=connect(st['database'])
                try: req(count_scope(con.cursor(),spec)==spec[3],'source counts '+slug)
                finally: con.close()
                status[slug]='PASS'; put(a.out/(slug+'.json'),{'first':first,'second':second,'expected_counts':spec[3],'before':before,'seconds':round(time.monotonic()-t0,2)}); print('B03_SOURCE_PASS',slug,sum(spec[3].values()),'second_inserted=0',flush=True)
            except Exception as exc:
                import traceback
                error=str(exc).replace(pwd,'[REDACTED]'); trace=traceback.format_exc().replace(pwd,'[REDACTED]')
                status[slug]={'status':'FAIL','phase':phase,'error':error}
                put(a.out/(slug+'_error.json'),{**status[slug],'traceback':trace,'seconds':round(time.monotonic()-t0,2)})
                print('B03_SOURCE_FAIL',slug,phase,error,flush=True)
                # Continue only if the isolated database and its canonical schema
                # remain available and unchanged. Otherwise stop the shared build.
                con=connect(st['database'])
                try: schema_check(con.cursor(),e)
                finally: con.close()
            finally: del fn,args
        if all(status.get(x[0])=='PASS' for x in SPECS):
            con=connect(st['database']); c=con.cursor()
            try:
                result=final_checks(c,e,ga); result['schema_after']=schema_check(c,e); result['database_files']=qrows(c,'SELECT name,type_desc,size*8 AS allocated_kib,FILEPROPERTY(name,\'SpaceUsed\')*8 AS used_kib FROM sys.database_files'); result['table_space']=qrows(c,"SELECT OBJECT_NAME(p.object_id) AS table_name,SUM(p.reserved_page_count)*8 AS reserved_kib,SUM(p.used_page_count)*8 AS used_kib FROM sys.dm_db_partition_stats p WHERE OBJECT_SCHEMA_NAME(p.object_id)='wds' GROUP BY p.object_id ORDER BY table_name")
            finally: con.close()
            put(a.out/'integrated_a.json',result); status['integration']='PASS'
        else:
            status['integration']='NOT_RUN_SOURCE_FAILURE'
            con=connect(st['database'])
            try:
                put(a.out/'partial_counts.json',{x[0]:count_scope(con.cursor(),x) for x in SPECS})
            finally: con.close()
    except Exception as exc:
        error=str(exc); error=error.replace(pwd,'[REDACTED]') if pwd else error; status['error']=error; print('B03A_FAIL',error,flush=True)
    finally:
        os.environ.pop('WDS_DB_PASSWORD',None)
        if locked: lock.rmdir()
    passed=status.get('integration')=='PASS' and all(status.get(x[0])=='PASS' for x in SPECS); put(a.out/'summary.json',{'status':'PASS' if passed else 'PARTIAL','gates':status,'scope':'B03A eight fuel datasets only; all other source loaders and final B04-B06 pending','persistent_isolated_build':st is not None,'release_assets_consumed':0})
    zpath=a.out/'WDS_B03A_EVIDENCE.zip'
    with zipfile.ZipFile(zpath,'x',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(a.out.glob('*.json')): z.write(p,p.name)
    with zipfile.ZipFile(zpath) as z: req(z.testzip() is None,'evidence CRC')
    print('B03A_EVIDENCE',zpath,sha(zpath),flush=True); print('B03A_PASS' if passed else 'B03A_PARTIAL',flush=True)
    if not passed:sys.exit(2)
if __name__=='__main__':main()
