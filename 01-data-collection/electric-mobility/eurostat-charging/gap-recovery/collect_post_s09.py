#!/usr/bin/env python3
"""One official national refresh and regional charging/vehicle-stock acquisition."""
import argparse, datetime as dt, decimal, gzip, hashlib, json, math, re, time, urllib.error, urllib.parse, urllib.request, zipfile
from pathlib import Path
ROOT='https://ec.europa.eu/eurostat'
NATIONAL={'road_if_rchev':'61135b3a8d88e933603fcb83d6c99a6a691f5b0e16076599ab859f6e53fe241b','road_if_rchevpow':'839db49392fabe2ae3cd4d84b7c54ad6f3d3cb5ae8bfa80482bf34e74da377dc'}
REGIONAL=('road_if_rchtot','road_if_rchcat','road_if_rchtrat','road_if_rchden','tran_r_vehst')
EV_CODES=('tran_r_evehst','tran_r_elvehst')
META=('road_if','road_if_rchtot','road_if_rchcat','road_if_rchtrat','road_if_rchden','tran_r')
LIMIT=64*1024*1024

def require(ok,msg):
    if not ok: raise ValueError(msg)
def sha(b): return hashlib.sha256(b).hexdigest()
def allowed(u):
    p=urllib.parse.urlsplit(u)
    return p.scheme=='https' and p.hostname=='ec.europa.eu' and not p.username and not p.password and p.port in (None,443)
class Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        require(allowed(newurl),'unexpected redirect');return super().redirect_request(req,fp,code,msg,headers,newurl)
def fetch(u):
    require(allowed(u),'source host')
    req=urllib.request.Request(u,headers={'User-Agent':'WDS academic research/1.0','Accept-Encoding':'identity'})
    with urllib.request.build_opener(Redirect()).open(req,timeout=75) as r:
        data=r.read(LIMIT+1);info=dict(final_url=r.geturl(),http_status=r.status,content_type=r.headers.get('Content-Type'),retrieved_utc=dt.datetime.now(dt.timezone.utc).isoformat())
    require(allowed(info['final_url']) and 0<len(data)<=LIMIT,'response length/host');return data,info

def decoded(b):
    if b.startswith(b'\x1f\x8b'):
        import io
        with gzip.GzipFile(fileobj=io.BytesIO(b)) as g:raw=g.read(4*LIMIT+1)
    else:raw=b
    require(len(raw)<=4*LIMIT,'decoded size');return raw

def profile_json(code,b):
    j=json.loads(decoded(b),parse_float=decimal.Decimal);dims=j['id'];sizes=j['size'];require(j['class']=='dataset' and len(dims)==len(set(dims))==len(sizes) and {'geo','time'}.issubset(dims),'JSON-stat dimensions')
    require(j.get('extension',{}).get('id','').lower()==code,'source code')
    require(all(type(s)==int and s>0 for s in sizes),'axis size');n=math.prod(sizes)
    for dim,s in zip(dims,sizes):
        c=j['dimension'][dim]['category'];idx=c['index'];require((len(idx)==s and set(idx.values())==set(range(s))) if isinstance(idx,dict) else (isinstance(idx,list) and len(idx)==len(set(idx))==s),'axis indices')
    def vector(v):
        if isinstance(v,dict):
            require(all(k.isdecimal() and str(int(k))==k and int(k)<n for k in v),'sparse indices');return v.values()
        require(isinstance(v,list) and len(v)==n,'dense vector');return v
    vals=vector(j['value']);count=0
    for v in vals:
        if v is not None:require(type(v) in (int,decimal.Decimal) and decimal.Decimal(v).is_finite(),'numeric token');count+=1
    require(count>0,'empty numeric data');status=j.get('status',{});
    if not isinstance(status,str):list(vector(status))
    return dict(dimensions=dims,sizes=sizes,positions=n,numeric=count,updated=j.get('updated'),years=list(j['dimension']['time']['category']['index']))

def profile_tsv(b):
    lines=decoded(b).decode('utf-8-sig').splitlines();h=lines[0].split('\t');require(len(h)>1 and '\\TIME_PERIOD' in h[0].upper(),'TSV header');dims=h[0].split('\\')[0].split(',');periods=[s.strip() for s in h[1:]];require({'geo'}.issubset(dims) and len(dims)==len(set(dims)) and len(periods)==len(set(periods)),'TSV axes');keys=set();n=0
    for line in lines[1:]:
        k,*v=line.split('\t');require(k not in keys and len(k.split(','))==len(dims) and len(v)==len(periods),'TSV row shape');keys.add(k)
        for cell in v:
            tokens=cell.split();require(tokens and re.fullmatch(r':|[+-]?\d+(?:\.\d+)?',tokens[0]),'TSV token');n+=tokens[0]!=':'
    require(n>0,'empty numeric data');return dict(dimensions=dims,periods=periods,series=len(keys),positions=len(keys)*len(periods),numeric=n)

def collect(out,base,fetcher=fetch,delay=2):
    records=[];objects={};stopped=False
    def get(label,url,validator,suffix):
        nonlocal stopped
        rec=dict(label=label,url=url);records.append(rec)
        if stopped:rec['status']='not_attempted_after_429';return False
        try:
            b,info=fetcher(url);rec.update(info);profile=validator(b);raw=decoded(b);rec.update(bytes=len(b),sha256=sha(b),decoded_sha256=sha(raw),profile=profile,status='retrieved')
            if label in base and raw==base[label]:rec['status']='same_baseline_payload';return True
            ext=suffix+('.gz' if b.startswith(b'\x1f\x8b') else '');path='objects/'+sha(b)+ext;objects[path]=b;rec['path']=path;return True
        except (OSError,ValueError,TypeError,KeyError,IndexError,EOFError) as e:
            rec.update(status='failed',http_status=getattr(e,'code',rec.get('http_status')),error=str(e)[:500]);stopped=isinstance(e,urllib.error.HTTPError) and e.code==429;return False
        finally:time.sleep(delay)
    def dataset(code):
        url=ROOT+'/api/dissemination/statistics/1.0/data/'+code+'?lang=EN'
        if get(code,url,lambda b:profile_json(code,b),'.json'):return True
        if stopped:return False
        return get(code+'_tsv',ROOT+'/api/dissemination/sdmx/2.1/data/'+code+'?format=TSV&compressed=true',profile_tsv,'.tsv')
    for code in (*NATIONAL,*REGIONAL):dataset(code)
    for code in EV_CODES:
        if dataset(code) or stopped:break
    def html(b):
        require(b'<html' in decoded(b)[:65536].lower() or b'<!doctype html' in decoded(b)[:65536].lower(),'metadata HTML');return {}
    for code in META:get('metadata_'+code,ROOT+'/cache/metadata/en/'+code+'_esms.htm',html,'.html')
    manifest=dict(scope='unfiltered official datasets; acquisition only',baseline_sha256={k:sha(v) for k,v in base.items()},requests=records,unique_objects=len(objects),limitations=['Regional charging indicators are experimental and may share EAFO/Eco-Movement inputs with national sources.','No national backfill from regional data. Do not mix NUTS levels, access classes, units or publication vintages.','JSON-stat and TSV are alternate representations, not independent observations.'])
    with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
        for path,b in sorted(objects.items()):z.writestr(path,b)
        z.writestr('manifest.json',json.dumps(manifest,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
    with zipfile.ZipFile(out) as z:
        require(z.testzip() is None,'ZIP CRC')
        for rec in records:
            if 'path' in rec:require(sha(z.read(rec['path']))==rec['sha256'],'object hash')
    return manifest

def self_test():
    import tempfile
    def fixture(code):return json.dumps(dict(id=['geo','time'],size=[1,2],**{'class':'dataset'},extension={'id':code},dimension={'geo':{'category':{'index':{'IT':0}}},'time':{'category':{'index':{'2024':0,'2025':1}}}},value={'0':0,'1':2},status={'1':'p'})).encode()
    require(profile_json('road_if_rchev',fixture('road_if_rchev'))['numeric']==2,'JSON test')
    require(profile_tsv(b'freq,geo\\TIME_PERIOD\t2024\t2025\nA,IT\t0 p\t: \n')['numeric']==1,'TSV test')
    for b in (fixture('other'),fixture('road_if_rchev').replace(b'"1": 2',b'"3": 2')):
        try:profile_json('road_if_rchev',b)
        except ValueError:pass
        else:raise AssertionError('negative JSON accepted')
    def fake(u):
        if '/statistics/1.0/' in u:
            code=u.split('/data/')[-1].split('?')[0];return fixture(code),dict(http_status=200,final_url=u)
        return b'<html>metadata</html>',dict(http_status=200,final_url=u)
    with tempfile.TemporaryDirectory() as td:
        m=collect(Path(td)/'test.zip',{'road_if_rchev':fixture('road_if_rchev')},fake,0);require(sum(r['status']=='same_baseline_payload' for r in m['requests'])==1 and not any(r['label']==EV_CODES[1] for r in m['requests']),'batch fixture')
        def rate(u):raise urllib.error.HTTPError(u,429,'fixture',None,None)
        m=collect(Path(td)/'rate.zip',{},rate,0);require(m['requests'][0]['status']=='failed' and all(r['status']=='not_attempted_after_429' for r in m['requests'][1:]),'rate stop')
    print('EUROSTAT_CHARGING_POST_S09_SELF_TEST_PASS')

def main():
    p=argparse.ArgumentParser();p.add_argument('--self-test',action='store_true');p.add_argument('--out',type=Path);a=p.parse_args()
    if a.self_test:self_test();return
    require(a.out is not None and not a.out.exists(),'fresh ZIP required');root=Path(__file__).resolve().parents[1];base={k:(root/'raw'/f'{k}.json').read_bytes() for k in NATIONAL};require({k:sha(v) for k,v in base.items()}==NATIONAL,'baseline source pins');m=collect(a.out,base);statuses={s:sum(r['status']==s for r in m['requests']) for s in sorted({r['status'] for r in m['requests']})};print('EUROSTAT_CHARGING_POST_S09_PACKAGE_PASS',json.dumps(dict(statuses=statuses,unique_objects=m['unique_objects'],sha256=sha(a.out.read_bytes()),bytes=a.out.stat().st_size),sort_keys=True));print('ZIP:',a.out)
if __name__=='__main__':main()
