#!/usr/bin/env python3
"""Full official Eurostat macro originals, resumable receipt cache, strict TSV census."""
import argparse, collections, datetime as dt, gzip, hashlib, json, re, tempfile, time, urllib.error, urllib.request, zipfile
from pathlib import Path
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET
API='https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/'
CODES={'nama_10r_2hhinc':'A','prc_hicp_midx':'M','prc_hicp_manr':'M','prc_hicp_mmor':'M','prc_hicp_mv12r':'M','prc_hicp_minr':'M','nrg_ti_oilm':'M','nrg_stk_oilm':'M'}
REFRESH_ONLY={'nrg_ti_oilm','nrg_stk_oilm'}
MAX_BYTES=250*1024**2
MAX_CELLS=150_000_000
TOKEN=re.compile(r'(?P<value>[:]|[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)(?:\s+(?P<flag>[^\s]+(?:\s+[^\s]+)*))?\Z')
def require(ok,msg):
    if not ok:raise ValueError(msg)
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(p,o):
    t=p.with_suffix('.tmp');t.write_bytes((json.dumps(o,sort_keys=True,ensure_ascii=False,indent=2)+'\n').encode());t.replace(p)
def tag(e):return e.tag.rsplit('}',1)[-1]
def profile(p,code):
    freq=CODES[code];keys=set();observed=set();counts=collections.Counter();flags=collections.Counter();codes=collections.defaultdict(set);geo_periods=collections.defaultdict(set)
    with gzip.open(p,'rt',encoding='utf-8-sig',newline='') as f:
        h=f.readline().rstrip('\r\n').split('\t');head,sep,time_id=h[0].partition('\\');dims=head.split(',');periods=[t.strip() for t in h[1:]]
        require(sep and time_id.upper()=='TIME_PERIOD' and len(set(dims))==len(dims) and {'freq','geo','unit'}<=set(dims),'TSV dimension header')
        require(periods and len(periods)==len(set(periods)),'period header');pattern=r'\d{4}' if freq=='A' else r'\d{4}-(0[1-9]|1[0-2])'
        require(all(re.fullmatch(pattern,t) and int(t[:4])>=1970 for t in periods),'invalid/out-of-scope period')
        for line,row in enumerate(f,2):
            v=row.rstrip('\r\n').split('\t');require(len(v)==len(h),'row width '+str(line));k=tuple(v[0].split(','));require(len(k)==len(dims) and all(k) and k not in keys,'invalid/duplicate series '+str(line));keys.add(k);d=dict(zip(dims,k));require(d['freq']==freq,'frequency')
            for name,val in d.items():codes[name].add(val)
            for period,cell in zip(periods,v[1:]):
                counts['positions']+=1;require(counts['positions']<=MAX_CELLS,'cell limit');m=TOKEN.fullmatch(cell.strip());require(m is not None,'unrecognized native token '+str(line)+' '+repr(cell[:100]));value=m['value'];flag=m['flag'] or '';flags[('missing' if value==':' else 'numeric')+'|'+flag]+=1
                if value==':':counts['missing']+=1
                else:
                    counts['numeric']+=1;observed.add(period)
                    if d['geo'] in ('IT','DE','FR','ES'):geo_periods[d['geo']].add(period)
    require(keys and observed,'empty observations')
    return dict(dimensions=dims,series=len(keys),period_columns=sorted(periods),observed_periods=sorted(observed),counts=dict(counts),flags=dict(flags),dimension_codes={k:sorted(v) for k,v in codes.items()},study_geography_periods={k:sorted(v) for k,v in geo_periods.items()})
def structure(p,code):
    with p.open('rb') as f:root=ET.parse(f).getroot()
    require(tag(root)=='Structure','not SDMX structure')
    flows=[e for e in root.iter() if tag(e)=='Dataflow' and (e.get('id') or '').lower()==code and e.get('agencyID')=='ESTAT'];require(len(flows)==1,'wrong/multiple dataflow identities')
    refs=[e for e in flows[0].iter() if tag(e)=='Ref' and e.get('class')=='DataStructure'];require(len(refs)==1,'DSD reference')
    ref={k:refs[0].get(k) for k in ('agencyID','id','version')};ds=[e for e in root.iter() if tag(e)=='DataStructure' and all(e.get(k)==v for k,v in ref.items())];require(len(ds)==1,'referenced DSD absent');cl=[e for e in root.iter() if tag(e)=='Codelist' and e.get('id')];require(cl,'codelists absent')
    return dict(flow=code,version=flows[0].get('version'),dsd=ref,codelists=len(cl))
def url(code,kind):
    return API+(f'data/{code.upper()}?format=TSV&compressed=true' if kind=='data' else f'dataflow/ESTAT/{code.upper()}?references=descendants')
def allowed(u):
    p=urlsplit(u);return p.scheme=='https' and p.hostname=='ec.europa.eu' and p.port in (None,443) and not p.username and not p.password
class Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        require(allowed(newurl),'unexpected redirect');return super().redirect_request(req,fp,code,msg,headers,newurl)
def collect(out):
    out.mkdir(parents=True,exist_ok=True);raw=out/'raw';raw.mkdir(exist_ok=True);state=out/'receipts.json';rs=json.loads(state.read_bytes()) if state.exists() else {};opener=urllib.request.build_opener(Redirect());blocked=False
    for code in CODES:
        for kind in ('structure','data'):
            k=code+':'+kind;u=url(code,kind);old=rs.get(k)
            if old and old['status']=='OK':
                p=out/old['path'];require(old['url']==u and p.stat().st_size==old['size_bytes'] and digest(p)==old['sha256'],'cache mismatch '+k);print('REUSE',k,flush=True);continue
            if blocked:continue
            temp=out/'download.partial';time.sleep(3)
            try:
                accept='application/vnd.sdmx.structure+xml;version=2.1' if kind=='structure' else '*/*'
                with opener.open(urllib.request.Request(u,headers={'Accept':accept,'Accept-Encoding':'identity','User-Agent':'WDS academic statistical acquisition'}),timeout=180) as res,temp.open('wb') as f:
                    require(res.status==200 and allowed(res.geturl()),'HTTP status/host');n=0
                    while True:
                        b=res.read(1024**2)
                        if not b:break
                        n+=len(b);require(n<=MAX_BYTES,'object limit');f.write(b)
                    length=res.headers.get('Content-Length');require(length is None or n==int(length),'response length');meta={'final_url':res.geturl(),'content_type':res.headers.get('Content-Type'),'last_modified':res.headers.get('Last-Modified'),'etag':res.headers.get('ETag')}
                q=profile(temp,code) if kind=='data' else structure(temp,code);h=digest(temp);p=raw/(h+('.tsv.gz' if kind=='data' else '.xml'))
                if p.exists():require(digest(p)==h,'raw collision');temp.unlink()
                else:temp.replace(p)
                rs[k]=dict(status='OK',code=code,kind=kind,url=u,sha256=h,size_bytes=n,path=p.relative_to(out).as_posix(),retrieved_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),profile=q,**meta);print('OK',k,n,q.get('counts',''),flush=True)
            except Exception as e:
                rs[k]=dict(status='FAILED',url=u,code=code,kind=kind,error=str(e)[:500]);print('FAILED',k,str(e)[:300],flush=True)
                if isinstance(e,urllib.error.HTTPError) and e.code in (403,429):blocked=True
            finally:temp.unlink(missing_ok=True);save(state,rs)
    expected={c+':'+k for c in CODES for k in ('data','structure')};ok={k for k,v in rs.items() if v['status']=='OK'};require(set(rs)<=expected,'unexpected cache receipts');paths={v['path'] for v in rs.values() if v['status']=='OK'};require(paths=={p.relative_to(out).as_posix() for p in raw.iterdir()},'raw inventory');complete=ok==expected
    save(out/'manifest.json',dict(status='ACQUISITION_COMPLETE_REVIEW_PENDING' if complete else 'ACQUISITION_PARTIAL',codes=CODES,refresh_only=sorted(REFRESH_ONLY),receipts=rs,completed=len(ok),expected=len(expected)))
    zpath=out.parent/(out.name+'_'+dt.datetime.now().strftime('%Y%m%d-%H%M%S')+'_EVIDENCE.zip')
    with zipfile.ZipFile(zpath,'x',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for p in sorted(out.rglob('*')):
            if p.is_file():z.write(p,p.relative_to(out).as_posix())
    with zipfile.ZipFile(zpath) as z:require(z.testzip() is None,'ZIP CRC')
    print('ACQUISITION_COMPLETE_REVIEW_PENDING' if complete else 'ACQUISITION_PARTIAL',len(ok),'/',len(expected),'EVIDENCE:',zpath,'SHA256:',digest(zpath),flush=True);return 0 if complete else 2

def selftest():
    for code in CODES:
        require(url(code,'structure')==API+'dataflow/ESTAT/'+code.upper()+'?references=descendants','structure URL contract')
        require(url(code,'data')==API+'data/'+code.upper()+'?format=TSV&compressed=true','unchanged data URL contract')
    with tempfile.TemporaryDirectory() as t:
        p=Path(t)/'fixture.gz';h='freq,unit,geo\\TIME_PERIOD\t2024\t2023\n';row='A,EUR,IT\t0 p\t: @C\n'
        p.write_bytes(gzip.compress((h+row).encode()));q=profile(p,'nama_10r_2hhinc');require(q['counts']=={'positions':2,'numeric':1,'missing':1} and q['flags']=={'numeric|p':1,'missing|@C':1},'fixture census')
        for s in (h+row+row,h+'M,EUR,IT\t1\t2\n',h+'A,EUR,IT\tgarbage\t2\n',h+'A,EUR,IT\t1\n',h.replace('2023','2024')+row):
            p.write_bytes(gzip.compress(s.encode()))
            try:profile(p,'nama_10r_2hhinc')
            except ValueError:pass
            else:raise AssertionError('bad TSV accepted')
            p.unlink()
        p.write_bytes(b'html')
        try:profile(p,'nama_10r_2hhinc')
        except gzip.BadGzipFile:pass
        else:raise AssertionError('non-gzip accepted')
        x='<Structure><Dataflow agencyID="ESTAT" id="NAMA_10R_2HHINC" version="1.0"><Structure><Ref agencyID="ESTAT" id="D" version="1.0" class="DataStructure"/></Structure></Dataflow><DataStructure agencyID="ESTAT" id="D" version="1.0"/><Codelist id="GEO"/></Structure>'
        p.write_bytes(x.encode());require(structure(p,'nama_10r_2hhinc')['codelists']==1,'structure fixture')
        for bad in (x.replace('id="NAMA_10R_2HHINC"','id="OTHER"'),x.replace('<DataStructure agencyID="ESTAT" id="D" version="1.0"/>',''),x.replace('<Codelist id="GEO"/>','')):
            p.write_bytes(bad.encode())
            try:structure(p,'nama_10r_2hhinc')
            except ValueError:pass
            else:raise AssertionError('bad structure accepted')
        require(not allowed('https://ec.europa.eu.evil.example/a'),'host guard')
    print('SELF_TEST_PASS',flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path);p.add_argument('--self-test',action='store_true');a=p.parse_args()
    if a.self_test:selftest()
    elif a.out:raise SystemExit(collect(a.out))
    else:p.error('--out required')
