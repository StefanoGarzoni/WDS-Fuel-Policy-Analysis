#!/usr/bin/env python3
"""B03C: four mobility scopes, exact replay, same persistent B03B instance."""
import argparse, csv, datetime as dt, gzip, hashlib, io, json, os, re, shutil, sys, time, types, zipfile
from decimal import Decimal as D
from pathlib import Path
DB='01-data-collection/database/'
M='01-data-collection/electric-mobility/'
AREF='47b0372e0b7a7c5b09d270a336394820ffbdd783'; ABLOB='aab765cb6dc9449ff0c98a41bb115709e1a055d3'
BREF='76311be04900e09a84cf06e15ce9d3f7328fb31e'; BBLOB='e3359b071e3dd0620dad64591a7dd0cfe7722e5c'
BEVID='08005b8b8b815f6fbf452bd2128157605694a5341f6f0c6446dea3c0c4fbc8ea'
PREFIXES=tuple(M+x+'/' for x in ('electricity-prices','motus-e-charging','public-charging-costs','eurostat-charging','gap-recovery/final_20261202'))
EL='ELECTRIC_MOBILITY__'; EIDS={EL+x for x in ('ELECTRICITY_PRICES','ELEC_205','ELEC_204_C','ELEC_205_C','ELEC_204_H','ELEC_205_H')}
NEWIDS=EIDS|{EL+x for x in ('MOTUS_E_CHARGING','PUBLIC_CHARGING_COSTS','EUROSTAT_CHARGING')}
ADD={'electricity_prices':239085,'electricity_nonhousehold_prices':287133,'electricity_price_components':267750,'electricity_historical_annex':133800,'eurostat_charging_observations':4270,'eurostat_regional_transport':596808,'charging_infrastructure':1849,'charging_source_documents':241,'motus_workbook_cells':1207,'mimit_charging_observations':4188,'mimit_charging_reports':15,'source_snapshots':357,'data_sources':9}
TAGS={'electric-mobility-electricity-post-s09-20261202','electric-mobility-mimit-charging-october-20261201','electric-mobility-motus-e-charging-archive-20261129','electric-mobility-motus-e-post-s09-originals-20261201','eurostat-charging-regional-20261202'}

def req(ok,msg):
    if not ok: raise ValueError(msg)
def read(p):return json.loads(Path(p).read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def csvrows(p):
    op=gzip.open if p.suffix=='.gz' else open
    with op(p,'rt',encoding='utf-8-sig',newline='') as f:
        r=csv.DictReader(f); rows=list(r);req(r.fieldnames and all(None not in x and all(v is not None for v in x.values()) for x in rows),'CSV width '+p.name);return rows

def load_helper(repo,ref,name,pin):
    import subprocess
    raw=subprocess.check_output(['git','-C',str(repo),'cat-file','blob',ref+':'+DB+name]);req(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==pin,'helper blob '+name);m=types.ModuleType(name[:-3]);exec(compile(raw,name,'exec'),m.__dict__);return m

def prior_b(a,p):
    req(a.sha(p)==BEVID,'B03B evidence pin')
    with zipfile.ZipFile(p) as z:
        req(z.testzip() is None and len(z.namelist())==9 and len(set(z.namelist()))==9,'B03B evidence shape');s=json.loads(z.read('summary.json'));x=json.loads(z.read('final_census.json'));st=json.loads(z.read('instance.json'))
    req(s['status']=='PASS' and all(v=='PASS' for v in s['gates'].values()) and len(x['counts'])==63 and x['counts']==x['expected'] and sum(x['counts'].values())==4576830,'B03B certified census');return x,st

def stage(a,bare,ga,root):
    rows=[r for r in ga['files'] if r['path'].startswith(PREFIXES)];req(len(rows)==176 and sum(r['bytes'] for r in rows)==22807378,'staging census')
    actual={}
    for x in a.git(bare,'ls-tree','-r','-z',a.BASE,'--',*PREFIXES).split(b'\0'):
        if x:
            meta,path=x.split(b'\t',1);mode,kind,h=meta.decode().split();req(kind=='blob' and mode in ('100644','100755'),'tree entry');actual[path.decode()]=h
    req(actual=={r['path']:r['blob'] for r in rows},'frozen tree identity')
    for r in rows:
        p=root/r['path'];req(not r['lfs_pointer'] and p.resolve().is_relative_to(root.resolve()),'unsafe source path');raw=a.git(bare,'cat-file','blob',r['blob']);req(a.blob(raw)==r['blob'] and len(raw)==r['bytes'] and sha(raw)==r['sha256'],'source blob '+r['path']);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw);req(a.sha(p)==r['sha256'],'disk readback '+r['path'])
    return len(rows)

def assets(a,repo,cache):
    pin='f0f2c804b122936f4abb0825ace2f4d1cb7a8272';raw=a.git(repo,'cat-file','blob',pin);req(a.blob(raw)==pin,'asset inventory');rr=[r for r in json.loads(raw)['assets'] if r['tag'] in TAGS];req(len(rr)==8,'asset census');ar={};proof=[]
    for r in rr:
        p=cache/'releases'/r['tag']/r['name'];identity={k:r[k] for k in ('tag','asset_id','name','bytes','sha256')};req(read(p.with_name(p.name+'.receipt.json'))['identity']==identity and p.stat().st_size==r['bytes'] and a.sha(p)==r['sha256'],'cached asset '+r['name']);ar[r['sha256']]=p;proof.append(identity)
    return ar,proof

def member_equal(archive,folder,names):
    with zipfile.ZipFile(archive) as z:
        req(z.testzip() is None and len(z.namelist())==len(set(z.namelist())),'normalized archive CRC/duplicates')
        for n in names:
            matches=[x for x in z.namelist() if x.rsplit('/',1)[-1]==n];req(len(matches)==1,'normalized member '+n);data=z.read(matches[0]);local=(folder/n).read_bytes()
            if n.endswith('.gz'):data=gzip.decompress(data);local=gzip.decompress(local)
            req(data==local,'normalized member mismatch '+n)

def source(sid,slug,url):return dict(source_id=sid,category='electric-mobility',dataset_slug=slug,official_url=url)
def snap(sid,h,path,retrieved=None):return dict(source_id=sid,snapshot_sha256=h,raw_file_path=path,retrieved_at=retrieved,published_at=None)
def keymap(e):
    out={}
    for r in e['keys']:
        if r['is_primary_key'] and r['key_ordinal']>0:out.setdefault(r['table_name'],[]).append((r['key_ordinal'],r['column_name']))
    return {t:tuple(k for _,k in sorted(v)) for t,v in out.items()}
def merge(b,m,c,keys,t,rows,sids):
    req(rows and {x['source_id'] for x in rows}==set(sids),'scope identity '+t)
    return b.merge_scoped(c,m,'wds.'+t,rows,keys[t],sids)
def census(c,query,n):
    got=c.execute(query).fetchone()[0];req(got==n,'SQL census expected '+str(n)+' got '+str(got)+' '+query[:120]);return got

ELECTRICITY_JOIN="SELECT COUNT_BIG(*) FROM wds.v_fuel_prices_monthly p JOIN wds.v_household_electricity_eur_kwh e ON e.geo=p.country_code COLLATE Latin1_General_100_BIN2 AND e.period_start=DATEFROMPARTS(YEAR(p.period_start),CASE WHEN MONTH(p.period_start)<=6 THEN 1 ELSE 7 END,1) AND e.consumption='KWH2500-4999' WHERE p.source_id='MASE_MONTHLY_FUEL_PRICES' AND p.country_code='IT'"

def electricity_join_preflight(c):
    q="SELECT OBJECT_NAME(object_id),name,collation_name FROM sys.columns WHERE (object_id=OBJECT_ID('wds.v_fuel_prices_monthly') AND name='country_code') OR (object_id=OBJECT_ID('wds.v_household_electricity_eur_kwh') AND name='geo')"
    actual={(x[0],x[1]):x[2] for x in c.execute(q)}
    req(actual=={('v_fuel_prices_monthly','country_code'):'SQL_Latin1_General_CP1_CI_AS',('v_household_electricity_eur_kwh','geo'):'Latin1_General_100_BIN2'},'unexpected join collation')
    c.execute(ELECTRICITY_JOIN.replace('SELECT COUNT_BIG(*)','SELECT TOP (0) p.country_code,e.geo',1));req(c.fetchall()==[],'join binding probe')
    return {'collations':{'MASE.country_code':actual[('v_fuel_prices_monthly','country_code')],'Electricity.geo':actual[('v_household_electricity_eur_kwh','geo')]},'explicit_collation':'Latin1_General_100_BIN2','query_bound':True}

def electricity(a,b,m,c,keys,root,ar,out):
    p=root/M/'electricity-prices';prep=a.module(p/'prepare_electricity.py');rr,qa=prep.parse();compressed,qa=prep.export(rr,qa);old=(p/'processed/electricity_prices_all.csv.gz').read_bytes();req(gzip.decompress(compressed)==gzip.decompress(old),'household CSV replay');qa['gzip_sha256']=sha(old);req(qa==read(p/'processed/source_quality.json'),'household QA replay');baseline=[dict(zip(prep.COLS,x)) for x in rr];del rr,compressed
    ext=a.module(p/'gap-recovery/electricity_final.py');folder=out/'electricity_replay';q,_=ext.build(ar[ext.PACKAGE],ar[ext.HIST],folder,prep.RAW);member_equal(ar['479273fe0ed2a4152559ce95bcb8abf1fd913406ae960ace26b99704345609e8'],folder,[x.name for x in folder.iterdir()]);overlap=read(folder/'historical_overlap.json');req(overlap['household']['counts']=={'equal':16299,'absent_numeric':9027},'household overlap');src=[source(prep.SID,'electricity-prices',prep.URL)];ss=[snap(prep.SID,prep.SHA,prep.RAW.relative_to(root).as_posix())]
    for code,v in q.items():src.append(source(v['source_id'],'electricity-prices-'+code,v['source_url']));ss.append(snap(v['source_id'],v['sha256'],v['archive_name']+'!'+v['member'],v['retrieved_utc'][:19]));req(len(src)==len(ss),'electricity provenance')
    req({x['source_id'] for x in src}==EIDS and len(src)==6,'six electricity sources');proof={'registry':b.register(c,m,src),'snapshots':merge(b,m,c,keys,'source_snapshots',ss,EIDS)}
    proof['electricity_prices']=merge(b,m,c,keys,'electricity_prices',baseline,{prep.SID});del baseline
    for t in ('electricity_nonhousehold_prices','electricity_price_components','electricity_historical_annex'):
        rows=[];ids=set()
        for code,v in q.items():
            if v['table']==t: rows+=csvrows(folder/(code+'.csv.gz'));ids.add(v['source_id'])
        req(len(rows)==ADD[t],'electricity source count '+t);proof[t]=merge(b,m,c,keys,t,rows,ids);del rows
    views={v:census(c,'SELECT COUNT_BIG(*) FROM wds.'+v,n) for v,n in [('v_household_electricity_eur_kwh',7805),('v_nonhousehold_electricity_eur_kwh',28309),('v_electricity_components_eur',50027)]}
    pairs=census(c,ELECTRICITY_JOIN,444)
    return dict(raw_replay=True,tables=proof,views=views,mase_pairs=pairs,overlap_counts={k:v['counts'] for k,v in overlap.items()})

def motus(a,b,m,c,keys,root,ar,out):
    p=root/M/'motus-e-charging';post=p/'gap-recovery/post_s09_20261201';prep=a.module(p/'normalize_motus.py');alias=out/'motus_originals';alias.mkdir();pin='a047561053e94895a1ae8ac75fe2e363351103a03bfe46676c8befbf19229e76';base=alias/'WDS_MOTUS_20261129_151412.zip'
    try:os.link(ar[pin],base)
    except OSError:shutil.copyfile(ar[pin],base)
    req(a.sha(base)==pin,'Motus archive alias');archives=[base,p/'raw/WDS_MOTUS_RECOVERY_20261129_160229.zip'];folder=out/'motus_replay';prep.run(archives,folder);man=read(p/'processed/manifest.json')
    for n,h in man['export_sha256'].items():req(a.sha(folder/n)==h and a.sha(p/'processed'/n)==h,'Motus baseline replay '+n)
    ss,docs,facts,raw=[csvrows(folder/n) for n in ('motus_snapshots.csv','motus_documents.csv','motus_observations.csv','motus_workbook_cells.csv')];req([len(x) for x in (ss,docs,facts,raw)]==[326,192,1657,1207],'Motus base census')
    exact={};di={r['document_id']:r for r in docs};key=lambda r:(r['document_id'],int(r['row_no']),int(r['column_no']));native={key(r):r for r in raw}
    for r in facts:
        k=key(r);exact[k]=None if not r['value'] else D(native[k]['exact_numeric_value']) if di[r['document_id']]['family']=='motus_workbook' else D(r['value'])
    ext=a.module(post/'motus_post_s09.py');package=ext.rebuild_review(archives,ar['794578d10a38a88caba81bb321b69e985332be694085c158bb90fb349512ddd1'],post/'review_manifest.json',out/'motus_review.zip');o=out/'motus_additive';x=ext.extend(types.SimpleNamespace(post_output=o,post_package=package,archives=archives),ss,docs,facts,raw,exact)
    for n in ('post_s09_documents.csv','post_s09_observations.csv','post_s09_snapshots.csv','post_s09_locators.json','normalization_review.json'):req((o/n).read_bytes()==(post/'candidate'/n).read_bytes(),'Motus additive replay '+n)
    sid=prep.SID;proof={'registry':b.register(c,m,[source(sid,'motus-e-charging','https://www.motus-e.org/')])}
    for t,r in [('source_snapshots',ss),('charging_source_documents',docs),('charging_infrastructure',facts),('motus_workbook_cells',raw)]:proof[t]=merge(b,m,c,keys,t,r,{sid})
    got={(r[0],r[1],r[2]):r[3] for r in c.execute('SELECT document_id,row_no,column_no,exact_value FROM wds.v_motus_charging_observations_exact')};req(got==exact and len(got)==1849,'Motus exact view');census(c,'SELECT COUNT_BIG(exact_numeric_value) FROM wds.motus_workbook_cells',762)
    heads=[r for r in csvrows(folder/'motus_annual_headlines.csv') if r['period'].endswith('-12')];pairs=[]
    for r in heads:
        y=int(r['period'][:4]);h=c.execute('SELECT exact_value FROM wds.v_motus_charging_observations_exact WHERE document_id=? AND row_no=? AND column_no=?',r['document_id'],int(r['row_no']),int(r['column_no'])).fetchone();req(h and h[0]==D(r['value']),'Motus headline');e=c.execute("SELECT DISTINCT total_points FROM wds.v_eafo_quarterly_public_points WHERE geography='italy' AND source_snapshot_sha256='c088074432fb917063e5751dd4e758cf7d0ed12e463742a7e6ab9bfe2b44632e' AND observation_year=? AND observation_quarter=4 AND total_points IS NOT NULL",y).fetchall();req(len(e)==1,'EAFO annual vintage ambiguity '+str(y));f=c.execute("SELECT COUNT_BIG(*),SUM(registrations) FROM wds.ev_registrations WHERE area='Italy' AND drivetrain='Battery electric' AND source_snapshot_sha256='3b118fc2f7c5c9016057d7a7d8b80378c2fc43cbf4ef13a87a4e1b77bf0dcad2' AND YEAR(source_date)=? AND frequency='Monthly'",y).fetchone();req(f[0]==12,'Ember annual source months');pairs.append([y,str(h[0]),str(e[0][0]),f[1]])
    wanted=read(p/'processed/sql_integration_evidence.json')['annual_comparison'];req(len(pairs)==6 and sorted([[y,int(D(h)),int(D(e)),f] for y,h,e,f in pairs])==[[x['year'],x['motus_installed'],x['eafo_afir_points'],x['ember_bev_registrations']] for x in wanted],'Motus annual pairs');return dict(raw_replay=True,tables=proof,exact_view=1849,annual_comparison=pairs,additive=x)

def mimit(a,b,m,c,keys,root,ar,out):
    p=root/M/'public-charging-costs';post=p/'gap-recovery/october_20261202';contract=p/'processed/sql_candidate_manifest.json';q=read(contract);folder=out/'mimit_replay';a.cmd(sys.executable,p/'normalize_mimit.py','--inputs',p/'raw','--output',folder)
    req(all(a.sha(folder/n)==h and a.sha(p/'processed'/n)==h for n,h in q['exports'].items()),'MIMIT original replay');handoff=p/'gap-recovery/WDS_MIMIT_OCTOBER_SQL_HANDOFF.zip';candidate=read(p/'gap-recovery/october_candidate.json');req(a.sha(handoff)==candidate['handoff_sha256'],'October handoff pin')
    with zipfile.ZipFile(handoff) as z:req(z.testzip() is None,'October handoff CRC');code=z.read('mimit_october.py')
    req(sha(code)==candidate['normalizer_sha256'],'October normalizer pin');mod=types.ModuleType('october');exec(compile(code,'mimit_october.py','exec'),mod.__dict__);octdir=out/'mimit_october';mod.write(ar[mod.PACKAGE],octdir);req(all(a.sha(octdir/n)==h and a.sha(post/'october'/n)==h for n,h in candidate['exports'].items()),'October raw replay')
    sys.path.insert(0,str(p));legacy=a.module(post/'generated_sql_runner.py');arg=types.SimpleNamespace(data=folder,contract=contract,october_dir=octdir);ss,docs,facts,views,_=legacy.preflight(arg);legacy.extend_october(arg,ss,docs,facts,views);sid=legacy.SID;url='https://osservaprezzi.mise.gov.it/garante-per-la-sorveglianza-dei-prezzi/monitoraggi-2/carburanti/approfondimenti-mensili-ricarica-elettrica-per-autovetture';proof={'registry':b.register(c,m,[source(sid,'public-charging-costs',url)])}
    for t,r in [('source_snapshots',ss),('mimit_charging_reports',docs),('mimit_charging_observations',facts)]:proof[t]=merge(b,m,c,keys,t,r,{sid})
    vc={}
    for table,rows in views.items():
        wanted={tuple(legacy.typed(x,legacy.FACTT).values()) for x in rows};got={tuple(x) for x in c.execute('SELECT '+','.join('['+k+']' for k in legacy.FACTT)+' FROM '+table)};req(got==wanted,'MIMIT view '+table);vc[table]=len(got)
    pairs=census(c,"SELECT COUNT_BIG(*) FROM wds.v_mimit_charging_estimates v JOIN wds.v_fuel_prices_monthly p ON v.observation_month=CONVERT(char(6),p.period_start,112) AND v.charging_class=CASE p.fuel_type WHEN 'petrol' THEN 'GASOLINE' WHEN 'diesel' THEN 'DIESEL' END WHERE v.metric='cost_per_100km' AND v.tariff_basis='self_service' AND p.source_id='MASE_MONTHLY_FUEL_PRICES' AND p.country_code='IT' AND p.service_mode='self_service'",48)
    return dict(raw_replay=True,tables=proof,views=vc,mase_pairs=pairs)

def eurostat(a,b,m,c,keys,root,ar,out):
    p=root/M/'eurostat-charging';post=p/'gap-recovery/regional_20261202';prep=a.module(p/'normalize_eurostat.py');nat=out/'eurostat_national';(nat/'raw').mkdir(parents=True);prep.read_original(p/'raw/WDS_EUROSTAT_CHARGING_20261129_160149_224567.zip',nat);prep.normalize(nat)
    for n in ('eurostat_charging_all.csv','source_quality.json','reconciliation.json'):req((nat/'processed'/n).read_bytes()==(p/'processed'/n).read_bytes(),'Eurostat national replay '+n)
    reg=a.module(post/'run_regional_sql.py');folder=out/'eurostat_regional';checks=reg.normalize(ar[reg.ARCHIVE],folder);req((folder/'candidate_manifest.json').read_bytes()==(post/'candidate_manifest.json').read_bytes(),'Eurostat regional manifest');member_equal(ar['6a705f5e93b04a88334dc06e6813f58b68beed30c9cf86aa2896b07ebf3e4669'],folder,[x.name for x in folder.iterdir()]);sid=reg.SID
    ss=[snap(sid,x['sha256'],reg.ROOT+'/'+x['path'],reg.utc(x['retrieved_utc'])) for x in read(nat/'raw/acquisition_manifest.json')['records'] if x['path'] in ['raw/'+k+'.json' for k in reg.NATIONAL]]+csvrows(folder/'regional_snapshots.csv');req(len(ss)==7,'Eurostat snapshots');proof={'registry':b.register(c,m,[source(sid,'eurostat-charging','https://ec.europa.eu/eurostat/databrowser/product/page/road_if_rchev')]),'snapshots':merge(b,m,c,keys,'source_snapshots',ss,{sid})}
    for t,path in [('eurostat_charging_observations',nat/'processed/eurostat_charging_all.csv'),('eurostat_regional_transport',folder/'regional_cells.csv')]:
        rows=csvrows(path);req(len(rows)==ADD[t],'Eurostat row count');proof[t]=merge(b,m,c,keys,t,rows,{sid});del rows
    vc={v:census(c,'SELECT COUNT_BIG(*) FROM wds.'+v,n) for v,n in [('v_eurostat_charging_annual_points',316),('v_eurostat_regional_charging',163452),('v_eurostat_regional_vehicle_stock',159338)]};counts={r[0]:(r[1],r[2]) for r in c.execute('SELECT dataset_code,COUNT_BIG(*),COUNT_BIG(value) FROM wds.eurostat_regional_transport GROUP BY dataset_code')};req(counts=={k:v[:2] for k,v in reg.EXPECTED.items()},'Eurostat per-cube census')
    return dict(raw_replay=True,tables=proof,views=vc,regional_raw_reconciliation=checks,per_cube=counts)

def regression(a,b,m,c,prior_a,prior,keys):
    filtered=dict(prior_a);filtered['counts']={k:v for k,v in prior_a['counts'].items() if k not in ADD};joins=b.a_regression(a,c,filtered);req(joins==prior['b03a_joins'],'B03A joins');old={}
    for t,n in prior['counts'].items():
        if t in ADD:
            sql='SELECT COUNT_BIG(*) FROM '+a.ident(t)+' WHERE source_id NOT IN ('+','.join('?' for _ in NEWIDS)+')';actual=c.execute(sql,*sorted(NEWIDS)).fetchone()[0]
        else:actual=c.execute('SELECT COUNT_BIG(*) FROM '+a.ident(t)).fetchone()[0]
        req(actual==n,'B03B prior count '+t);old[t]=actual
    # Preserve complete rows in shared tables, not only their counts.
    fingerprints={}
    for t in ('source_snapshots','data_sources','charging_infrastructure','charging_source_documents'):
        fields=[x[0] for x in m.columns(c,'wds.'+t)];sql='SELECT '+','.join('['+k+']' for k in fields)+' FROM '+a.ident(t)+' WHERE source_id NOT IN ('+','.join('?' for _ in NEWIDS)+') ORDER BY '+','.join('['+k+']' for k in keys[t]);h=hashlib.sha256()
        for row in c.execute(sql,*sorted(NEWIDS)):h.update((json.dumps(list(row),ensure_ascii=False,default=str,separators=(',',':'))+'\n').encode())
        fingerprints[t]=h.hexdigest()
    v={x:census(c,'SELECT COUNT_BIG(*) FROM wds.'+x,n) for x,n in [('v_eafo_quarterly_public_points',952),('v_ember_monthly_ev_share',12667),('v_unrae_monthly_ev_counts',468),('v_fuel_market_all_reported',14022),('v_fuel_market_all_series',6566),('v_recovery_report_components',2348)]}
    return dict(prior_counts=old,prior_joins=joins,prior_views=v,shared_old_scope_sha256=fingerprints)

def self_test():
    req(len(NEWIDS)==9 and sum(ADD.values())==1536712 and 4576830+sum(ADD.values())==6113542,'B03C expected census')
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        p=Path(d);(p/'x.csv.gz').write_bytes(gzip.compress(b'a,b\n1,2\n',mtime=0));req(csvrows(p/'x.csv.gz')==[{'a':'1','b':'2'}],'CSV fixture');z=p/'a.zip'
        with zipfile.ZipFile(z,'w') as w:w.writestr('folder/x.csv.gz',gzip.compress(b'a,b\n1,2\n',mtime=1))
        member_equal(z,p,['x.csv.gz']);(p/'x.csv.gz').write_bytes(gzip.compress(b'changed'))
        try:member_equal(z,p,['x.csv.gz'])
        except ValueError:pass
        else:raise AssertionError('mutated normalized payload accepted')
    req('e.geo=p.country_code COLLATE Latin1_General_100_BIN2 AND' in ELECTRICITY_JOIN,'exact binary country join')
    class Probe:
        def __init__(self,bad=False):self.bad=bad;self.calls=[]
        def execute(self,q):
            self.calls.append(q)
            if len(self.calls)==1:return iter([('v_fuel_prices_monthly','country_code','wrong' if self.bad else 'SQL_Latin1_General_CP1_CI_AS'),('v_household_electricity_eur_kwh','geo','Latin1_General_100_BIN2')])
            return self
        def fetchall(self):return []
    probe=Probe();req(electricity_join_preflight(probe)['query_bound'] and 'COLLATE Latin1_General_100_BIN2' in probe.calls[1],'join preflight fixture')
    try:electricity_join_preflight(Probe(True))
    except ValueError:pass
    else:raise AssertionError('unexpected collation accepted')
    print('B03C_SELF_TEST_PASS',flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('repo','cache','b02','b03a','b03b','out'):p.add_argument('--'+n,type=Path)
    p.add_argument('--self-test',action='store_true');q=p.parse_args();self_test()
    if q.self_test:return
    req(all((q.repo,q.cache,q.b02,q.b03a,q.b03b,q.out)) and not q.out.exists(),'fresh out and exact inputs');q.out.mkdir(parents=True);lock=q.cache/'b03_lock';locked=False;pwd=None;status={};a=None
    try:
        import pyodbc,fitz,bs4,openpyxl
        os.environ['PYTHONIOENCODING']='utf-8'
        req(sys.version_info[:2]==(3,11) and pyodbc.version=='5.5.0' and fitz.VersionBind=='1.26.7' and bs4.__version__=='4.14.3' and openpyxl.__version__=='3.1.5','dependency versions');a=load_helper(q.repo,AREF,'build_integrated_a.py',ABLOB);b=load_helper(q.repo,BREF,'build_integrated_b.py',BBLOB)
        lock.mkdir();locked=True;req(shutil.disk_usage(q.cache).free>=20*1024**3,'host cache disk free <20 GiB');e,_,ga=a.load_evidence(q.b02);prior_a,sa=b.read_a(a,q.b03a);prior,st=prior_b(a,q.b03b);req(st==sa==read(q.cache/'b03_instance.json'),'persistent instance mismatch');bare=q.cache/'git_objects';req(a.oid(bare,'refs/wds/base')==a.BASE,'frozen Git cache');root=q.out/'staged';n=stage(a,bare,ga,root);ar,ap=assets(a,q.repo,q.cache);a.put(q.out/'inputs.json',{'staged_files':n,'staged_bytes':22807378,'release_assets':ap,'downloads':0});m=b.load_modules(a,root);keys=keymap(e);req(set(ADD)<=set(keys),'missing canonical keys')
        actual,port,pwd=a.instance(q.cache,e);req(actual==st,'persistent instance changed')
        def connect(auto=False):return pyodbc.connect(f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};DATABASE={st["database"]};UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes;',autocommit=auto,timeout=10)
        con=None
        for i in range(90):
            try:con=connect(True);break
            except pyodbc.Error:time.sleep(2)
        req(con is not None,'existing DB unavailable')
        try:
            c=con.cursor();v=c.execute("SELECT DB_NAME(),CONVERT(nvarchar(128),SERVERPROPERTY('ProductVersion')),CONVERT(nvarchar(128),SERVERPROPERTY('Edition'))").fetchone();req(tuple(v)==(st['database'],e['server_version'],e['edition']),'instance database/version');schema=a.schema_check(c,e);before=regression(a,b,m,c,prior_a,prior,keys);a.put(q.out/'prior_regression.json',before);a.put(q.out/'instance.json',st);a.put(q.out/'electricity_join_preflight.json',electricity_join_preflight(c));print('B03C_COLLATION_PREFLIGHT_PASS',flush=True)
        finally:con.close()
        for name,fn in [('electricity',electricity),('motus',motus),('mimit_charging',mimit),('eurostat',eurostat)]:
            t=time.monotonic();con=connect()
            try:
                proof=fn(a,b,m,con.cursor(),keys,root,ar,q.out);req(name=='electricity' or all(v['first_inserted']==0 for v in proof['tables'].values()),'previously committed group unexpectedly inserted rows');con.commit();a.put(q.out/(name+'.json'),{'proof':proof,'seconds':round(time.monotonic()-t,2)});status[name]='PASS';print('B03C_GROUP_PASS',name,flush=True)
            except Exception as exc:
                import traceback
                con.rollback();error=str(exc).replace(pwd,'[REDACTED]');status[name]={'status':'FAIL','error':error};a.put(q.out/(name+'_error.json'),{**status[name],'traceback':traceback.format_exc().replace(pwd,'[REDACTED]')});print('B03C_GROUP_FAIL',name,error,flush=True)
            finally:con.close()
            con=connect(True)
            try:req(a.schema_check(con.cursor(),e)==schema,'schema changed after group');req(regression(a,b,m,con.cursor(),prior_a,prior,keys)==before,'B03B regression after group')
            finally:con.close()
        con=connect(True)
        try:
            c=con.cursor();after=a.schema_check(c,e);reg=regression(a,b,m,c,prior_a,prior,keys);req(reg==before,'prior regression');counts={t:c.execute('SELECT COUNT_BIG(*) FROM '+a.ident(t)).fetchone()[0] for t in sorted(prior['counts'])};want={t:n+ADD.get(t,0) for t,n in prior['counts'].items()};a.put(q.out/'final_census.json',{'counts':counts,'expected':want,'schema_after':after,'prior_regression':reg,'database_files':a.qrows(c,"SELECT name,type_desc,size*8 AS allocated_kib,FILEPROPERTY(name,'SpaceUsed')*8 AS used_kib FROM sys.database_files"),'table_space':a.qrows(c,"SELECT OBJECT_NAME(p.object_id) AS table_name,SUM(p.reserved_page_count)*8 AS reserved_kib,SUM(p.used_page_count)*8 AS used_kib FROM sys.dm_db_partition_stats p WHERE OBJECT_SCHEMA_NAME(p.object_id)='wds' GROUP BY p.object_id ORDER BY table_name")});
            if all(status.get(k)=='PASS' for k in ('electricity','motus','mimit_charging','eurostat')):
                req(counts==want and sum(counts.values())==6113542,'B03C global census');status['integration']='PASS'
            else:status['integration']='PARTIAL'
        finally:con.close()
    except Exception as exc:
        error=str(exc).replace(pwd,'[REDACTED]') if pwd else str(exc);status['error']=error;print('B03C_FAIL',error,flush=True)
    finally:
        if locked:lock.rmdir()
    passed=status.get('integration')=='PASS';(q.out/'summary.json').write_text(json.dumps({'status':'PASS' if passed else 'PARTIAL','gates':status,'scope':'B03A+B03B+four B03C scopes; not full integrated database'},indent=2)+'\n',encoding='utf-8');zpath=q.out/'WDS_B03C_EVIDENCE.zip'
    with zipfile.ZipFile(zpath,'x',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(q.out.glob('*.json')):z.write(f,f.name)
    with zipfile.ZipFile(zpath) as z:req(z.testzip() is None,'evidence CRC')
    print('B03C_EVIDENCE',zpath,sha(zpath.read_bytes()),flush=True);print('B03C_PASS' if passed else 'B03C_PARTIAL',flush=True)
    if not passed:sys.exit(2)
if __name__=='__main__':main()
