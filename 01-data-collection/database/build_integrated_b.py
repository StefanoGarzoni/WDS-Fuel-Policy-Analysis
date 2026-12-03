#!/usr/bin/env python3
"""B03B: add six certified scopes to the exact persistent B03A instance."""
import argparse, contextlib, csv, gzip, hashlib, io, json, os, re, shutil, sys, tempfile, time, types, zipfile
from pathlib import Path

A_REF='47b0372e0b7a7c5b09d270a336394820ffbdd783'
A_BLOB='aab765cb6dc9449ff0c98a41bb115709e1a055d3'
A_EVID='f14e9ce588ade72f0a4ff41b071d7d9c823c1547f28f9d036774ad5d1eea8214'
DB='01-data-collection/database/'
F='01-data-collection/fuel-market/'
M='01-data-collection/electric-mobility/'
C3=M+'gap-recovery/final_20261202/'
PREFIXES=tuple(F+x+'/' for x in ('mimit-daily-prices','refined-wholesale','retail-margins','gap-recovery'))+tuple(M+x+'/' for x in ('ev-registrations','charging-infrastructure','italy-registrations'))+(C3,)
NEW_COUNTS={'station_fuel_prices':92833,'station_registry_snapshots':23977,'stations':23977,'reported_fuel_market_observations':3875,'reported_fuel_market_recovery_observations':10147,'ev_registrations':93503,'ev_fleet_impact':122,'charging_source_documents':487,'charging_infrastructure':12339,'eafo_companion_observations':5398,'unrae_report_snapshots':241,'unrae_registration_observations':65465,'unrae_european_market_observations':255,'unrae_november_native_tokens':10879}
NEW_SOURCES={'FUEL_MARKET__MIMIT_DAILY_PRICES','FUEL_MARKET__REFINED_WHOLESALE','FUEL_MARKET__RETAIL_MARGINS','ELECTRIC_MOBILITY__EV_REGISTRATIONS','ELECTRIC_MOBILITY__CHARGING_INFRASTRUCTURE','ELECTRIC_MOBILITY__ITALY_REGISTRATIONS'}
CIF_BASE='ce236d714fa0d67cfba20f9ceb2441bced85a74dade049cc093a8ec0056fbc9d'
CIF_REC='2013a6f03188f42d2a62b604a70cf8e4695ac36c90823f8656c90d7dd72c3375'
C3_RAW='764c4235446d0f4b37d2848957a0e475df4a1f60d9629dd5a764aa7c8c5253a0'
C3_NORM='4ac584deba6b4deb0d2bd1d4b087b9e13386c6eb92ab1833db5dab5acf3ab438'

def req(ok,msg):
    if not ok: raise ValueError(msg)

def read_a(a,path):
    req(a.sha(path)==A_EVID,'B03A evidence pin')
    with zipfile.ZipFile(path) as z:
        req(z.testzip() is None and len(z.namelist())==21 and len(set(z.namelist()))==21,'B03A evidence shape')
        x=json.loads(z.read('integrated_a.json')); st=json.loads(z.read('instance.json')); s=json.loads(z.read('summary.json'))
    req(s['status']=='PASS' and x['fact_and_series_rows']==4232015 and sum(x['counts'].values())==4232424,'B03A evidence census')
    req(len(x['counts'])==63 and len(x['snapshots'])==9 and len(x['source_registry'])==8,'B03A provenance census'); return x,st

def stage(a,bare,ga,root):
    rows=[r for r in ga['files'] if r['path'].startswith(PREFIXES)]
    req(len(rows)==403 and sum(r['bytes'] for r in rows)==74745054,'B03B staging census')
    actual={}
    for x in a.git(bare,'ls-tree','-r','-z',a.BASE,'--',*PREFIXES).split(b'\0'):
        if x:
            meta,path=x.split(b'\t',1); mode,kind,h=meta.decode().split(); req(kind=='blob' and mode in ('100644','100755'),'unexpected Git entry'); actual[path.decode()]=h
    req(actual=={r['path']:r['blob'] for r in rows},'B03B tree mismatch')
    for r in rows:
        p=root/r['path']; req(not r['lfs_pointer'] and p.resolve().is_relative_to(root.resolve()),'unsafe source path')
        b=a.git(bare,'cat-file','blob',r['blob']); req(a.blob(b)==r['blob'] and len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256'],'source blob mismatch '+r['path']); p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(b); req(a.sha(p)==r['sha256'],'disk readback '+r['path'])
    return {r['path']:r['sha256'] for r in rows}

def assets(a,repo,cache):
    raw=a.git(repo,'cat-file','blob','f0f2c804b122936f4abb0825ace2f4d1cb7a8272'); req(a.blob(raw)=='f0f2c804b122936f4abb0825ace2f4d1cb7a8272','asset inventory pin')
    selected=[r for r in json.loads(raw)['assets'] if re.search('cif-med-original|electric-mobility-(final-three|italy-registrations|unrae-)',r['tag'])]; req(len(selected)==8,'asset selection census')
    out={}; proof=[]
    for r in selected:
        p=cache/'releases'/r['tag']/r['name']; receipt=a.read(p.with_name(p.name+'.receipt.json')); identity={k:r[k] for k in ('tag','asset_id','name','bytes','sha256')}
        req(receipt['identity']==identity and p.stat().st_size==r['bytes'] and a.sha(p)==r['sha256'],'cached asset mismatch '+r['name']); out[r['sha256']]=p; proof.append(identity)
    p=cache/'WDS_CIF_MED_GAP_RECOVERY.zip'; req(p.stat().st_size==228289667 and a.sha(p)==CIF_REC,'CIF extra archive mismatch'); out[CIF_REC]=p
    return out,proof

def a_regression(a,c,prior):
    # Existing analytical tables are outside all B03B write sets.
    for t,n in prior['counts'].items():
        if t not in NEW_COUNTS and t not in ('data_sources','source_snapshots'):
            req(c.execute('SELECT COUNT_BIG(*) FROM '+a.ident(t)).fetchone()[0]==n,'B03A table count changed '+t)
    oldids={x['source_id'] for x in prior['source_registry']}
    oldreg=[x for x in a.qrows(c,'SELECT source_id,category,dataset_slug FROM wds.data_sources ORDER BY source_id') if x['source_id'] in oldids]
    olds=[x for x in a.qrows(c,'SELECT source_id,snapshot_sha256,raw_file_path FROM wds.source_snapshots ORDER BY source_id,snapshot_sha256') if x['source_id'] in oldids]
    req(oldreg==prior['source_registry'] and olds==prior['snapshots'],'B03A provenance changed')
    queries={
      'mase_ecb_month_pairs':"SELECT COUNT_BIG(*) FROM wds.v_fuel_prices_monthly p JOIN wds.v_exchange_rates_monthly e ON p.period_start=e.period_start WHERE p.source_id='MASE_MONTHLY_FUEL_PRICES' AND e.source_id='FUEL_MARKET__ECB_FX'",
      'mase_brent_month_pairs':"SELECT COUNT_BIG(*) FROM wds.v_fuel_prices_monthly p JOIN wds.v_brent_monthly b ON p.period_start=b.period_start WHERE p.source_id='MASE_MONTHLY_FUEL_PRICES'",
      'brent_ecb_daily_pairs':"SELECT COUNT_BIG(ecb_snapshot_sha256) FROM wds.v_brent_eur_daily",
      'brent_daily_total':"SELECT COUNT_BIG(*) FROM wds.v_brent_eur_daily",
      'mase_eu_week_pairs':"SELECT COUNT_BIG(*) FROM wds.v_fuel_prices_weekly p JOIN wds.v_eu_oil_bulletin_road_fuels b ON p.period_start=b.period_start AND b.geography_code='IT' AND b.product_code=CASE p.fuel_type WHEN 'petrol' THEN 'euro95' WHEN 'diesel' THEN 'diesel' END WHERE p.source_id='FUEL_MARKET__MASE_WEEKLY_PRICES' AND p.country_code='IT' AND b.source_id='FUEL_MARKET__EU_OIL_BULLETIN' AND b.with_tax_eur_l IS NOT NULL",
      'oil_expanded_numeric':"SELECT COUNT_BIG(*) FROM wds.v_oil_supply_all_observed"}
    got={k:c.execute(q).fetchone()[0] for k,q in queries.items()}; req(got==prior['joins'],'B03A join regression'); return got

def daily(a,root,connect,db):
    p=root/F/'mimit-daily-prices'; m=a.module(p/'load_daily_sqlserver.py'); m.install_schema=lambda cur:None
    for path,pin in ((m.PRICE_FILE,m.PRICE_HASH),(m.REG_FILE,m.REG_HASH)): req(a.sha(path)==pin,'daily original hash')
    with tempfile.TemporaryDirectory() as t:
        t=Path(t); m.process(t)
        for n in ('validation_report.json','mimit_daily_prices_2026-11-22.csv.gz','mimit_daily_registry_2026-11-22.csv.gz'): a.compare_replay(m.OUT/n,t/n)
    print('B03B_DAILY_RAW_REPLAY_PASS',flush=True)
    prices,reg=m.expected_prices(),m.expected_registry(); req(len(prices)==92833 and len(reg)==23977,'daily counts')
    con=connect(db)
    try:
        c=con.cursor(); before=[c.execute('SELECT COUNT_BIG(*) FROM '+t).fetchone()[0] for t in (m.P_TABLE,m.R_TABLE,'wds.stations')]
        req(all(x in (0,y) for x,y in zip(before,(92833,23977,23977))),'daily unexpected partial census')
    finally:con.close()
    r1=m.run_db('apply',prices,reg); r2=m.run_db('apply',prices,reg)
    req([r1[k] for k in ('inserted_prices','inserted_registry','inserted_station_ids')]==[y-x for x,y in zip(before,(92833,23977,23977))] and all(r2[k]==0 for k in ('inserted_prices','inserted_registry','inserted_station_ids')),'daily idempotence')
    req(r2['same_day_station_registry_joined_prices']==92833 and r2['unmatched_same_day_prices']==0,'daily join')
    return {'raw_replay':True,'before':before,'first':r1,'second':r2}

def scoped_index(c,table,fields,keys,sids):
    cols=','.join('['+k+']' for k in fields); q='SELECT '+cols+' FROM '+table+' WHERE source_id IN ('+','.join('?' for _ in sids)+')'; rows=[tuple(r) for r in c.execute(q,*sorted(sids))]
    i={tuple(r[fields.index(k)] for k in keys):r for r in rows}; req(len(i)==len(rows),'duplicate SQL key '+table); return i

def subset_delta(before,want):
    req(all(k in want and want[k]==v for k,v in before.items()),'existing scope differs from expected exact rows'); return len(want)-len(before)

def merge_scoped(c,m,table,rows,keys,sids):
    meta=m.columns(c,table); fields=[x[0] for x in meta]; rows=m.typed(rows,meta); want=m.index(rows,keys,fields)
    before=scoped_index(c,table,fields,keys,sids); delta=subset_delta(before,want)
    # Check real SQL typed stage, then insert only missing source keys. No UPDATE/DELETE.
    c.execute('DROP TABLE IF EXISTS #wds_b_stage'); c.execute('SELECT TOP(0) '+','.join('['+k+']' for k in fields)+' INTO #wds_b_stage FROM '+table); m.insert(c,'#wds_b_stage',meta,rows)
    req(m.sql_index(c,'#wds_b_stage',fields,keys)==want,'typed staging differs '+table)
    defs=list(c.execute('SELECT name,definition FROM sys.check_constraints WHERE parent_object_id=OBJECT_ID(?)',table)); violations={name:c.execute('SELECT COUNT_BIG(*) FROM #wds_b_stage WHERE NOT ('+d+')').fetchone()[0] for name,d in defs}; req(not any(violations.values()),'actual CHECK violation '+table)
    c.execute('DROP TABLE #wds_b_stage'); m.insert(c,table,meta,rows,keys); after=scoped_index(c,table,fields,keys,sids); req(after==want and len(after)-len(before)==delta,'first exact readback '+table)
    m.insert(c,table,meta,rows,keys); second=scoped_index(c,table,fields,keys,sids); req(second==want and len(second)==len(after),'second exact readback '+table)
    print('B03B_TABLE_PASS',table,delta,'second_inserted=0',flush=True); return {'expected':len(want),'first_inserted':delta,'second_inserted':0,'exact_readback_twice':True,'actual_checks':violations}

def load_modules(a,root):
    # Import the exact versioned joint gate without invoking its disposable main.
    p=root/C3; sys.path.insert(0,str(p)); return a.module(p/'run_final_three_sql.py')

def register(c,m,rows):
    return merge_scoped(c,m,'wds.data_sources',rows,('source_id',),{r['source_id'] for r in rows})

def cif(a,m,root,ar,connect,db):
    p=root/F/'refined-wholesale'; r=root/F/'gap-recovery'; base=a.module(p/'run_cif_sql_local.py'); gap=a.module(r/'run_gap_sql_local.py'); b,bmeta,bh=base.preflight(root,ar[CIF_BASE]); n,nmeta,nh=gap.preflight_recovery(ar[CIF_REC],r/'recovery_20261125')
    req(not set(bmeta)&set(nmeta) and len({x['observation_id'] for x in b+n})==14022,'CIF corpus identity')
    with tempfile.TemporaryDirectory() as t:
        t=Path(t); bo=t/'base'; no=t/'national'; ro=t/'recovery'
        with contextlib.redirect_stdout(io.StringIO()):
            a.module(p/'extract_cif.py').run(ar[CIF_BASE],bo); a.module(r/'extract_figisc_historical.py').run(ar[CIF_REC],no); a.module(r/'extract_recovered_reports.py').run(ar[CIF_REC],ro)
        for kind,slug in base.SLUGS.items():
            name=kind+'_observations.csv.gz'
            with gzip.open(bo/name,'rb') as x,gzip.open(root/F/slug/'processed'/name,'rb') as y: req(a.sha_stream(x)==a.sha_stream(y),'CIF base source replay '+kind)
        for folder,names in ((no,['figisc_historical_observations.csv.gz']),(ro,['recovered_wholesale.csv.gz','recovered_margin.csv.gz'])):
            for name in names:a.compare_replay(r/'recovery_20261125'/name,folder/name)
    for kind,slug in base.SLUGS.items():
        expected=[{k:str(x[k]) for k in gap.NEWCOLS} for x in sorted((x for x in n if x['dataset']==kind),key=lambda x:x['observation_id'])]
        with gzip.open(root/F/slug/'processed'/(kind+'_recovery_observations.csv.gz'),'rt',encoding='utf-8',newline='') as f:req(list(csv.DictReader(f))==expected,'routed CIF replay '+kind)
    print('B03B_CIF_RAW_REPLAY_PASS 14022',flush=True)
    sids=set(base.SOURCE_IDS.values()); url='https://osservaprezzi.mise.gov.it/garante-per-la-sorveglianza-dei-prezzi/monitoraggi-2/carburanti/relazione-trimestrale-carburanti'; src=[dict(source_id=sid,category='fuel-market',dataset_slug=base.SLUGS[k],official_url=url) for k,sid in base.SOURCE_IDS.items()]; meta={**bmeta,**nmeta}; pairs={(x['source_id'],x['source_snapshot_sha256']) for x in b+n}; req(len(pairs)==202,'CIF snapshot census')
    snaps=[dict(source_id=sid,snapshot_sha256=h,raw_file_path=meta[h]['relative_path'],retrieved_at=meta[h]['retrieved_at_utc'],published_at=None) for sid,h in sorted(pairs)]
    con=connect(db,False)
    try:
        c=con.cursor(); proof={'registry':register(c,m,src),'snapshots':merge_scoped(c,m,'wds.source_snapshots',snaps,('source_id','snapshot_sha256'),sids)}
        for table,cols,rows in [('wds.reported_fuel_market_observations',base.COLS,b),('wds.reported_fuel_market_recovery_observations',gap.NEWCOLS,n)]:proof[table]=merge_scoped(c,m,table,[{k:x[k] for k in cols} for x in rows],('observation_id',),sids)
        comb=[gap.base_extended(x) for x in b]+n; want={tuple(x[k] for k in gap.NEWCOLS)+(('base' if x['source_archive_sha256']==CIF_BASE else 'recovery'),) for x in comb}; got=[tuple(x) for x in c.execute('SELECT '+','.join('['+k+']' for k in gap.NEWCOLS+('corpus',))+' FROM wds.v_fuel_market_all_reported')]; req(len(got)==14022 and set(got)==want,'CIF unified view')
        gg=gap.expected_groups(comb); actual={tuple(x) for x in c.execute('SELECT '+','.join('['+k+']' for k in gap.GROUPCOLS)+',evidence_count,minimum_reported_value,maximum_reported_value,agreed_value FROM wds.v_fuel_market_all_series')}; req(gg==actual and len(gg)==6566 and sum(x[-1] is None for x in gg)==36,'CIF group regression')
        rr=gap.expected_pairs(n); got={tuple(x) for x in c.execute('SELECT quote_id,margin_id,source_snapshot_sha256,product,period_start,period_end,quote_series,margin_series,quote_eur_l,margin_eur_l FROM wds.v_recovery_report_components')}; req(got==rr and len(rr)==2348,'CIF recovery pairs')
        bg,bp=base.expected_views(b); got={tuple(x) for x in c.execute('SELECT '+','.join(base.GROUP_COLS)+',evidence_count,minimum_reported_value,maximum_reported_value,agreed_value FROM wds.v_reported_fuel_market_series')}; req(got==bg and len(bg)==2080,'CIF base groups'); got={tuple(x) for x in c.execute('SELECT quote_id,margin_id,source_snapshot_sha256,product,period_start,period_end,quote_series,margin_series,cif_med_eur_l,gross_margin_eur_l FROM wds.v_mimit_report_components')}; req(got==bp and len(bp)==1042,'CIF base pairs')
        req(c.execute('SELECT COUNT_BIG(*) FROM wds.v_fuel_market_all_reported o JOIN wds.source_snapshots s ON o.source_id=s.source_id AND o.source_snapshot_sha256=s.snapshot_sha256 AND o.source_path=s.raw_file_path').fetchone()[0]==14022,'CIF lineage');con.commit();return {'raw_replay':True,'tables':proof,'base_groups':2080,'base_pairs':1042,'combined_groups':6566,'conflicting_groups':36,'recovery_pairs':2348,'lineage':14022}
    except Exception:con.rollback();raise
    finally:con.close()

def final_three(a,m,root,index,ar,connect,db,out):
    def gbytes(repo,path):
        b=(root/path).read_bytes();req(hashlib.sha256(b).hexdigest()==index[path],'baseline staged pin '+path);return b
    m.gbytes=gbytes
    normal=out/'c3_normalized'; m.normalize(ar[C3_RAW],normal); p=root/C3; req((normal/'candidate_manifest.json').read_bytes()==(p/'candidate_manifest.json').read_bytes(),'C3 frozen manifest'); audit=m.verify(ar[C3_RAW],normal); req(m.jb(audit)==(p/'reviewer_audit.json').read_bytes(),'C3 coordinate QA')
    with zipfile.ZipFile(ar[C3_NORM]) as z:
        req(z.testzip() is None,'C3 normalized release CRC')
        for f in normal.iterdir():req(z.read(f.name)==f.read_bytes(),'C3 normalized release replay '+f.name)
    old,pins=m.baseline(root); new=m.new_data(normal); rows={k:old[k]+new[k] for k in m.T}; sids=set(m.SIDS.values()); req(len(sids)==3 and sids<=NEW_SOURCES,'C3 source IDs')
    src=[dict(source_id=m.SIDS[k],category='electric-mobility',dataset_slug=slug,official_url=url) for k,slug,url in [('ember','ev-registrations','https://ember-energy.org/data/monthly-ev-sales-data/'),('eafo','charging-infrastructure','https://alternative-fuels-observatory.ec.europa.eu/transport-mode/road'),('unrae','italy-registrations','https://www.unrae.it/dati-statistici/immatricolazioni')]]
    con=connect(db,False)
    try:
        c=con.cursor(); proof={'registry':register(c,m,src)}
        for k,t in m.T.items():proof[k]=merge_scoped(c,m,t,rows[k],m.KEYS[k],sids)
        v,_=m.views(c); counts={k:len(x) for k,x in v.items()}; req(counts=={'v_ember_monthly_ev_share':12667,'v_eafo_quarterly_public_points':952,'v_unrae_monthly_ev_counts':468},'C3 view census')
        ev=new['ember'][0]['source_snapshot_sha256']; uh=next(x['source_snapshot_sha256'] for x in new['unrae'] if x['table_key']=='powertrain'); fh=new['impact'][0]['source_snapshot_sha256']
        pairs=[tuple(x) for x in c.execute("SELECT e.source_date,e.drivetrain,e.registrations,u.registrations FROM wds.ev_registrations e JOIN wds.v_unrae_monthly_ev_counts u ON u.drivetrain=e.drivetrain AND u.period_start=e.period_start WHERE e.source_snapshot_sha256=? AND e.area='Italy' AND e.source_date BETWEEN '20260101' AND '20261101'",ev)]; req(len(pairs)==44 and all(x[2]==x[3] for x in pairs),'Ember UNRAE monthly pairs')
        nov=[x for x in pairs if x[0].month==11];req(len(nov)==4 and sorted(x[2] for x in nov)==[9760,16708,26468,132474],'November pairs')
        links=[tuple(x) for x in c.execute('SELECT f.area,f.latest_date,MAX(e.source_date) FROM wds.ev_fleet_impact f JOIN wds.ev_registrations e ON f.source_id=e.source_id AND f.area=e.area AND f.area_type=e.area_type WHERE f.source_snapshot_sha256=? AND e.source_snapshot_sha256=? GROUP BY f.area,f.latest_date',fh,ev)];req(len(links)==61 and all(x[1]==x[2] for x in links),'fleet date links')
        oldh=m.EPINS['monthly_ev_sales.csv']; join=dict(c.execute("SELECT e.source_snapshot_sha256,COUNT_BIG(*) FROM wds.v_ember_monthly_ev_share e JOIN wds.v_fuel_prices_monthly p ON p.country_code='IT' AND p.period_start=e.period_start WHERE e.iso3='ITA' AND p.source_id='MASE_MONTHLY_FUEL_PRICES' AND e.source_snapshot_sha256 IN (?,?) GROUP BY e.source_snapshot_sha256",oldh,ev).fetchall());req(join=={oldh:188,ev:188},'real integrated MASE join')
        oldfr=m.OLD_EAFO['france/ac_public_recharging_points_afir']; newfr=next(x['source_snapshot_sha256'] for x in new['eafo'] if x['geography']=='france' and x['metric']=='recharging_points_power_class')
        fr=[tuple(x) for x in c.execute('SELECT a.period_label,a.series_label,a.value,b.value FROM wds.charging_infrastructure a JOIN wds.charging_infrastructure b ON a.geography=b.geography AND a.period_label=b.period_label AND a.series_label=b.series_label WHERE a.source_snapshot_sha256=? AND b.source_snapshot_sha256=?',oldfr,newfr)];req(len(fr)==21 and all(x[2]==x[3] for x in fr),'France AC native pairs')
        con.commit();return {'tables':proof,'views':counts,'france_ac_pairs':21,'monthly_2026_pairs':44,'november_pairs':4,'fleet_links':61,'mase_pairs_by_vintage':join,'baseline_export_pins':pins,'new_raw_replay':True,'baseline_raw_full_replay':False,'baseline_original_archives_hash_verified':True}
    except Exception:con.rollback();raise
    finally:con.close()

def self_test():
    req(sum(NEW_COUNTS.values())==343498,'B03B additions including documents/dimension/native')
    req(subset_delta({1:('a',)},{1:('a',),2:('b',)})==1,'resume delta')
    for before in ({1:('bad',)},{3:('extra',)}):
        try:subset_delta(before,{1:('a',)})
        except ValueError:pass
        else:raise AssertionError('mutated scope accepted')
    print('B03B_SELF_TEST_PASS',flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path);p.add_argument('--cache',type=Path);p.add_argument('--b02',type=Path);p.add_argument('--b03a',type=Path);p.add_argument('--out',type=Path);p.add_argument('--self-test',action='store_true');q=p.parse_args();self_test()
    if q.self_test:return
    req(all((q.repo,q.cache,q.b02,q.b03a,q.out)) and not q.out.exists(),'fresh out and exact inputs required');q.out.mkdir(parents=True);lock=q.cache/'b03_lock';locked=False;pwd=None;status={};a=None
    try:
        import subprocess,pyodbc,fitz,openpyxl
        raw=subprocess.check_output(['git','-C',str(q.repo),'cat-file','blob',A_REF+':'+DB+'build_integrated_a.py']);req(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==A_BLOB,'B03A runner pin');a=types.ModuleType('b03a');exec(compile(raw,'build_integrated_a.py','exec'),a.__dict__)
        lock.mkdir();locked=True;req(shutil.disk_usage(q.cache).free>=20*1024**3,'less than 20 GiB host cache disk free');req(sys.version_info[:2]==(3,11) and pyodbc.version=='5.5.0' and fitz.VersionBind=='1.26.7' and openpyxl.__version__=='3.1.5','dependency versions');e,plan,ga=a.load_evidence(q.b02);prior,st=read_a(a,q.b03a);req(a.read(q.cache/'b03_instance.json')==st,'persistent instance missing or changed');bare=q.cache/'git_objects';req(a.oid(bare,'refs/wds/base')==a.BASE,'frozen Git cache');root=q.out/'staged';index=stage(a,bare,ga,root);ar,assetproof=assets(a,q.repo,q.cache);a.put(q.out/'inputs.json',{'staged_files':len(index),'staged_bytes':74745054,'release_assets':assetproof,'cif_git_archive_sha256':CIF_REC,'downloads':0});m=load_modules(a,root)
        actual,port,pwd=a.instance(q.cache,e);req(actual==st,'instance changed')
        def connect(d,auto=True):return pyodbc.connect(f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};DATABASE={d};UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes;',autocommit=auto,timeout=10)
        db=st['database'];con=None
        for i in range(90):
            try:con=connect(db);break
            except pyodbc.Error:time.sleep(2)
        req(con is not None,'existing DB unavailable; no replacement created')
        try:
            c=con.cursor();v=c.execute("SELECT DB_NAME(),CONVERT(nvarchar(128),SERVERPROPERTY('ProductVersion')),CONVERT(nvarchar(128),SERVERPROPERTY('Edition'))").fetchone();req(tuple(v)==(db,e['server_version'],e['edition']),'instance database/version mismatch');a.put(q.out/'schema_before.json',a.schema_check(c,e));a.put(q.out/'prior_regression.json',a_regression(a,c,prior));a.put(q.out/'instance.json',st)
        finally:con.close()
        os.environ.update(WDS_DB_SERVER='127.0.0.1,'+port,WDS_DB_NAME=db,WDS_DB_USER='sa',WDS_DB_PASSWORD=pwd,WDS_DB_DRIVER='ODBC Driver 18 for SQL Server',WDS_DB_ENCRYPT='yes',WDS_DB_TRUST_SERVER_CERTIFICATE='yes')
        for name,fn in [('daily',lambda:daily(a,root,connect,db)),('cif',lambda:cif(a,m,root,ar,connect,db)),('final_three',lambda:final_three(a,m,root,index,ar,connect,db,q.out))]:
            t=time.monotonic()
            try:
                proof=fn();a.put(q.out/(name+'.json'),{'proof':proof,'seconds':round(time.monotonic()-t,2)});status[name]='PASS';print('B03B_GROUP_PASS',name,flush=True)
            except Exception as exc:
                import traceback
                error=str(exc).replace(pwd,'[REDACTED]');status[name]={'status':'FAIL','error':error};a.put(q.out/(name+'_error.json'),{**status[name],'traceback':traceback.format_exc().replace(pwd,'[REDACTED]')});print('B03B_GROUP_FAIL',name,error,flush=True)
                con=connect(db)
                try:a.schema_check(con.cursor(),e)
                finally:con.close()
        con=connect(db)
        try:
            c=con.cursor();after=a.schema_check(c,e);reg=a_regression(a,c,prior); counts={t:c.execute('SELECT COUNT_BIG(*) FROM '+a.ident(t)).fetchone()[0] for t in sorted(prior['counts'])};want=dict(prior['counts']);want.update(NEW_COUNTS);want.update(data_sources=14,source_snapshots=911); allpass=all(status.get(k)=='PASS' for k in ('daily','cif','final_three'));a.put(q.out/'final_census.json',{'counts':counts,'expected':want,'schema_after':after,'b03a_joins':reg,'database_files':a.qrows(c,"SELECT name,type_desc,size*8 AS allocated_kib,FILEPROPERTY(name,'SpaceUsed')*8 AS used_kib FROM sys.database_files"),'table_space':a.qrows(c,"SELECT OBJECT_NAME(p.object_id) AS table_name,SUM(p.reserved_page_count)*8 AS reserved_kib,SUM(p.used_page_count)*8 AS used_kib FROM sys.dm_db_partition_stats p WHERE OBJECT_SCHEMA_NAME(p.object_id)='wds' GROUP BY p.object_id ORDER BY table_name")});
            if allpass:
                req({r['source_id'] for r in a.qrows(c,'SELECT source_id FROM wds.data_sources')}==({r['source_id'] for r in prior['source_registry']}|NEW_SOURCES),'final registry identity')
                req(counts==want and sum(counts.values())==4576830,'B03B final global census '+str({t:[want[t],counts[t]] for t in want if want[t]!=counts[t]}));status['integration']='PASS'
            else:status['integration']='PARTIAL'
        finally:con.close()
    except Exception as exc:
        error=str(exc).replace(pwd,'[REDACTED]') if pwd else str(exc);status['error']=error;print('B03B_FAIL',error,flush=True)
    finally:
        os.environ.pop('WDS_DB_PASSWORD',None)
        if locked:lock.rmdir()
    passed=status.get('integration')=='PASS';(q.out/'summary.json').write_text(json.dumps({'status':'PASS' if passed else 'PARTIAL','gates':status,'scope':'B03A plus six B03B sources; C3 baseline full raw replay pending; no full database certification'},indent=2)+'\n',encoding='utf-8');zpath=q.out/'WDS_B03B_EVIDENCE.zip'
    with zipfile.ZipFile(zpath,'x',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(q.out.glob('*.json')):z.write(f,f.name)
    with zipfile.ZipFile(zpath) as z:req(z.testzip() is None,'evidence CRC')
    print('B03B_EVIDENCE',zpath,hashlib.sha256(zpath.read_bytes()).hexdigest(),flush=True);print('B03B_PASS' if passed else 'B03B_PARTIAL',flush=True)
    if not passed:sys.exit(2)
if __name__=='__main__':main()
