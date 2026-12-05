#!/usr/bin/env python3
"""B03E1: integrated IEA baseline + supplements on the certified B03D database."""
import argparse, hashlib, json, os, re, shutil, subprocess, sys, time, types, zipfile
from pathlib import Path
from decimal import Decimal as D
DB='01-data-collection/database/'
M='01-data-collection/electric-mobility/'
TR=M+'global-ev-trends/'
AF=M+'vehicle-affordability/'
AREF='47b0372e0b7a7c5b09d270a336394820ffbdd783'
ABLOB='aab765cb6dc9449ff0c98a41bb115709e1a055d3'
DREF='b811cf99e515528e635c8ea6280a862e5d8e966d'
DBLOB='334306dd295031f7bdbab07a12b39b3b9072052e'
DEVID='1bed04c1a82a5ae3e4de26ecb882b959d4ee13d3742ff1616fcd60c1f0017f80'
ASSET_BLOB='f0f2c804b122936f4abb0825ace2f4d1cb7a8272'
TAGS={'iea-trends-supplement-20261202','iea-affordability-supplement-20261202'}
SID='ELECTRIC_MOBILITY__GLOBAL_EV_TRENDS'
AFF='ELECTRIC_MOBILITY__VEHICLE_AFFORDABILITY'
IDS={SID,AFF}
ADD={'data_sources':2,'source_snapshots':237,'iea_ev_observations':108874,'iea_chart_documents':33,'iea_chart_observations':1551,'iea_trend_supplement_documents':176,'iea_trend_supplement_cells':35051,'iea_affordability_supplement_documents':20,'iea_affordability_supplement_cells':985}
PRIOR_TOTAL=6115550
FINAL_TOTAL=6262479
TREND_VIEWS={'v_iea_ev_2025_vintage':16424,'v_iea_ev_legacy_supplement':5282,'v_iea_ev_model_assumptions':54,'v_iea_ev_periodic_supplement':12,'v_iea_trend_chart_native_positions':7968}
AFF_VIEWS={'v_iea_affordability_supplement_native_chart_positions':934,'v_iea_affordability_printed_claims':27,'v_iea_affordability_corrigendum_values':24,'v_iea_affordability_tco_country':27,'v_iea_affordability_trend_chart_references':624}
def req(ok,msg):
    if not ok: raise ValueError(msg)
def helper(repo,ref,name,pin):
    raw=subprocess.check_output(['git','-C',str(repo),'cat-file','blob',ref+':'+DB+name])
    req(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==pin,'helper blob '+name)
    m=types.ModuleType(name[:-3]);exec(compile(raw,name,'exec'),m.__dict__);return m
def read(p):return json.loads(Path(p).read_bytes())
def prior(a,p,st):
    req(a.sha(p)==DEVID,'B03D evidence SHA')
    with zipfile.ZipFile(p) as z:
        req(z.testzip() is None and len(z.namelist())==10 and len(set(z.namelist()))==10,'B03D ZIP')
        summary=json.loads(z.read('summary.json'));x=json.loads(z.read('final_census.json'));ck=json.loads(z.read('b03c_checkpoint.json'))
    req(summary['status']=='PASS' and all(v=='PASS' for v in summary['gates'].values()),'B03D PASS')
    req(x['counts']==x['expected'] and len(x['counts'])==64 and sum(x['counts'].values())==PRIOR_TOTAL,'B03D census')
    req(ck['database']==st['database'] and ck['container_id']==st['container_id'],'B03D identity')
    req(all(x['counts'][t]==0 for t in ADD if t not in ('data_sources','source_snapshots')),'IEA prior empty')
    return x
def stage(a,bare,ga,root):
    rows=[r for r in ga['files'] if r['path'].startswith((TR,AF))]
    actual={}
    for x in a.git(bare,'ls-tree','-r','-z',a.BASE,'--',TR,AF).split(b'\0'):
        if x:
            meta,path=x.split(b'\t',1);mode,kind,h=meta.decode().split();req(kind=='blob' and mode in ('100644','100755'),'tree entry');actual[path.decode()]=h
    req(rows and actual=={r['path']:r['blob'] for r in rows},'frozen IEA tree identity')
    for r in rows:
        p=root/r['path'];req(not r['lfs_pointer'] and p.resolve().is_relative_to(root.resolve()),'unsafe source path')
        raw=a.git(bare,'cat-file','blob',r['blob'])
        req(a.blob(raw)==r['blob'] and len(raw)==r['bytes'] and hashlib.sha256(raw).hexdigest()==r['sha256'],'source blob '+r['path'])
        p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw);req(a.sha(p)==r['sha256'],'readback '+r['path'])
    return {'files':len(rows),'bytes':sum(r['bytes'] for r in rows)}
def assets(a,repo,cache):
    raw=a.git(repo,'cat-file','blob',ASSET_BLOB);req(a.blob(raw)==ASSET_BLOB,'asset inventory')
    rr=[r for r in json.loads(raw)['assets'] if r['tag'] in TAGS];req(len(rr)==5,'IEA asset census')
    ar={};proof=[]
    for r in rr:
        p=cache/'releases'/r['tag']/r['name'];identity={k:r[k] for k in ('tag','asset_id','name','bytes','sha256')}
        req(read(p.with_name(p.name+'.receipt.json'))['identity']==identity and p.stat().st_size==r['bytes'] and a.sha(p)==r['sha256'],'cached asset '+r['name'])
        ar[r['name']]=p;proof.append(identity)
    return ar,proof
def run(script,*args):
    print('B03E1_REPLAY',script.name,flush=True)
    subprocess.run([sys.executable,'-B',str(script),*map(str,args)],check=True,cwd=script.parent)
def exact_exports(a,folder,contract,skip=()):
    for n,h in contract.items():
        if n not in skip:req(a.sha(folder/n)==h,'replay export '+n)
def equal_archive(archive,folder,expected_names):
    with zipfile.ZipFile(archive) as z:
        names=z.namelist();req(z.testzip() is None and len(set(names))==len(names),'normalized ZIP')
        for name in sorted(expected_names):
            f=folder/name
            hits=[n for n in names if n.rsplit('/',1)[-1]==f.name]
            req(len(hits)==1 and z.read(hits[0])==f.read_bytes(),'normalized archive member '+f.name)
def replay(a,root,ar,out):
    tr=root/TR;af=root/AF;ts=tr/'gap-recovery/supplement_20261202';fs=af/'gap-recovery/supplement_20261202'
    inputs=out/'iea_inputs';inputs.mkdir()
    tcontract=read(tr/'processed/sql_candidate_manifest.json');acontract=read(af/'processed/sql_candidate_manifest.json')
    for name,pin in {**tcontract['input_sha256'],**acontract['input_sha256']}.items():
        src=tr/'raw'/name
        if not src.is_file():src=af/'raw'/name
        req(a.sha(src)==pin,'original '+name);shutil.copyfile(src,inputs/name);req(a.sha(inputs/name)==pin,'original copy '+name)
    t=out/'trend_base';f=out/'aff_base';s=out/'trend_supp';u=out/'aff_supp'
    run(tr/'normalize_iea.py','--inputs',inputs,'--output',t)
    run(tr/'qa_iea.py',t)
    exact_exports(a,t,tcontract['exports'])
    run(af/'normalize_affordability.py','--inputs',inputs,'--trend-dir',tr,'--out',f)
    exact_exports(a,f,acontract['exports'])
    run(ts/'run_supplement_sql.py','--first',ar['WDS_IEA_TRENDS_POST_S09_20261202-190016.zip'],'--residual',ar['WDS_IEA_TRENDS_RESIDUAL_20261202-191710.zip'],'--out',s,'--expected',ts/'candidate_manifest.json')
    run(fs/'run_affordability_supplement_sql.py','--archive',ar['WDS_IEA_AFFORDABILITY_POST_S09_20261202-211353.zip'],'--out',u,'--expected',fs/'candidate_manifest.json')
    for folder,cert,archive in [(s,ts,'WDS_IEA_TRENDS_NORMALIZED_20261202.zip'),(u,fs,'WDS_IEA_AFFORDABILITY_NORMALIZED_20261202.zip')]:
        req((folder/'candidate_manifest.json').read_bytes()==(cert/'candidate_manifest.json').read_bytes(),'candidate manifest')
        frozen=read(cert/'candidate_manifest.json')['files']
        exact_exports(a,folder,frozen)
        equal_archive(ar[archive],folder,frozen)
    a.put(out/'replay.json',{'trend_baseline':{n:a.sha(t/n) for n in tcontract['exports']},'affordability_baseline':{n:a.sha(f/n) for n in acontract['exports']},'trend_supplement':read(s/'candidate_manifest.json'),'affordability_supplement':read(u/'candidate_manifest.json'),'all_exact':True})
    sys.path.insert(0,str(ts))
    import run_supplement_sql as h
    req(h.SID==SID and h.AFF==AFF,'source IDs')
    return h,t,f,s,u
def scoped(c,table,fields,keys,rows):
    cols=','.join('['+k+']' for k in fields);ix=[fields.index(k) for k in keys]
    sql='SELECT '+cols+' FROM '+table+' WHERE source_id IN (?,?)'
    def index(rr):
        result={}
        for r in rr:
            r=tuple(r);k=tuple(r[i] for i in ix);req(k not in result,'duplicate SQL/source key '+table);result[k]=r
        return result
    expected=index(rows);actual=index(c.execute(sql,SID,AFF))
    req(actual==expected,'scope exact readback '+table);return len(actual)
def old_shared(c,table):
    cols=[r[0] for r in c.execute("SELECT name FROM sys.columns WHERE object_id=OBJECT_ID('wds.'+?) ORDER BY column_id",table)]
    names=','.join('['+x+']' for x in cols);h=hashlib.sha256()
    for r in c.execute('SELECT '+names+' FROM wds.['+table+'] WHERE source_id NOT IN (?,?) ORDER BY '+names,SID,AFF):
        h.update((json.dumps(list(r),default=str,ensure_ascii=False,separators=(',',':'))+'\n').encode())
    return h.hexdigest()
def load(h,c,table,fields,keys,rows,before_rows=()):
    expected=list(before_rows)+rows;h.ordering(fields,keys,expected)
    req(scoped(c,table,fields,keys,before_rows)==len(before_rows),'prior scope')
    counts=[]
    for n in (1,2):
        before=c.execute('SELECT COUNT_BIG(*) FROM '+table).fetchone()[0]
        h.insert(c,table,fields,keys,rows)
        got=scoped(c,table,fields,keys,expected)
        delta=c.execute('SELECT COUNT_BIG(*) FROM '+table).fetchone()[0]-before
        req(got==len(expected) and delta==(len(rows) if n==1 else 0),'idempotence '+table)
        counts.append(delta)
    print('B03E1_TABLE_PASS',table,*counts,flush=True)
    return {'first_inserted':counts[0],'second_inserted':counts[1],'exact_readback_twice':True}
def views(c,expected):
    actual={v:c.execute('SELECT COUNT_BIG(*) FROM wds.'+v).fetchone()[0] for v in expected}
    req(actual==expected,'IEA view census '+repr(actual));return actual
def self_test():
    req(sum(ADD.values())==146929 and PRIOR_TOTAL+sum(ADD.values())==FINAL_TOTAL,'census arithmetic')
    req(len(ADD)==9 and len(IDS)==2 and len(TREND_VIEWS)==len(AFF_VIEWS)==5,'scope')
    class Cur:
        def execute(self,*args):return iter([('x',1),('y',2)])
    req(scoped(Cur(),'fixture',['source_id','n'],['source_id'],[('y',2),('x',1)])==2,'exact fixture')
    try:scoped(Cur(),'fixture',['source_id','n'],['source_id'],[('x',2),('y',2)])
    except ValueError:pass
    else:raise AssertionError('mutated row accepted')
    print('B03E1_SELF_TEST_PASS',flush=True)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('repo','cache','b02','b03d','out'):p.add_argument('--'+n,type=Path)
    p.add_argument('--self-test',action='store_true');q=p.parse_args();self_test()
    if q.self_test:return
    req(all((q.repo,q.cache,q.b02,q.b03d,q.out)) and not q.out.exists(),'fresh out and exact inputs')
    q.out.mkdir(parents=True);lock=q.cache/'b03_lock';locked=False;pwd=None;status={};con=None
    try:
        import pyodbc,fitz,openpyxl
        pyodbc.pooling=False
        req(sys.version_info[:2]==(3,11) and pyodbc.version=='5.5.0' and fitz.VersionBind=='1.26.7' and openpyxl.__version__=='3.1.5','dependency versions')
        a=helper(q.repo,AREF,'build_integrated_a.py',ABLOB);d=helper(q.repo,DREF,'build_integrated_d.py',DBLOB)
        lock.mkdir();locked=True;req(shutil.disk_usage(q.cache).free>=20*1024**3,'host free space')
        e,_,ga=a.load_evidence(q.b02);st=a.read(q.cache/'b03_instance.json');old=prior(a,q.b03d,st);bare=q.cache/'git_objects'
        req(a.oid(bare,'refs/wds/base')==a.BASE,'frozen Git cache')
        root=q.out/'staged';inp=stage(a,bare,ga,root);ar,ap=assets(a,q.repo,q.cache)
        a.put(q.out/'inputs.json',{'git':inp,'release_assets':ap,'b03d_sha256':DEVID,'downloads':0})
        h,t,f,s,u=replay(a,root,ar,q.out);status['replay']='PASS'
        SF,DF,CF=h.SF,h.DF,h.CF;ks,kd,kf,kc=h.KEY_S,h.KEY_D,h.KEY_F,h.KEY_C
        base=h.csv_rows(t/'iea_snapshots.csv',SF)+h.csv_rows(f/'affordability_snapshots.csv',SF)
        annual=h.csv_rows(t/'iea_observations.csv',h.ANNUAL)+h.csv_rows(f/'affordability_annual.csv',h.ANNUAL)
        chart=h.csv_rows(f/'affordability_charts.csv',h.CHART);cells=h.csv_rows(f/'affordability_chart_cells.csv',h.CHART_CELLS)
        ts=h.csv_rows(s/'supplement_snapshots.csv',SF);td=h.csv_rows(s/'supplement_documents.csv',DF);tf=h.csv_rows(s/'supplement_cells.csv',CF)
        us=h.csv_rows(u/'aff_supp_snapshots.csv',SF);ud=h.csv_rows(u/'aff_supp_documents.csv',DF);uf=h.csv_rows(u/'aff_supp_cells.csv',CF)
        req(list(map(len,(base,annual,chart,cells,ts,td,tf,us,ud,uf)))==[41,108874,33,1551,176,176,35051,20,20,985],'source census')
        h.ordering(SF,ks,base+ts+us);native=h.check_native_domain(ts,td,tf)
        req({(r[0],r[1]) for r in us}=={(r[0],r[1]) for r in ud}=={(r[0],r[1]) for r in uf},'affordability FK coverage')
        wire=h.wire_preflight([('annual',h.ANNUAL,annual),('chart',h.CHART_CELLS,cells),('trend_supp',CF,tf),('aff_supp',CF,uf)])
        req(wire['numeric_values']==137684,'decimal wire census')
        actual,port,pwd=a.instance(q.cache,e);req(actual==st,'persistent instance changed')
        for i in range(90):
            try:
                con=pyodbc.connect(f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};DATABASE={st["database"]};UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes;',autocommit=False,timeout=10);break
            except pyodbc.Error:time.sleep(2)
        req(con is not None,'SQL unavailable');c=con.cursor();c.execute('SET XACT_ABORT ON');c.execute('SET NOCOUNT ON')
        v=c.execute("SELECT DB_NAME(),CONVERT(nvarchar(128),SERVERPROPERTY('ProductVersion'))").fetchone()
        req(tuple(v)==(st['database'],e['server_version']),'database/version')
        req(d.totals(c,old['counts'])==old['counts'],'prior census')
        schema=d.schema_snapshot(a,c);req(schema==old['schema_after'] and schema['untrusted'][0]['n']==0,'B03D exact schema')
        req({k:d.fingerprint(c,k,True) for k in old['passes'][1]['policy_sha256']}==old['passes'][1]['policy_sha256'],'B03D policy fingerprint')
        shared={k:old_shared(c,k) for k in ('data_sources','source_snapshots')}
        req(c.execute('SELECT COUNT_BIG(*) FROM wds.data_sources WHERE source_id IN (?,?)',SID,AFF).fetchone()[0]==0,'prior IEA source IDs')
        probe=[D('9.9999999999999995E-7'),D('1E-23'),D('-1E-23'),D('999999999999999.99999999999999999999999'),D('0E-23'),None]
        got=[r[0] for r in c.execute("SELECT v.[value] FROM OPENJSON(CAST(? AS nvarchar(max))) a CROSS APPLY OPENJSON(a.[value]) WITH ([value] decimal(38,23) '$.value') v ORDER BY CONVERT(int,a.[key])",h.encode_batch(['value'],[(v,) for v in probe]))]
        req(got==probe,'actual SQL decimal probe');wire['sql_probe_cases']=6
        registry=[(SID,'electric-mobility','global-ev-trends','https://www.iea.org/data-and-statistics/data-tools/global-ev-data-explorer'),(AFF,'electric-mobility','vehicle-affordability','https://www.iea.org/reports/global-ev-outlook-2026')]
        for r in registry:c.execute('INSERT INTO wds.data_sources(source_id,category,dataset_slug,official_url) VALUES(?,?,?,?)',*r)
        req(scoped(c,'wds.data_sources',['source_id','category','dataset_slug','official_url'],['source_id'],registry)==2,'registry exact')
        # Repeat registry operation with NOT EXISTS, requiring the same two rows.
        for r in registry:c.execute('INSERT INTO wds.data_sources(source_id,category,dataset_slug,official_url) SELECT ?,?,?,? WHERE NOT EXISTS(SELECT 1 FROM wds.data_sources WHERE source_id=?)',*r,r[0])
        req(scoped(c,'wds.data_sources',['source_id','category','dataset_slug','official_url'],['source_id'],registry)==2,'registry second pass')
        proof={'registry':{'first_inserted':2,'second_inserted':0,'exact_readback_twice':True}}
        groups=[('base_snapshots','source_snapshots',SF,ks,base,[]),('annual','iea_ev_observations',h.ANNUAL,kf,annual,[]),('charts','iea_chart_documents',h.CHART,kd,chart,[]),('chart_cells','iea_chart_observations',h.CHART_CELLS,kc,cells,[]),('trend_snapshots','source_snapshots',SF,ks,ts,base),('trend_documents','iea_trend_supplement_documents',DF,kd,td,[]),('trend_cells','iea_trend_supplement_cells',CF,kf,tf,[]),('aff_snapshots','source_snapshots',SF,ks,us,base+ts),('aff_documents','iea_affordability_supplement_documents',DF,kd,ud,[]),('aff_cells','iea_affordability_supplement_cells',CF,kf,uf,[])]
        for label,table,fields,keys,rows,existing in groups[:4]:
            proof[label]=load(h,c,'wds.'+table,fields,keys,rows,existing)
        bv=h.old_views(c)
        for label,table,fields,keys,rows,existing in groups[4:7]:
            proof[label]=load(h,c,'wds.'+table,fields,keys,rows,existing)
        req(h.old_views(c)==bv,'baseline views exact regression');views(c,TREND_VIEWS);h.VIEWS.update(TREND_VIEWS);tv=h.old_views(c)
        for label,table,fields,keys,rows,existing in groups[7:]:
            proof[label]=load(h,c,'wds.'+table,fields,keys,rows,existing)
        req(h.old_views(c)==tv,'12 previous views exact regression')
        av=views(c,AFF_VIEWS)
        supplemental_checks={}
        for table,folder,name in [('iea_trend_supplement_cells',s,'supplement_qa.json'),('iea_affordability_supplement_cells',u,'aff_supp_qa.json')]:
            qa=read(folder/name)
            states=dict(c.execute('SELECT cell_state,COUNT_BIG(*) FROM wds.['+table+'] GROUP BY cell_state').fetchall())
            reps=dict(c.execute('SELECT representation,COUNT_BIG(*) FROM wds.['+table+'] GROUP BY representation').fetchall())
            signed=tuple(c.execute('SELECT SUM(CASE WHEN value<0 THEN 1 ELSE 0 END),SUM(CASE WHEN value=0 THEN 1 ELSE 0 END) FROM wds.['+table+']').fetchone())
            req(states==qa['states'] and reps==qa['by_representation'],'native state and representation census '+table)
            req(signed==((198,1262) if table.startswith('iea_trend') else (45,29)),'signed/zero census '+table)
            supplemental_checks[table]={'states':states,'representations':reps,'negative':signed[0],'zero':signed[1]}
        pairs=tuple(c.execute("SELECT COUNT_BIG(*),SUM(CASE WHEN a.value<>b.value THEN 1 ELSE 0 END),SUM(CASE WHEN a.region IN ('Italy','Germany','France','Spain') THEN 1 ELSE 0 END),SUM(CASE WHEN a.region IN ('Italy','Germany','France','Spain') AND a.value<>b.value THEN 1 ELSE 0 END) FROM wds.v_iea_ev_2025_vintage a JOIN wds.v_iea_ev_2026_canonical b ON a.region=b.region AND a.category=b.category AND a.parameter=b.parameter AND a.mode=b.mode AND a.powertrain=b.powertrain AND a.observation_year=b.[year] AND a.unit=b.unit WHERE a.category='Historical'").fetchone())
        req(pairs==(10904,2152,1338,276),'cross-vintage comparisons')
        corr=tuple(c.execute("SELECT COUNT_BIG(*),SUM(CASE WHEN a.value<>b.value THEN 1 ELSE 0 END) FROM wds.v_iea_affordability_corrigendum_values a JOIN wds.v_iea_affordability_corrigendum_values b ON a.region=b.region AND a.parameter=b.parameter AND a.mode=b.mode WHERE a.category='original' AND b.category='corrected'").fetchone())
        req(corr==(12,8),'corrigendum')
        focus={r[0]:[str(r[1]),str(r[2])] for r in c.execute("SELECT country_label,cost_difference_eur_2025_mer,payback_years FROM wds.v_iea_affordability_tco_country WHERE country_label IN ('Italy','Germany','France','Spain')")}
        req({k:tuple(D(v) for v in vs) for k,vs in focus.items()}=={'Italy':(D('5545'),D('12.3')),'Germany':(D('3736'),D('9.5')),'France':(D('1745'),D('6.6')),'Spain':(D('4889'),D('10.4'))},'TCO focus')
        # Re-evaluate the live CHECK predicates on inserted IEA tables. SQL UNKNOWN is allowed by CHECK.
        check_counts={}
        for table in sorted(set(ADD)-{'data_sources','source_snapshots'}):
            defs=list(c.execute('SELECT name,definition FROM sys.check_constraints WHERE parent_object_id=OBJECT_ID(?)','wds.'+table))
            for name,definition in defs:
                n=c.execute('SELECT COUNT_BIG(*) FROM wds.['+table+'] WHERE NOT ('+definition+')').fetchone()[0];req(n==0,'CHECK violation '+name);check_counts[name]=n
        req(d.schema_snapshot(a,c)==schema,'schema unchanged')
        req({k:old_shared(c,k) for k in shared}==shared,'old shared content changed')
        req({k:d.fingerprint(c,k,True) for k in old['passes'][1]['policy_sha256']}==old['passes'][1]['policy_sha256'],'policy regression')
        counts=d.totals(c,old['counts']);want={k:v+ADD.get(k,0) for k,v in old['counts'].items()}
        req(counts==want and sum(counts.values())==FINAL_TOTAL,'global census')
        req(sum(v['first_inserted'] for v in proof.values())==sum(ADD.values()) and all(v['second_inserted']==0 for v in proof.values()),'insert census')
        a.put(q.out/'iea_load.json',{'tables':proof,'wire':wire,'projection_years':native,'views':{**h.VIEWS,**av},'cross_vintage_pairs':pairs,'corrigendum_pairs':corr,'tco_focus':focus,'actual_checks':check_counts,'supplemental_checks':supplemental_checks,'old_views_exact_regression':True})
        a.put(q.out/'precommit_census.json',{'counts':counts,'expected':want,'schema_after':schema,'prior_shared_sha256':shared})
        con.commit();status['transaction']='COMMITTED'
        req(d.totals(c,old['counts'])==want and d.schema_snapshot(a,c)==schema,'postcommit census/schema')
        a.put(q.out/'final_census.json',{'counts':counts,'expected':want,'schema_after':schema,'prior_shared_sha256':shared})
        a.put(q.out/'instance.json',st);status['integration']='PASS'
    except Exception as exc:
        import traceback
        if con is not None:
            try:con.rollback()
            except Exception:status['rollback_error']='rollback unavailable; inspect instance before retry'
        err=str(exc).replace(pwd,'[REDACTED]') if pwd else str(exc);status['error']=err
        trace=traceback.format_exc();(q.out/'error.json').write_text(json.dumps({'error':err,'traceback':trace.replace(pwd,'[REDACTED]') if pwd else trace},indent=2),encoding='utf-8')
        print('B03E1_FAIL',err,flush=True)
    finally:
        if con is not None:con.close()
        if locked:lock.rmdir()
    passed=status.get('integration')=='PASS'
    (q.out/'summary.json').write_text(json.dumps({'status':'PASS' if passed else 'FAIL','gates':status,'scope':'B03E1 IEA; ACI, MIMIT historical, B04–B06 open'},indent=2)+'\n',encoding='utf-8')
    zpath=q.out/'WDS_B03E1_EVIDENCE.zip'
    with zipfile.ZipFile(zpath,'x',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(q.out.glob('*.json')):z.write(f,f.name)
    with zipfile.ZipFile(zpath) as z:req(z.testzip() is None,'evidence CRC')
    print('B03E1_EVIDENCE',zpath,hashlib.sha256(zpath.read_bytes()).hexdigest(),flush=True)
    print('B03E1_PASS' if passed else 'B03E1_FAIL',flush=True)
    if not passed:sys.exit(2)
if __name__=='__main__':main()
