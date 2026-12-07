#!/usr/bin/env python3
"""Low-disk canonical gate helpers. Full ISTAT scopes, exhaustive isolated HICP batches."""
import collections, csv, gzip, hashlib, io, json, os, re, secrets, shutil, tempfile, time, zipfile
from pathlib import Path
import run_cat4_canonical_native_gate as n
import run_cat4_doc_oil_gate as g
import run_cat4_numbered_full_gate as f

req=g.req
write=g.write
GIB=1024**3
MAX_POSITIONS=1500000
DB='WDS_cat4_remaining'
NATIVE_TABLES=('cat4_istat_binding','cat4_istat_obs','cat4_istat_series','cat4_istat_response',
    'cat4_euro_missing','cat4_euro_numeric','cat4_euro_series','cat4_euro_axis',
    'cat4_native_batches','cat4_native_originals','cat4_native_scopes')
CONSTRAINT_TYPES={'CHECK_CONSTRAINT','DEFAULT_CONSTRAINT','FOREIGN_KEY_CONSTRAINT',
    'PRIMARY_KEY_CONSTRAINT','UNIQUE_CONSTRAINT','RULE','DEFAULT'}
BASE=('WDS_CAT4_LOCAL_TRANSFER_20261206-210954-341144.zip','b4e7aaf55bfd70513c87ab7ac98bbf2adb7d38afaf34b67c2921f8371c2da4b7')
HIST=('WDS_CAT4_HISTORICAL_ADDENDUM_20261206-220417-684041.zip','7cc0c25baa94fcd835441af42108f1620c7c6e43a1e34d5ec85920a1b8f0f8bb')
S05=('WDS_CAT4_S05_20261206-104802_EVIDENCE.zip','87396f19c25b0e3ede50aaa06e0fb483adc7b96c4656e7e1ef95be1862ca8cda')

def schema_signature(rows):
    # SQL Server generates constraint names; their exact names are not stable after
    # a DROP/CREATE. Compare exact other objects and constraint-type multiplicity.
    return (sorted(tuple(r) for r in rows if r[1] not in CONSTRAINT_TYPES),
            dict(collections.Counter(r[1] for r in rows if r[1] in CONSTRAINT_TYPES)))

def batch_census(parts,meta):
    start=2;series=numeric=missing=0
    for p in parts:
        q=p['qa'];req(p['first']==start and p['last']-p['first']+1==q['series'],'HICP partition coverage')
        start=p['last']+1;series+=q['series'];numeric+=q['counts']['numeric'];missing+=q['counts']['missing']
    req(len(parts)==meta[7] and (series,numeric,missing)==meta[8:11],'HICP aggregate census')

def sheet_inventory(downloads,out):
    # Input bytes already acquired and selected exports already published.
    for name,pin in (BASE,HIST,S05):
        req(g.digest(downloads/name)==pin,'historical ledger input '+name)
    selected=set();by_sheet=collections.Counter()
    specs=((BASE[0],'selected/historical_macro_cells.csv.gz',g.EXPORTS['historical_macro'][1],36074,'parent_sha256','workbook_sha256'),
           (BASE[0],'selected/historical_tourism.csv.gz',g.EXPORTS['historical_tourism'][1],1174,'parent_sha','workbook_sha'),
           (HIST[0],'historical_supplement.csv.gz','5f28b0fa4cc75ac3c9f2317d67e3566b52905eadf1a7c4a12a9bde9728e5884c',42510,'parent_sha256','workbook_sha256'))
    for archive,member,pin,count,parent,wb in specs:
        with zipfile.ZipFile(downloads/archive) as z:
            data=z.read(member)
        req(g.sha(data)==pin,'selected export SHA '+member)
        c=0
        with gzip.GzipFile(fileobj=io.BytesIO(data)) as gz,io.TextIOWrapper(gz,encoding='utf-8',newline='') as t:
            for r in csv.DictReader(t):
                key=(r[parent],r[wb],r['member'],r['sheet'],int(r['row']),int(r['column']))
                req(key not in selected,'duplicate selected historical coordinate')
                selected.add(key);by_sheet[key[:4]]+=1;c+=1
        req(c==count,'selected export census '+member)
    req(len(selected)==79758,'historical selected total')
    with zipfile.ZipFile(downloads/S05[0]) as z:
        profile=json.loads(z.read('historical/historical_profile.json'));data=z.read('historical/historical_cells.jsonl.gz')
    req(g.sha(data)==profile['cells_sha256'] and len(profile['workbooks'])==113,'historical profile pin')
    sheets={}
    for w in profile['workbooks']:
        req(w['status']=='PROFILED','unprofiled workbook')
        for s in w['sheets']:
            key=(w['parent_sha256'],w['workbook_sha256'],w['member'],s['sheet'])
            req(key not in sheets,'duplicate sheet')
            sheets[key]={'family':w['family'],'parent_sha256':key[0],'workbook_sha256':key[1],
                'member':key[2],'sheet':key[3],'rows':s['rows'],'cols':s['cols'],
                'type_counts':s['counts'],'physical_nonempty':sum(s['counts'].values()),
                'selected_positions':by_sheet[key],'heading_hints':[]}
    observed=collections.Counter();coords=set();hits=0
    with gzip.GzipFile(fileobj=io.BytesIO(data)) as gz:
        for line in gz:
            c=json.loads(line);key=(c['parent_sha256'],c['workbook_sha256'],c['member'],c['sheet'])
            q=sheets[key];rc=(*key,c['row'],c['col'])
            req(rc not in coords and 1<=c['row']<=q['rows'] and 1<=c['col']<=q['cols'],'historical physical coordinate')
            coords.add(rc);observed[key]+=1;hits+=rc in selected
            v=c['value']
            if c['row']<=5 and c['col']<=5 and isinstance(v,str) and v.strip() and len(q['heading_hints'])<5:
                q['heading_hints'].append({'row':c['row'],'col':c['col'],'text':' '.join(v.split())[:180]})
    req(len(sheets)==526 and len(coords)==368779 and hits==len(selected),'historical exact selected/physical coverage')
    for key,q in sheets.items():
        req(observed[key]==q['physical_nonempty'],'historical sheet census')
        q['unselected_nonempty']=q['physical_nonempty']-q['selected_positions']
        q['disposition']='PARTIAL_SELECTION_REVIEW' if q['selected_positions'] else 'UNSELECTED_SHEET_REVIEW'
    write(out/'historical_sheet_inventory.json',{'status':'HISTORICAL_SHEET_INVENTORY_PASS_REVIEW_REQUIRED',
        'workbooks':113,'sheets':526,'physical_nonempty':len(coords),'selected_positions':hits,
        'unselected_nonempty':len(coords)-hits,'selected_sheets':sum(q['selected_positions']>0 for q in sheets.values()),
        'scope':'Counts include labels, titles and axes; unselected cells are not automatically missing facts. No new extraction or publication authorization.',
        'rows':list(sheets.values())})
    print('HISTORICAL_SHEET_INVENTORY_PASS',113,526,len(coords),hits,flush=True)

def sql_gate(repo,entries,inputs,sources,paths,out,prior,full_scope,hicp_rows,gdp_rows,HICP,GDP):
    import pyodbc
    req(g.docker('info','--format','{{.OSType}}')=='linux','Linux Docker required')
    image=g.docker('image','inspect',g.IMAGE,'--format','{{.Id}}')
    req(image==prior['image'],'SQL image differs from prior proof')
    req('ODBC Driver 18 for SQL Server' in pyodbc.drivers(),'ODBC 18')
    name='wds-cat4-bounded-'+secrets.token_hex(6);pwd='Wds!'+secrets.token_urlsafe(24)+'9a'
    env=os.environ.copy();env['MSSQL_SA_PASSWORD']=pwd
    conn=None;created=False;reports=[];failures={}
    def guard():
        free=min(shutil.disk_usage(p).free for p in paths);req(free>=12*GIB,'host disk guard')
        req(int(g.docker('exec',name,'df','-Pk','/var/opt/mssql').splitlines()[-1].split()[3])*1024>=12*GIB,'Docker disk guard')
        return free
    def check_schema():
        cur=conn.cursor()
        req(f.scalar(cur,'SELECT DB_NAME()')==DB,'scratch database identity')
        objects=[tuple(r) for r in cur.execute("SELECT name,type_desc FROM sys.objects WHERE schema_id=SCHEMA_ID('wds') ORDER BY name,type_desc")]
        req(schema_signature(objects)==schema_signature(prior['objects']),'numbered schema signature changed')
        req(f.scalar(cur,'SELECT COUNT(*) FROM sys.foreign_keys WHERE is_disabled=1 OR is_not_trusted=1')==0,'FK trust')
        req(f.scalar(cur,'SELECT COUNT(*) FROM sys.check_constraints WHERE is_disabled=1 OR is_not_trusted=1')==0,'CHECK trust')
        req(f.scalar(cur,"SELECT COUNT(*) FROM sys.objects WHERE schema_id=SCHEMA_ID('cat4_stage')")==0,'staging residue')
        conn.commit()
    def reset_native():
        # This connection is to a new disposable container and DB only.
        conn.rollback();cur=conn.cursor()
        req(f.scalar(cur,'SELECT DB_NAME()')==DB,'refuse reset outside scratch database')
        req(f.scalar(cur,"SELECT COUNT(*) FROM sys.objects WHERE schema_id=SCHEMA_ID('cat4_stage')")==0,'staging residue before reset')
        for view in ('v_cat4_euro_numeric_native','v_cat4_istat_numeric_native'):
            cur.execute('DROP VIEW wds.'+view)
        for table in NATIVE_TABLES:cur.execute('DROP TABLE wds.'+table)
        cur.execute('DROP SCHEMA cat4_stage')
        for stmt in n.DDL:cur.execute(stmt)
        conn.commit();check_schema()
        req(f.scalar(conn.cursor(),'SELECT COUNT(*) FROM wds.cat4_native_scopes')==0,'reset not empty')
        conn.commit()
    def hicp_scope(inp,work,path):
        _,raw=n.b.partition(inp['path'],inp['qa'],work/'parts',limit=MAX_POSITIONS)
        parts=[{'path':x['path'],'qa':x['qa'],'first':x['first_row'],'last':x['last_row'],'sha256':x['sha256']} for x in raw]
        meta=n.scope_meta(inp,parts,'FULL');batch_census(parts,meta)
        req(len(parts)>1,'HICP isolated batch gate expects multiple batches')
        req(g.digest(inp['path'])==inp['pin'],'HICP input changed')
        q={'scope':inp['code'],'provider':'Eurostat','scope_key':meta[0],'input_sha256':inp['pin'],
           'series':meta[8],'numeric':meta[9],'missing':meta[10],'batches':[],'status':'PARTIAL',
           'full_matrix_sha256':inp['qa']['matrix_sha256'],'mode':'EXHAUSTIVE_ISOLATED_CANONICAL_BATCHES',
           'simultaneous_scope_persistence':False}
        comparisons=[]
        for no,part in enumerate(parts,1):
            guard();req(g.digest(part['path'])==part['sha256'],'HICP partition pin')
            print('HICP_CANONICAL_BATCH_START',inp['code'],no,len(parts),flush=True)
            a=n.load_batch(conn,inp,sources[inp['source']],meta,no,part,guard)
            req(a['inserted']>0 and a['physical_rows']['cat4_euro_numeric']==part['qa']['counts']['numeric'],'HICP canonical batch census')
            b=n.load_batch(conn,inp,sources[inp['source']],meta,no,part,guard)
            req(b['inserted']==0 and b['physical_rows']==a['physical_rows'],'HICP committed replay')
            cur=conn.cursor()
            req(f.scalar(cur,'SELECT COUNT(*) FROM wds.cat4_native_batches')==1,'isolated HICP batch census')
            req(f.scalar(cur,'SELECT COUNT(*) FROM wds.cat4_native_scopes WHERE complete=1')==0,'partial HICP marked complete')
            req(f.scalar(cur,'SELECT COUNT_BIG(*) FROM wds.v_cat4_euro_numeric_native')==0,'partial HICP visible')
            conn.commit()
            if no==1:
                try:n.finish(conn,meta,parts[0]['first'])
                except ValueError as ex:req('complete scope census' in str(ex),'unexpected incomplete error')
                else:raise AssertionError('partial HICP activation accepted')
            comparisons.extend(hicp_rows(conn,inp,q,incomplete=True,allow_empty=True))
            conn.commit();check_schema()
            q['batches'].append({'batch':no,'first':part['first'],'last':part['last'],
                'partition_sha256':part['sha256'],'matrix_sha256':part['qa']['matrix_sha256'],
                'series':part['qa']['series'],'numeric':part['qa']['counts']['numeric'],
                'missing':part['qa']['counts']['missing'],'first_load':a,'replay':b,'partial_invisible':'PASS'})
            write(path,q);reset_native()
            print('HICP_CANONICAL_BATCH_PASS',inp['code'],no,len(parts),flush=True)
        req(comparisons and len({tuple(x[:3]) for x in comparisons})==len(comparisons),'HICP aggregate semantic key census')
        req(len(q['batches'])==len(parts) and all(sum(b[k] for b in q['batches'])==q[k] for k in ('series','numeric','missing')),'HICP complete batch coverage')
        write(out/(inp['code']+'_comparison.json'),sorted(comparisons))
        q.update(status='FULL_CANONICAL_BATCH_COVERAGE_PASS',repeat_zero='PASS',partial_activation_rejected='PASS')
        return q
    def save():
        write(out/'remaining_scope_qa.json',{'status':'ALL_REQUESTED_SCOPES_PASS' if not failures and len(reports)==len(inputs) else 'PARTIAL',
            'requested':[x['code'] for x in inputs],'passed':[x['scope'] for x in reports],'failures':failures,
            'numeric':sum(x['numeric'] for x in reports),'missing':sum(x['missing'] for x in reports),'series':sum(x['series'] for x in reports),
            'istat_full_scopes':sum(x['provider']=='ISTAT' for x in reports),
            'hicp_full_batch_coverage':sum(x['provider']=='Eurostat' for x in reports),
            'scope':'Complete ISTAT scopes individually; exhaustive HICP canonical batch coverage with full original scope metadata and partial invisibility. No simultaneous HICP/whole-category persistence.'})
    try:
        g.docker('run','-d','--name',name,'--label','wds.cat4.remaining.bounded=true','--memory','3g','--cpus','2',
            '-e','ACCEPT_EULA=Y','-e','MSSQL_PID=Developer','-e','MSSQL_SA_PASSWORD','-e','MSSQL_MEMORY_LIMIT_MB=2048',
            '-p','127.0.0.1::1433',image,env=env);created=True
        port=g.docker('port',name,'1433/tcp').rsplit(':',1)[1];req(port.isdigit(),'SQL port');end=time.monotonic()+240
        while time.monotonic()<end:
            try:conn=pyodbc.connect(f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes;DATABASE=master',timeout=3,autocommit=True);break
            except pyodbc.Error:time.sleep(3)
        req(conn is not None,'SQL startup');guard();cur=conn.cursor()
        req(f.scalar(cur,"SELECT CONVERT(varchar(128),SERVERPROPERTY('ProductVersion'))")==prior['version'],'SQL version pin')
        cur.execute("CREATE DATABASE WDS_cat4_remaining ON PRIMARY (NAME=WDS_cat4_remaining,FILENAME='/var/opt/mssql/data/WDS_cat4_remaining.mdf',SIZE=64MB,FILEGROWTH=64MB,MAXSIZE=2048MB) LOG ON (NAME=WDS_cat4_remaining_log,FILENAME='/var/opt/mssql/data/WDS_cat4_remaining_log.ldf',SIZE=64MB,FILEGROWTH=64MB,MAXSIZE=1024MB)")
        cur.execute('ALTER DATABASE WDS_cat4_remaining SET RECOVERY SIMPLE');cur.execute('USE WDS_cat4_remaining');conn.autocommit=False
        cur.execute('SET XACT_ABORT ON')
        for info,batches in entries:
            for batch in batches:
                cur.execute(batch)
                while cur.nextset():pass
        conn.commit();check_schema();print('REMAINING_NUMBERED_SCHEMA_PASS',len(entries),flush=True)
        for inp in inputs:
            guard();code=inp['code'];path=out/(code+'_scope.json')
            try:
                with tempfile.TemporaryDirectory(prefix='cat4-remain-',dir=out) as tmp:
                    if inp['provider']=='Eurostat':
                        req(code in HICP,'unexpected Eurostat scope')
                        q=hicp_scope(inp,Path(tmp),path)
                    else:
                        q=full_scope(conn,inp,sources[inp['source']],Path(tmp),guard,path)
                        if code in GDP:write(out/(code+'_comparison.json'),gdp_rows(conn,q))
                        conn.commit();reset_native()
                check_schema();q['schema_signature_unchanged']=True;q['free_bytes']=guard();write(path,q);reports.append(q)
                print('REMAINING_SCOPE_PASS',code,q['series'],q['numeric'],q['missing'],q['status'],flush=True)
            except Exception as ex:
                failures[code]=str(ex);print('REMAINING_SCOPE_ERROR',code,str(ex),flush=True);save()
                reset_native();guard()
            save()
        return reports,failures
    finally:
        try:
            if conn is not None:conn.close()
        finally:
            if created:g.docker('rm','-f','-v',name)

def selftest():
    a=[['alpha','USER_TABLE'],['FK_random','FOREIGN_KEY_CONSTRAINT']]
    b=[['alpha','USER_TABLE'],['FK_other','FOREIGN_KEY_CONSTRAINT']]
    req(schema_signature(a)==schema_signature(b),'constraint signature fixture')
    req(schema_signature(a)!=schema_signature(b+[b[-1]]),'constraint multiplicity fixture')
    parts=[{'first':2,'last':3,'qa':{'series':2,'counts':{'numeric':4,'missing':2}}},
           {'first':4,'last':4,'qa':{'series':1,'counts':{'numeric':2,'missing':1}}}]
    meta=(None,)*7+(2,3,6,3)
    batch_census(parts,meta)
    try:batch_census(parts,(None,)*7+(2,3,7,3))
    except ValueError:pass
    else:raise AssertionError('bad aggregate accepted')
    print('BOUNDED_HELPER_SELF_TEST_PASS',flush=True)
