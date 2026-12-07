#!/usr/bin/env python3
"""Remaining canonical native scopes: isolated full scope SQL, bounded semantics and receipt ledger."""
import argparse, collections, datetime as dt, json, os, re, secrets, shutil, subprocess, tempfile, time, zipfile
from decimal import Decimal
from pathlib import Path
import run_cat4_numbered_full_gate as f
import run_cat4_canonical_native_gate as n
import run_cat4_doc_oil_gate as g
import prepare_cat4_handoff as handoff

req=g.req
write=g.write
GIB=1024**3
PREVIOUS=('WDS_CAT4_NUMBERED_FULL_20261207-150422-273832_EVIDENCE.zip','eb54fbaf3ee4e029a7b250c827f6f2394d4a94063144b14b85a9c2348163ea84')
CLOSURE=('WDS_CAT4_CLOSURE_REVIEW_20261206-210954-341144_EVIDENCE.zip','16fe07e14fc2c37106e99431eb08f3e89b98f5bb4690fbc6e0169c6bea467f85')
HICP=('prc_hicp_manr','prc_hicp_midx','prc_hicp_mmor','prc_hicp_mv12r','prc_hicp_minr')
GDP=('gdp_quarterly','resources_uses_quarterly')
COUNTRIES=('IT','DE','FR','ES')
PREFIX='01-data-collection/socioeconomic-demand/'
BASE='15cbc4cafbb5389ee938cd5e47afc10a4316608b'

def repo_json(repo,path):
    return json.loads(subprocess.check_output(['git','-C',str(repo),'cat-file','blob',BASE+':'+PREFIX+path]))

def previous(downloads):
    with n.evidence(downloads,PREVIOUS) as z:
        a=json.loads(z.read('gate_report.json'))
        req(a['status']=='CAT4_NUMBERED_FULL_OWNER_PASS_REVIEW_PENDING' and set(a['gates'].values())=={'PASS'} and len(a['gates'])==4,'prior gate')
        req(set(z.namelist())=={'gate_report.json'}|{x['path'] for x in a['outputs']},'prior inventory')
        for x in a['outputs']:
            data=z.read(x['path'])
            req(len(data)==x['bytes'] and g.sha(data)==x['sha256'],'prior member '+x['path'])
        q=json.loads(z.read('full_scope_qa.json'))
        req(q['status']=='CAT4_SEVEN_FULL_CANONICAL_SCOPES_PASS' and q['schema_unchanged'] and {x['scope'] for x in q['scopes']}==set(f.SCOPES),'prior scope census')
        return json.loads(z.read('numbered_schema_qa.json'))

def residual(repo,downloads,out):
    with n.evidence(downloads,CLOSURE) as z:
        inv=json.loads(z.read('source_inventory.json'))
        receipts=json.loads(z.read('acquisition_receipts.json'))
        docs=json.loads(z.read('document_review.json'))
        req(json.loads(z.read('review_status.json'))['status']=='CAT4_CLOSURE_REVIEW_PASS','closure review')
    with n.evidence(downloads,n.OPEN) as z:
        pub=json.loads(z.read('publication_report.json'))['inventory']
    with n.evidence(downloads,n.ROAD) as z:
        rr=json.loads(z.read('road_rights_review.json'))
    road=repo_json(repo,'road_publication_20261207.json')
    s03=repo_json(repo,'economic-controls/publication_s03.json')
    remote=json.loads(subprocess.check_output(['gh','api','repos/'+n.REPO+'/releases/tags/'+s03['tag']]))
    req(remote['id']==s03['release_id'] and not remote['draft'],'S03 release identity')
    assets={a['name']:a for a in remote['assets']}
    for a in s03['assets']:
        x=assets[a['name']]
        req(x['id']==a['id'] and x['size']==a['size_bytes'] and x['digest']=='sha256:'+a['sha256'] and x['state']=='uploaded','S03 asset identity')
    by=collections.defaultdict(list)
    failed=[]
    for a,items in receipts.items():
        for rid,x in items.items():
            item={'archive':a,'receipt':rid,'path':x.get('path'),'url':x.get('url'),'family':x.get('family'),'kind':x.get('kind'),'bytes':x.get('size_bytes')}
            if x['status']=='OK':
                by[x['sha256']].append(item)
            else:
                failed.append({**item,'status':x['status']})
    req(len(inv)==165 and len(by)==137 and len(failed)==16 and sum(map(len,by.values()))==149,'acquisition census')
    req({x['sha256'] for x in inv if x['status']=='OK'}==set(by),'prior receipt identity')
    current=set(pub['raw_objects'])|{x['sha256'] for x in road['raw_members'].values()}
    covered=current&set(by)
    anas=set(pub['excluded_quarantine_sha256'])
    hold={x['sha256'] for x in rr.values() if x['status']=='HOLD_NOTICE_REVIEW'}
    req(len(current)==83 and len(covered)==81 and len(anas)==9 and len(hold)==2 and not (covered&(anas|hold)) and not (anas&hold),'published/held partition')
    early={h for h,rs in by.items() if any(x['archive'] in ('economic','employment') for x in rs)}
    req(len(early)==47,'S03 receipt membership')
    triage={x['sha256']:x for x in docs}
    rows=[]
    for h,rs in sorted(by.items()):
        if h in covered: status='SELECTED_REMOTE_RAW'
        elif h in anas: status='RIGHTS_HOLD_ANAS'
        elif h in hold: status='RIGHTS_HOLD_CNIT'
        elif h in early: status='EARLIER_S03_RAW_REMOTE_SCOPE_REVIEW'
        else: status='UNSELECTED_MATERIAL_REVIEW_REQUIRED'
        d=triage.get(h,{})
        rows.append({'sha256':h,'disposition':status,'receipts':rs,'review':{'status':d.get('status'),'pages':d.get('pages'),'candidate_page_numbers':[x['page'] for x in d.get('candidate_pages',[])],'archive_members':d.get('members',[]),'textless_pages':d.get('textless_pages')}})
    counts=dict(collections.Counter(x['disposition'] for x in rows))
    req(counts=={'SELECTED_REMOTE_RAW':81,'RIGHTS_HOLD_ANAS':9,'RIGHTS_HOLD_CNIT':2,'EARLIER_S03_RAW_REMOTE_SCOPE_REVIEW':8,'UNSELECTED_MATERIAL_REVIEW_REQUIRED':37},'residual disposition census')
    write(out/'residual_inventory_qa.json',{'status':'RESIDUAL_INVENTORY_PASS_REVIEW_REQUIRED','counts':counts,'rows':rows,'failed_receipts':failed,'frozen_oil_outside_acquisition':sorted(current-set(by)),'scope':'Inventory only; raw publication is not proof of semantic selection; no rights-held bytes or document text exported.'})
    print('RESIDUAL_INVENTORY_PASS',counts,flush=True)

def hicp_rows(conn,inp,report):
    code=inp['code'];classification='TOTAL' if code=='prc_hicp_minr' else 'CP00'
    req(inp['header']['dimensions']==['freq','unit','coicop18' if code=='prc_hicp_minr' else 'coicop','geo'],'HICP classification dimensions')
    cur=conn.cursor();rows={}
    sql="""SELECT native_key,raw_period,raw_token,projected
        FROM wds.v_cat4_euro_numeric_native WHERE scope_key=?
        AND geo IN ('IT','DE','FR','ES') AND CONVERT(varchar(512),native_key) LIKE ?"""
    for key,period,token,projected in cur.execute(sql,report['scope_key'],'%,'+classification+',%'):
        freq,unit,cl,geo=bytes(key).decode('utf-8').split(',')
        period=bytes(period).decode('utf-8').strip()
        raw=bytes(token).decode('utf-8').split()
        req(freq=='M' and cl==classification and geo in COUNTRIES and re.fullmatch(r'\d{4}-(0[1-9]|1[0-2])',period),'HICP native key')
        value=Decimal(raw[0]);req(projected==value,'HICP SQL projection')
        k=(unit,geo,period);req(k not in rows,'HICP duplicate key');rows[k]=(str(value),' '.join(raw[1:]))
    req(rows,'HICP selected rows missing')
    return [[*k,*v] for k,v in sorted(rows.items())]

def hicp_metrics(old,new):
    a={tuple(r[:3]):(Decimal(r[3]),r[4]) for r in old};b={tuple(r[:3]):(Decimal(r[3]),r[4]) for r in new}
    req(len(a)==len(old) and len(b)==len(new),'HICP duplicate comparison key')
    keys=sorted(a.keys()&b.keys());req(keys,'HICP common census')
    diffs=[abs(a[k][0]-b[k][0]) for k in keys]
    study=[k for k in keys if '2019-01'<=k[2]<='2025-12']
    return {'common_numeric':len(keys),'equal_numeric':sum(d==0 for d in diffs),'equal_numeric_and_flag':sum(a[k]==b[k] for k in keys),'max_absolute_difference':str(max(diffs)),'common_study_period':len(study),'different_numeric_study_period':sum(a[k][0]!=b[k][0] for k in study)}

def gdp_rows(conn,report):
    out=[]
    sql="""SELECT dimension_key,period,raw_value,series_attrs,obs_attrs,projected
        FROM wds.v_cat4_istat_numeric_native WHERE scope_key=? AND dimension_key LIKE '%"B1GQ_B_W2_S1"%'"""
    for key,period,raw,sa,oa,projected in conn.cursor().execute(sql,report['scope_key']):
        dims=json.loads(key);req(dict(dims).get('DATA_TYPE_AGGR')=='B1GQ_B_W2_S1','GDP measure')
        req(Decimal(raw)==projected,'GDP SQL projection')
        out.append([key,period,raw,json.loads(sa),json.loads(oa)])
    req(out and len({tuple(x[:2]) for x in out})==len(out),'GDP selected key census')
    return sorted(out,key=lambda x:x[:2])

def gdp_metrics(a,b):
    a={tuple(x[:2]):x[2:] for x in a};b={tuple(x[:2]):x[2:] for x in b}
    common=a.keys()&b.keys()
    return {'common':len(common),'equal_numeric':sum(Decimal(a[k][0])==Decimal(b[k][0]) for k in common),'exact_payload':sum(a[k]==b[k] for k in common)}

def semantic(repo,out,selected):
    result={}
    if set(HICP)<=set(selected):
        frozen=repo_json(repo,'hicp_all_items_r3_qa.json')
        current=json.loads((out/(HICP[-1]+'_comparison.json')).read_bytes())
        q=[]
        for expected in frozen['comparisons']:
            code=expected['code'];old=json.loads((out/(code+'_comparison.json')).read_bytes());got=hicp_metrics(old,current)
            for k,v in got.items():
                req((Decimal(v)==Decimal(expected[k]) if k=='max_absolute_difference' else v==expected[k]),'HICP frozen comparison '+code+' '+k)
            q.append({'code':code,**got})
        result['hicp']={'status':'SQL_EXTRACTED_COMPARISON_PASS_NO_SPLICE','comparisons':q}
    if set(GDP)<=set(selected):
        a,b=[json.loads((out/(x+'_comparison.json')).read_bytes()) for x in GDP]
        got=gdp_metrics(a,b);expected=repo_json(repo,'quarterly_accounts_qa.json')['totals']
        req(got==expected,'GDP frozen comparison')
        result['gdp']={'status':'SQL_EXTRACTED_COMPARISON_PASS_NO_MERGE',**got}
    write(out/'semantic_qa.json',{'status':'BOUNDED_SEMANTIC_COMPARISONS_PASS' if len(result)==2 else 'PARTIAL_SCOPE_COMPARISONS',**result,'rule':'Separate classifications, units, editions and vintages; comparisons do not authorize a splice or merged fact. No release-time inference.'})
    print('SEMANTIC_COMPARISON',list(result),flush=True)

def full_scope(conn,inp,source,work,guard,out):
    req(g.digest(inp['path'])==inp['pin'],'input changed')
    parts=n.plan(inp,work,'FULL');meta=n.scope_meta(inp,parts,'FULL')
    q={'scope':inp['code'],'provider':inp['provider'],'scope_key':meta[0],'input_sha256':inp['pin'],'series':meta[8],'numeric':meta[9],'missing':meta[10],'batches':[],'status':'PARTIAL'}
    for no,part in enumerate(parts,1):
        print('REMAINING_BATCH_START',inp['code'],no,len(parts),flush=True)
        a=n.load_batch(conn,inp,source,meta,no,part,guard)
        req(a['inserted']>0,'fresh insert zero')
        b=n.load_batch(conn,inp,source,meta,no,part,guard)
        req(b['inserted']==0 and b['physical_rows']==a['physical_rows'],'committed replay')
        q['batches'].append({'batch':no,'first':part['first'],'last':part['last'],'first_load':a,'replay':b})
        write(out,q)
        print('REMAINING_BATCH_PASS',inp['code'],no,len(parts),flush=True)
    n.finish(conn,meta,parts[0]['first'])
    cur=conn.cursor()
    view='wds.v_cat4_euro_numeric_native' if inp['provider']=='Eurostat' else 'wds.v_cat4_istat_numeric_native'
    req(f.scalar(cur,'SELECT COUNT_BIG(*) FROM '+view+' WHERE scope_key=?',meta[0])==meta[9],'visible numeric census')
    req(f.scalar(cur,"SELECT COUNT(*) FROM wds.cat4_native_scopes WHERE complete=1 AND mode='FULL'")==1,'complete isolated scope')
    conn.commit();q['status']='FULL_CANONICAL_SCOPE_PASS';q['repeat_zero']='PASS';return q

def sql_gate(repo,entries,inputs,sources,paths,out,prior):
    import pyodbc
    req(g.docker('info','--format','{{.OSType}}')=='linux','Linux Docker required')
    image=g.docker('image','inspect',g.IMAGE,'--format','{{.Id}}')
    req(image==prior['image'],'SQL image differs from prior proof')
    req('ODBC Driver 18 for SQL Server' in pyodbc.drivers(),'ODBC 18')
    name='wds-cat4-remain-'+secrets.token_hex(6);pwd='Wds!'+secrets.token_urlsafe(24)+'9a';env=os.environ.copy();env['MSSQL_SA_PASSWORD']=pwd
    conn=None;created=False;reports=[];failures={}
    def guard():
        free=min(shutil.disk_usage(p).free for p in paths);req(free>=12*GIB,'host disk guard')
        req(int(g.docker('exec',name,'df','-Pk','/var/opt/mssql').splitlines()[-1].split()[3])*1024>=12*GIB,'Docker disk guard');return free
    def objects(cur):
        return [list(r) for r in cur.execute("SELECT name,type_desc FROM sys.objects WHERE schema_id=SCHEMA_ID('wds') ORDER BY name,type_desc")]
    def check_schema(cur):
        req(objects(cur)==prior['objects'],'numbered schema objects changed')
        req(f.scalar(cur,'SELECT COUNT(*) FROM sys.foreign_keys WHERE is_disabled=1 OR is_not_trusted=1')==0,'FK trust')
        req(f.scalar(cur,'SELECT COUNT(*) FROM sys.check_constraints WHERE is_disabled=1 OR is_not_trusted=1')==0,'CHECK trust')
        req(f.scalar(cur,"SELECT COUNT(*) FROM sys.objects WHERE schema_id=SCHEMA_ID('cat4_stage')")==0,'staging residue')
    try:
        g.docker('run','-d','--name',name,'--label','wds.cat4.remaining=true','--memory','3g','--cpus','2','-e','ACCEPT_EULA=Y','-e','MSSQL_PID=Developer','-e','MSSQL_SA_PASSWORD','-e','MSSQL_MEMORY_LIMIT_MB=2048','-p','127.0.0.1::1433',image,env=env);created=True
        port=g.docker('port',name,'1433/tcp').rsplit(':',1)[1];end=time.monotonic()+240
        while time.monotonic()<end:
            try:conn=pyodbc.connect(f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes;DATABASE=master',timeout=3,autocommit=True);break
            except pyodbc.Error:time.sleep(3)
        req(conn is not None,'SQL startup')
        req(f.scalar(conn.cursor(),"SELECT CONVERT(varchar(128),SERVERPROPERTY('ProductVersion'))")==prior['version'],'SQL version pin')
        for inp in inputs:
            guard();code=inp['code'];path=out/(code+'_scope.json');db_created=False
            try:
                cur=conn.cursor()
                cur.execute("CREATE DATABASE WDS_cat4_remaining ON PRIMARY (NAME=WDS_cat4_remaining,FILENAME='/var/opt/mssql/data/WDS_cat4_remaining.mdf',SIZE=64MB,FILEGROWTH=64MB,MAXSIZE=2048MB) LOG ON (NAME=WDS_cat4_remaining_log,FILENAME='/var/opt/mssql/data/WDS_cat4_remaining_log.ldf',SIZE=64MB,FILEGROWTH=64MB,MAXSIZE=1024MB)")
                db_created=True
                cur.execute('ALTER DATABASE WDS_cat4_remaining SET RECOVERY SIMPLE');cur.execute('USE WDS_cat4_remaining');conn.autocommit=False
                cur.execute('SET XACT_ABORT ON')
                for info,batches in entries:
                    for batch in batches:
                        cur.execute(batch)
                        while cur.nextset():pass
                conn.commit();check_schema(cur)
                with tempfile.TemporaryDirectory(prefix='cat4-remain-',dir=out) as tmp:
                    q=full_scope(conn,inp,sources[inp['source']],Path(tmp),guard,path)
                check_schema(cur)
                if code in HICP:write(out/(code+'_comparison.json'),hicp_rows(conn,inp,q))
                if code in GDP:write(out/(code+'_comparison.json'),gdp_rows(conn,q))
                conn.commit();q['schema_unchanged']=True;q['free_bytes']=guard();write(path,q);reports.append(q)
                print('REMAINING_SCOPE_PASS',code,q['series'],q['numeric'],q['missing'],flush=True)
            except Exception as ex:
                failures[code]=str(ex);print('REMAINING_SCOPE_ERROR',code,str(ex),flush=True)
            finally:
                conn.rollback();conn.autocommit=True;cur=conn.cursor();cur.execute('USE master')
                if db_created:cur.execute('DROP DATABASE WDS_cat4_remaining')
            write(out/'remaining_scope_qa.json',{'status':'PARTIAL' if failures or len(reports)<len(inputs) else 'ALL_REQUESTED_SCOPES_PASS','requested':[x['code'] for x in inputs],'passed':[x['scope'] for x in reports],'failures':failures,'numeric':sum(x['numeric'] for x in reports),'missing':sum(x['missing'] for x in reports),'series':sum(x['series'] for x in reports),'scope':'One complete canonical scope per isolated database; no simultaneous whole-category or phase persistence.'})
        return reports,failures
    finally:
        try:
            if conn is not None:conn.close()
        finally:
            if created:g.docker('rm','-f','-v',name)

def selftest():
    a=[['I15','IT','2019-01','100',''],['I15','IT','2020-01','101','p']]
    b=[['I15','IT','2019-01','100.0',''],['I15','IT','2020-01','101.1','p']]
    q=hicp_metrics(a,b)
    req(q['common_numeric']==2 and q['equal_numeric']==1 and q['different_numeric_study_period']==1 and Decimal(q['max_absolute_difference'])==Decimal('.1'),'HICP fixture')
    q=gdp_metrics([['k','2019-Q1','10',[],[]]],[['k','2019-Q1','10',[['NOTE','x']],[]]])
    req(q=={'common':1,'equal_numeric':1,'exact_payload':0},'GDP fixture')
    print('REMAINING_SELF_TEST_PASS',flush=True)

def main(a):
    selftest()
    out=a.downloads/('WDS_CAT4_REMAINING_CANONICAL_'+dt.datetime.now().strftime('%Y%m%d-%H%M%S-%f'));out.mkdir()
    gates={};error=None;failures={};selected=[]
    try:
        prior=previous(a.downloads);gates['previous']='PASS'
        entries=f.plan(a.repo,a.publish_head);req([x[0] for x in entries]==prior['migrations'],'numbered plan differs from verified SQL');gates['migration_pins']='PASS'
        inputs,sources=n.read_inputs(a.repo,a.downloads,a.euro_cache,a.istat_cache)
        remaining=[x for x in inputs if x['code'] not in f.SCOPES]
        req(len(remaining)==23 and sum(x['provider']=='ISTAT' for x in remaining)==18 and {x['code'] for x in remaining if x['provider']=='Eurostat'}==set(HICP),'remaining input census')
        req(sum(x['qa']['unique']['numeric'] for x in remaining if x['provider']=='ISTAT')==4285171 and sum(x['qa']['counts']['numeric'] for x in remaining if x['provider']=='Eurostat')==40810752,'remaining numeric census')
        req(not a.scope or set(a.scope)<={x['code'] for x in remaining},'unknown scope')
        remaining=sorted([x for x in remaining if not a.scope or x['code'] in a.scope],key=lambda x:(x['provider']=='Eurostat',x['qa']['counts' if x['provider']=='Eurostat' else 'unique']['numeric']))
        selected=[x['code'] for x in remaining];gates['input_pins']='PASS'
        residual(a.repo,a.downloads,out);gates['residual_inventory']='PASS'
        write(out/'previous_evidence_publication.json',handoff.publish_evidence(a.repo,a.downloads,a.publish_head,files={PREVIOUS[0]:PREVIOUS[1]}));gates['archive_previous']='PASS'
        paths=[a.downloads,a.euro_cache,a.istat_cache]
        if os.name=='nt':
            backing=Path(os.environ['LOCALAPPDATA'])/'Docker/wsl/disk/docker_data.vhdx';req(backing.is_file(),'Docker VHDX');paths.append(backing.parent)
        req(all(shutil.disk_usage(p).free>=16*GIB for p in paths),'16 GiB start guard')
        reports,failures=sql_gate(a.repo,entries,remaining,sources,paths,out,prior)
        passed=[x['scope'] for x in reports]
        semantic(a.repo,out,passed);gates['semantic']='PASS' if set(HICP+GDP)<=set(passed) else 'PARTIAL'
        gates['sql']='PASS' if not failures and len(passed)==len(selected)==23 else 'PARTIAL'
    except Exception as ex:
        error=str(ex);print('GATE_ERROR',error,flush=True)
    status='CAT4_REMAINING_CANONICAL_OWNER_PASS_REVIEW_PENDING' if error is None and len(gates)==7 and set(gates.values())=={'PASS'} else 'CAT4_REMAINING_CANONICAL_PARTIAL'
    write(out/'gate_report.json',{'status':status,'error':error,'gates':gates,'requested':selected,'failures':failures,'runner_sha256':g.digest(Path(__file__)),'outputs':[{'path':p.name,'bytes':p.stat().st_size,'sha256':g.digest(p)} for p in sorted(out.iterdir()) if p.is_file()]})
    zp=out.with_name(out.name+'_EVIDENCE.zip')
    with zipfile.ZipFile(zp,'x',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(out.iterdir()):
            if p.is_file():z.write(p,p.name)
    with zipfile.ZipFile(zp) as z:req(z.testzip() is None,'ZIP CRC')
    print(status,'\nEVIDENCE:',zp,'\nSHA256:',g.digest(zp),flush=True)
    return 0 if status.endswith('REVIEW_PENDING') else 2

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--self-test',action='store_true');p.add_argument('--scope',action='append');p.add_argument('--publish-head')
    for k in ('repo','downloads','euro-cache','istat-cache'):p.add_argument('--'+k,type=Path)
    a=p.parse_args()
    if a.self_test:selftest()
    else:
        req(a.publish_head and all(getattr(a,k) is not None for k in ('repo','downloads','euro_cache','istat_cache')),'required arguments')
        raise SystemExit(main(a))
