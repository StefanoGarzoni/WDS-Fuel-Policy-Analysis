#!/usr/bin/env python3
"""Remaining canonical native scopes: isolated full scope SQL, bounded semantics and receipt ledger."""
import argparse, collections, datetime as dt, json, os, re, secrets, shutil, subprocess, tempfile, time, zipfile
from decimal import Decimal
from pathlib import Path
import run_cat4_numbered_full_gate as f
import run_cat4_canonical_native_gate as n
import run_cat4_doc_oil_gate as g
import prepare_cat4_handoff as handoff
import cat4_remaining_bounded as bounded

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

def hicp_rows(conn,inp,report,incomplete=False,allow_empty=False):
    code=inp['code'];classification='TOTAL' if code=='prc_hicp_minr' else 'CP00'
    req(inp['header']['dimensions']==['freq','unit','coicop18' if code=='prc_hicp_minr' else 'coicop','geo'],'HICP classification dimensions')
    cur=conn.cursor();rows={}
    sql="""SELECT native_key,raw_period,raw_token,projected
        FROM wds.v_cat4_euro_numeric_native WHERE scope_key=?
        AND geo IN ('IT','DE','FR','ES') AND CONVERT(varchar(512),native_key) LIKE ?"""
    if incomplete:
        sql="""SELECT s.native_key,a.raw_period,v.raw_token,v.projected
            FROM wds.cat4_euro_numeric v
            JOIN wds.cat4_native_scopes f ON f.scope_id=v.scope_id
            JOIN wds.cat4_euro_series s ON s.scope_id=v.scope_id AND s.batch_no=v.batch_no AND s.row_id=v.row_id
            JOIN wds.cat4_euro_axis a ON a.scope_id=v.scope_id AND a.batch_no=v.batch_no AND a.pos=v.pos
            WHERE f.scope_key=? AND f.complete=0 AND s.geo IN ('IT','DE','FR','ES')
            AND CONVERT(varchar(512),s.native_key) LIKE ?"""
    for key,period,token,projected in cur.execute(sql,report['scope_key'],'%,'+classification+',%'):
        freq,unit,cl,geo=bytes(key).decode('utf-8').split(',')
        period=bytes(period).decode('utf-8').strip()
        raw=bytes(token).decode('utf-8').split()
        req(freq=='M' and cl==classification and geo in COUNTRIES and re.fullmatch(r'\d{4}-(0[1-9]|1[0-2])',period),'HICP native key')
        value=Decimal(raw[0]);req(projected==value,'HICP SQL projection')
        k=(unit,geo,period);req(k not in rows,'HICP duplicate key');rows[k]=(str(value),' '.join(raw[1:]))
    req(rows or allow_empty,'HICP selected rows missing')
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
    return bounded.sql_gate(repo,entries,inputs,sources,paths,out,prior,full_scope,hicp_rows,gdp_rows,HICP,GDP)

def selftest():
    a=[['I15','IT','2019-01','100',''],['I15','IT','2020-01','101','p']]
    b=[['I15','IT','2019-01','100.0',''],['I15','IT','2020-01','101.1','p']]
    q=hicp_metrics(a,b)
    req(q['common_numeric']==2 and q['equal_numeric']==1 and q['different_numeric_study_period']==1 and Decimal(q['max_absolute_difference'])==Decimal('.1'),'HICP fixture')
    q=gdp_metrics([['k','2019-Q1','10',[],[]]],[['k','2019-Q1','10',[['NOTE','x']],[]]])
    req(q=={'common':1,'equal_numeric':1,'exact_payload':0},'GDP fixture')
    bounded.selftest()
    print('REMAINING_SELF_TEST_PASS',flush=True)

def main(a):
    selftest()
    out=a.downloads/('WDS_CAT4_REMAINING_BOUNDED_'+dt.datetime.now().strftime('%Y%m%d-%H%M%S-%f'));out.mkdir()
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
        for key,action in (
            ('residual_inventory',lambda:residual(a.repo,a.downloads,out)),
            ('historical_inventory',lambda:bounded.sheet_inventory(a.downloads,out)),
            ('archive_previous',lambda:write(out/'previous_evidence_publication.json',handoff.publish_evidence(a.repo,a.downloads,a.publish_head,files={PREVIOUS[0]:PREVIOUS[1]})))):
            try:action();gates[key]='PASS'
            except Exception as ex:
                gates[key]='FAIL';write(out/(key+'_error.json'),{'error':str(ex)});print('INDEPENDENT_GATE_ERROR',key,str(ex),flush=True)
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
    status='CAT4_REMAINING_BOUNDED_OWNER_PASS_REVIEW_PENDING' if error is None and len(gates)==8 and set(gates.values())=={'PASS'} else 'CAT4_REMAINING_BOUNDED_PARTIAL'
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
