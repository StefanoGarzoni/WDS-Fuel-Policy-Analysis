#!/usr/bin/env python3
"""S08 bounded actual retrospective joins. No bulk SQL reload or schema changes."""
import argparse, collections, csv, datetime as dt, gzip, hashlib, io, json, os, re, secrets, shutil, subprocess, time, zipfile
from decimal import Decimal
from pathlib import Path
import prepare_cat4_handoff as handoff

PREFIX='01-data-collection/socioeconomic-demand/'
REPO='StefanoGarzoni/WDS-Fuel-Policy-Analysis'
FINAL=('WDS_CAT4_FINAL_INCREMENTAL_20261208-172210-739505_EVIDENCE.zip','7a336fa6505013fea04ce29daeecc6d171f2441901062f0c0f738aede690ba4b',9,'CAT4_FINAL_INCREMENTAL_OWNER_PASS_REVIEW_PENDING')
NATIVE=('WDS_CAT4_REMAINING_BOUNDED_20261207-161102-065976_EVIDENCE.zip','4410bd4777e9e525baf2d7139a9cbae93bcb1c3a68c856e6dfcc35a444e473cd',8,'CAT4_REMAINING_BOUNDED_OWNER_PASS_REVIEW_PENDING')
NUMBERED=('WDS_CAT4_NUMBERED_FULL_20261207-150422-273832_EVIDENCE.zip','eb54fbaf3ee4e029a7b250c827f6f2394d4a94063144b14b85a9c2348163ea84',4,'CAT4_NUMBERED_FULL_OWNER_PASS_REVIEW_PENDING')
PRICE='0bba4a43ce576f79089c01663062ef964eb9dd72'
IMAGE='sha256:4525e3efac9f3e241cb003bb2ff2a82818b502f37e12049d788b1a9fa7e13b7f'
COUNTRIES=('IT','DE','FR','ES')
MONTHS={f'{y}-{m:02}' for y in range(2019,2026) for m in range(1,13)}
HICP=('prc_hicp_midx','prc_hicp_manr','prc_hicp_mmor','prc_hicp_mv12r','prc_hicp_minr')
GIB=1024**3

def req(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n',encoding='utf-8')
def run(*a,env=None):
    return subprocess.check_output([str(x) for x in a],stderr=subprocess.STDOUT,env=env,timeout=240)
def git(a,path):return run('git','-C',a.repo,'cat-file','blob',a.head+':'+PREFIX+path)
def verified(downloads,spec):
    name,pin,count,status=spec;p=downloads/name
    req(digest(p)==pin,'ZIP pin '+name)
    with zipfile.ZipFile(p) as z:
        q=json.loads(z.read('gate_report.json'));names=z.namelist()
        req(z.testzip() is None and len(names)==len(set(names)),'ZIP CRC/inventory')
        req(q['status']==status and len(q['gates'])==count and set(q['gates'].values())=={'PASS'},'prior gate '+name)
        req(set(names)=={'gate_report.json'}|{x['path'] for x in q['outputs']},'manifest inventory')
        for x in q['outputs']:
            b=z.read(x['path']);req(len(b)==x['bytes'] and sha(b)==x['sha256'],'member SHA '+x['path'])
    return p

def period(raw,grain):
    raw=raw.strip()
    if grain=='A':req(re.fullmatch(r'\d{4}',raw),'annual period '+raw);return raw
    if grain=='M':req(re.fullmatch(r'\d{4}-(0[1-9]|1[0-2])',raw),'monthly period '+raw);return raw
    m=re.fullmatch(r'(\d{4})-?Q([1-4])',raw);req(m is not None,'quarterly period '+raw)
    return m[1]+'-Q'+m[2]

def price_inputs(a):
    raw=run('git','-C',a.repo,'cat-file','blob',PRICE)
    req(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==PRICE,'price blob')
    rows=list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))))
    req(len(rows)==740 and all(x['country_code']=='IT' and x['frequency']=='month' and x['source_id']=='MASE_MONTHLY_FUEL_PRICES' for x in rows),'price source')
    p=[(x['date'][:7],x['fuel_type'],x['retail_price_eur_l']) for x in rows if x['date'][:7] in MONTHS and x['fuel_type'] in ('petrol','diesel') and x['service_mode']=='self_service']
    req(len(p)==168 and {(m,f) for m,f,v in p}=={(m,f) for m in MONTHS for f in ('petrol','diesel')},'price key census')
    req(all(Decimal(v).is_finite() and Decimal(v)>0 for m,f,v in p),'price domain')
    return sorted(p)

def add(rows,scope,key,geo,grain,p,token,locator):
    p=period(p,grain)
    if not 2019<=int(p[:4])<=2025:return
    req(geo in COUNTRIES and isinstance(token,str) and 0<len(token)<=128,'control geography/token')
    parts=token.split();req(parts,'empty token')
    if parts[0]==':':return
    req(Decimal(parts[0]).is_finite(),'control numeric domain')
    series=sha(js(key).encode())
    rows.append((scope,series,geo,grain,p,token,locator))

def euro(a,qa,code,rows,coverage):
    q=qa[code];path=a.euro_cache/'eurostat-native-3ff2a8e779a3'/(code+'.jsonl.gz')
    req(digest(path)==q['output_sha256'],'native pin '+code)
    grain='A' if code in ('nama_10r_2hhinc','road_go_ta_tott') else 'Q'
    seen=set();series=0;cells=0;regional=collections.Counter()
    with gzip.open(path,'rt',encoding='utf-8') as f:
        h=json.loads(f.readline());dims=h['dimensions'];axis=h['axis_native']
        req(h['code']==code and h['data_sha256']==q['data_sha256'] and h['metadata_sha256']==q['metadata_sha256'],'header identity '+code)
        req(len(axis)==q['axis_columns'] and len(set(dims))==len(dims) and 'geo' in dims and 'freq' in dims,'axis/dimensions')
        for rid,line in enumerate(f,2):
            row,key,runs=json.loads(line);req(row==rid and key not in seen,'native row identity');seen.add(key)
            d=dict(zip(dims,key.split(',')));req(len(d)==len(key.split(','))==len(dims),'native key shape')
            geo=d['geo'];core=code!='nama_10r_2hhinc' or (d.get('na_item')=='B6N' and d.get('direct')=='BAL' and d.get('unit')=='EUR_HAB')
            if not core:continue
            if geo not in COUNTRIES:
                if code=='nama_10r_2hhinc' and any(geo.startswith(c) for c in COUNTRIES):regional[geo]+=1
                continue
            req(d['freq']==grain,'native grain')
            series+=1;pos=0
            for n,token in runs:
                req(type(n) is int and n>0 and pos+n<=len(axis),'run bounds')
                for i in range(pos,pos+n):
                    before=len(rows);add(rows,code,key,geo,grain,axis[i],token,f'{q["data_sha256"]}:{rid}:{i+1}')
                    cells+=len(rows)-before
                pos+=n
            req(pos==len(axis),'run width')
    req(len(seen)==q['series'] and series>0 and cells>0,'selected native census '+code)
    coverage[code]={'native_export_sha256':q['output_sha256'],'selected_national_series':series,'study_numeric':cells,'regional_prefix_codes_not_joined':dict(regional),'rule':'B6N/BAL/EUR_HAB national only; regional codes need NUTS concordance' if code=='nama_10r_2hhinc' else 'All national native freight series; no sum of totals/components or annual/quarterly merge'}

def extracts(z,rows):
    for code in HICP:
        vals=json.loads(z.read(code+'_comparison.json'));start=len(rows)
        for unit,geo,p,value,flag in vals:
            add(rows,code,[unit,geo,'TOTAL' if code=='prc_hicp_minr' else 'CP00'],geo,'M',p,value+(' '+flag if flag else ''),f'prior_sql_extract:{code}:{unit}:{geo}:{p}')
        req(len(rows)>start,'HICP empty '+code)
    # All actual GDP national observations for the verified shared measure,
    # retaining complete edition/valuation/adjustment identity; no vintage preference.
    for key,p,raw,sa,oa in json.loads(z.read('gdp_quarterly_comparison.json')):
        d=dict(json.loads(key))
        if d.get('REF_AREA')!='IT':continue
        req(d.get('DATA_TYPE_AGGR')=='B1GQ_B_W2_S1' and d.get('FREQ')=='Q','GDP scope')
        add(rows,'gdp_quarterly',key, 'IT','Q',p,raw,'prior_sql_extract:gdp:'+sha(key.encode())+':'+p+':'+sha(js([sa,oa]).encode()))

def price_periods(prices):
    c=collections.Counter()
    for month,fuel,v in prices:
        year=month[:4];quarter=year+'-Q'+str((int(month[5:])-1)//3+1)
        for grain,p in [('M',month),('Q',quarter),('A',year)]:c[grain,p,fuel]+=1
    req(all(n=={'M':1,'Q':3,'A':12}[g] for (g,p,f),n in c.items()),'incomplete price periods')
    return c

def expected(rows,prices):
    pp=price_periods(prices)
    out=[]
    for scope,series,geo,grain,p,token,loc in rows:
        if geo!='IT':continue
        for fuel in ('petrol','diesel'):
            k=(grain,p,fuel)
            if k in pp:out.append((scope,series,geo,grain,p,token,loc,fuel,pp[k]))
    return sorted(out)

def sql(rows,prices):
    import pyodbc
    req(run('docker','info','--format','{{.OSType}}').decode().strip()=='linux','Linux Docker required')
    req(run('docker','image','inspect',IMAGE,'--format','{{.Id}}').decode().strip()==IMAGE,'SQL image pin')
    name='wds-cat4-s08-'+secrets.token_hex(6);pwd='Wds!'+secrets.token_urlsafe(24)+'9a'
    env=os.environ.copy();env['MSSQL_SA_PASSWORD']=pwd;created=False;conn=None
    try:
        run('docker','run','-d','--name',name,'--label','wds.cat4.s08=true','--memory','3g','--cpus','2','-e','ACCEPT_EULA=Y','-e','MSSQL_PID=Developer','-e','MSSQL_SA_PASSWORD','-e','MSSQL_MEMORY_LIMIT_MB=2048','-p','127.0.0.1::1433',IMAGE,env=env);created=True
        port=run('docker','port',name,'1433/tcp').decode().strip().rsplit(':',1)[1]
        end=time.monotonic()+240
        while time.monotonic()<end:
            try:conn=pyodbc.connect(f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes;DATABASE=master',timeout=3,autocommit=True);break
            except pyodbc.Error:time.sleep(3)
        req(conn is not None,'SQL startup');cur=conn.cursor()
        version=cur.execute("SELECT CONVERT(varchar(128),SERVERPROPERTY('ProductVersion'))").fetchone()[0];req(version=='16.0.4325.4','SQL version')
        cur.execute("CREATE TABLE #controls(scope varchar(64),series char(64),geo char(2),grain char(1),period varchar(10),token nvarchar(128),locator varchar(256),PRIMARY KEY(scope,series,period))")
        cur.execute("CREATE TABLE #price(month char(7),fuel varchar(16),price decimal(18,8),PRIMARY KEY(month,fuel))")
        cur.executemany("INSERT INTO #controls VALUES(?,?,?,?,?,?,?)",rows)
        cur.executemany("INSERT INTO #price VALUES(?,?,CONVERT(decimal(18,8),?))",prices)
        req(sorted(tuple(r) for r in cur.execute("SELECT * FROM #controls"))==sorted(rows),'SQL exact control readback')
        req(sorted((m,f,Decimal(v)) for m,f,v in prices)==sorted(tuple(r) for r in cur.execute("SELECT * FROM #price")),'SQL price readback')
        q="""WITH pp AS (
          SELECT 'M' grain,CONVERT(varchar(10),month) period,fuel,COUNT(*) n FROM #price GROUP BY month,fuel
          UNION ALL SELECT 'Q',LEFT(month,4)+'-Q'+CONVERT(varchar(1),(CONVERT(int,RIGHT(month,2))-1)/3+1),fuel,COUNT(*) FROM #price GROUP BY LEFT(month,4),(CONVERT(int,RIGHT(month,2))-1)/3+1,fuel
          UNION ALL SELECT 'A',LEFT(month,4),fuel,COUNT(*) FROM #price GROUP BY LEFT(month,4),fuel)
          SELECT c.*,p.fuel,p.n FROM #controls c JOIN pp p ON c.grain=p.grain AND c.period=p.period WHERE c.geo='IT'"""
        actual=sorted(tuple(r) for r in cur.execute(q));want=expected(rows,prices)
        req(actual==want and actual,'SQL period join exact readback')
        req(all(x[2]=='IT' and x[-1]=={'M':1,'Q':3,'A':12}[x[3]] for x in actual),'geography/grain guard')
        monthly=sorted(tuple(r) for r in cur.execute("SELECT c.scope,c.series,c.period,c.token,p.fuel,p.price FROM #controls c JOIN #price p ON c.period=p.month WHERE c.geo='IT' AND c.grain='M'"))
        pm={(m,f):Decimal(v) for m,f,v in prices}
        want_month=sorted((r[0],r[1],r[4],r[5],r[7],pm[r[4],r[7]]) for r in want if r[3]=='M')
        req(monthly==want_month and monthly,'exact monthly price value join')
        req({r[0] for r in actual}=={r[0] for r in rows},'unmatched entire analytical scope')
        return {'monthly_price_value_pairs':len(monthly),'monthly_price_value_sha256':sha(js([list(r[:-1])+[str(r[-1])] for r in monthly]).encode()),'status':'BOUNDED_REAL_S08_PERIOD_JOIN_PASS','server_version':version,'control_rows':len(rows),'price_rows':len(prices),'joined_rows':len(actual),'joined_by_scope':dict(collections.Counter(x[0] for x in actual)),'exact_join_sha256':sha(js(actual).encode()),'rule':'Retrospective national IT same-grain period association only. Annual/quarter price month coverage, not monthly broadcast or average. No release-time inference, regional mapping, provider sum, vintage splice or permanent load.'}
    finally:
        if conn is not None:conn.close()
        if created:run('docker','rm','-f','-v',name)

def selftest():
    req(period('2020Q2','Q')==period('2020-Q2','Q'),'quarter fixture')
    try:period('2020-02','A')
    except ValueError:pass
    else:raise AssertionError('monthly accepted as annual')
    ps=[(m,f,'1.2') for m in sorted(MONTHS) for f in ('petrol','diesel')]
    r=[('test','a','IT','A','2020','1','src'),('test','b','FR','A','2020','1','src'),('test','c','IT','Q','2020-Q2','1','src')]
    q=expected(r,ps);req(len(q)==4 and {v[-1] for v in q}=={3,12},'join fixture')
    print('S08_SELF_TEST_PASS',flush=True)

def main(a):
    selftest();out=a.downloads/('WDS_CAT4_S08_'+dt.datetime.now().strftime('%Y%m%d-%H%M%S-%f'));out.mkdir()
    gates={};error=None
    try:
        latest,native,numbered=[verified(a.downloads,s) for s in (FINAL,NATIVE,NUMBERED)];gates['prior_proofs']='PASS'
        with zipfile.ZipFile(numbered) as z:
            t=json.loads(z.read('tourism_join_qa.json'))
            req(t['status']=='BOUNDED_REAL_S08_TOURISM_PASS' and t['provider_pairs']==1008 and t['price_pairs']==168 and t['months']==84,'prior tourism join')
        with zipfile.ZipFile(latest) as z:
            p=json.loads(z.read('publication_report.json'));s=json.loads(z.read('sql_qa.json'))
            req(s['delta_rows']==2702 and s['delta_visible_candidates']==2351 and not any(s['repeat'].values()),'delta SQL proof')
            remote=json.loads(run('gh','api','repos/'+REPO+'/releases/tags/'+p['tag']))
            req(remote['id']==p['release_id'] and not remote['draft'],'release identity')
            assets={x['name']:x for x in remote['assets']}
            for name,q in p['published'].items():
                x=assets[name];req(x['id']==q['id'] and x['size']==q['bytes'] and x['digest']=='sha256:'+q['sha256'] and x['state']=='uploaded','release pin '+name)
        gates['publication']='PASS'
        qa={x['code']:x for x in json.loads(git(a,'eurostat_native_matrix_qa.json'))['flows']}
        prices=price_inputs(a);rows=[];coverage={}
        for code in ('nama_10r_2hhinc','road_go_ta_tott','road_go_tq_tott'):euro(a,qa,code,rows,coverage)
        with zipfile.ZipFile(native) as z:extracts(z,rows)
        req(len(rows)==len({(r[0],r[1],r[4]) for r in rows}),'duplicate analytical native key')
        counts=collections.Counter((r[0],r[2],r[3]) for r in rows)
        period_sets=collections.defaultdict(set)
        for scope,series,geo,grain,p,token,loc in rows:period_sets[scope,series,geo,grain].add(p)
        full={'M':MONTHS,'Q':{f'{y}-Q{q}' for y in range(2019,2026) for q in range(1,5)},'A':{str(y) for y in range(2019,2026)}}
        gaps=collections.Counter();series_counts=collections.Counter()
        for (scope,series,geo,grain),ps in period_sets.items():
            gaps[scope,geo,grain]+=len(full[grain]-ps);series_counts[scope,geo,grain]+=1
        write(out/'selected_coverage.json',{'prior_tourism_join':t,'series_gaps':[{'scope':s,'geo':g,'grain':f,'nonempty_series':series_counts[s,g,f],'missing_periods_within_nonempty_series':n} for (s,g,f),n in sorted(gaps.items())],'status':'NATIVE_STUDY_COVERAGE_PASS','counts':[{'scope':s,'geo':g,'grain':f,'numeric':n} for (s,g,f),n in sorted(counts.items())],'details':coverage,'rows_sha256':sha(js(sorted(rows)).encode()),'rule':'Missing observations are not filled; regional prefixes are not geographic concordances; all GDP editions and HICP classification/base/rate scopes remain distinct.'})
        gates['coverage']='PASS';print('S08_SELECTED_COVERAGE_PASS',len(rows),flush=True)
        req(shutil.disk_usage(a.downloads).free>=4*GIB,'4 GiB scratch guard')
        report=sql(rows,prices);write(out/'s08_sql_qa.json',report);gates['sql']='PASS';print(report['status'],report['joined_rows'],flush=True)
        write(out/'archival.json',handoff.publish_evidence(a.repo,a.downloads,a.head,files={FINAL[0]:FINAL[1]}));gates['archive']='PASS'
    except Exception as ex:error=str(ex);print('S08_ERROR',error,flush=True)
    status='CAT4_S08_OWNER_PASS_REVIEW_PENDING' if len(gates)==5 and set(gates.values())=={'PASS'} and error is None else 'CAT4_S08_PARTIAL'
    write(out/'gate_report.json',{'status':status,'error':error,'gates':gates,'runner_sha256':digest(Path(__file__)),'outputs':[{'path':p.name,'bytes':p.stat().st_size,'sha256':digest(p)} for p in sorted(out.iterdir()) if p.is_file()]})
    zp=out.with_name(out.name+'_EVIDENCE.zip')
    with zipfile.ZipFile(zp,'x',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(out.iterdir()):
            if p.is_file():z.write(p,p.name)
    with zipfile.ZipFile(zp) as z:req(z.testzip() is None,'ZIP CRC')
    print(status,'\nEVIDENCE:',zp,'\nSHA256:',digest(zp),flush=True)
    return 0 if status.endswith('REVIEW_PENDING') else 2

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--self-test',action='store_true');p.add_argument('--head')
    for k in ('repo','downloads','euro-cache'):p.add_argument('--'+k,type=Path)
    a=p.parse_args()
    if a.self_test:selftest()
    else:
        req(a.head and all(getattr(a,k) is not None for k in ('repo','downloads','euro_cache')),'required arguments')
        raise SystemExit(main(a))
