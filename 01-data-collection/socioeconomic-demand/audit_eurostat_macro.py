#!/usr/bin/env python3
"""Independent exact matrix census and DSD code validation, no live queries."""
import argparse, collections, gzip, hashlib, io, json, re, zipfile
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import xml.etree.ElementTree as ET
PIN='55843ef4d00d3be7fcb720bb1310bcef2b7675441900a55ba037956da0a74ff1'
OLD='f1b64c7eff1a96b2fdae16529cfa55556ae800b5870060eb86dfb7bec19722e8'
DATA_RECEIPTS='bcf1457e2a91c2bc37aeaa13d642698cda28d9e0bfbf5e80863a924e5ea037d3'
TOKEN=re.compile(r'(?P<v>[:]|[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)(?:\s+(?P<f>[^\s]+(?:\s+[^\s]+)*))?\Z')
def require(ok,msg):
    if not ok:raise ValueError(msg)
def tag(x):return x.tag.rsplit('}',1)[-1]
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def audit_one(arg):
    p,prior,code=arg
    with zipfile.ZipFile(p) as z:
        m=json.loads(z.read('manifest.json'));a=m['receipts'][code+':data'];s=m['receipts'][code+':structure'];b=z.read(a['path']);x=z.read(s['path']);require(all(r['status']=='OK' and len(raw)==r['size_bytes'] and sha(raw)==r['sha256'] for r,raw in ((a,b),(s,x))),'raw SHA/size')
    root=ET.fromstring(x);require(tag(root)=='Structure','root');flows=[e for e in root.iter() if tag(e)=='Dataflow' and e.get('agencyID')=='ESTAT' and e.get('id')==code.upper()];require(len(flows)==1,'flow')
    refs=[e for e in flows[0].iter() if tag(e)=='Ref' and e.get('class')=='DataStructure'];require(len(refs)==1,'DSD reference');ref={k:refs[0].get(k) for k in ('agencyID','id','version')};require(ref==s['profile']['dsd'],'DSD identity')
    ds=[e for e in root.iter() if tag(e)=='DataStructure' and all(e.get(k)==v for k,v in ref.items())];require(len(ds)==1,'DSD count');dims=sorted([e for e in ds[0].iter() if tag(e) in ('Dimension','TimeDimension')],key=lambda e:int(e.get('position')));require(dims[-1].get('id')=='TIME_PERIOD','time dimension');allowed={};ids={}
    for e in dims[:-1]:
        name=e.get('id');rs=[x for x in e.iter() if tag(x)=='Ref' and x.get('class')=='Codelist'];require(len(rs)==1,'dimension reference');r={k:rs[0].get(k) for k in ('agencyID','id','version')};cl=[x for x in root.iter() if tag(x)=='Codelist' and all(x.get(k)==v for k,v in r.items())];require(len(cl)==1,'codelist');allowed[name]={x.get('id') for x in cl[0] if tag(x)=='Code'};ids[name]=r
    keys=set();codes=collections.defaultdict(set);flags=collections.Counter();observed=set();geos=collections.defaultdict(set);units=collections.Counter();cache={};numeric=missing=positions=0
    with gzip.GzipFile(fileobj=io.BytesIO(b)) as g,io.TextIOWrapper(g,encoding='utf-8-sig',newline='') as f:
        h=f.readline().rstrip('\r\n').split('\t');head,sep,axis=h[0].partition('\\');names=head.split(',');ts=[t.strip() for t in h[1:]];require(sep and axis.upper()=='TIME_PERIOD' and names==list(allowed) and len(ts)==len(set(ts)) and ts,'TSV header');pat=r'\d{4}' if m['codes'][code]=='A' else r'\d{4}-(0[1-9]|1[0-2])';require(all(re.fullmatch(pat,t) and int(t[:4])>=1970 for t in ts),'time axis')
        for line in f:
            v=line.rstrip('\r\n').split('\t');require(len(v)==len(h),'row width');k=tuple(v[0].split(','));require(len(k)==len(names) and all(k) and k not in keys,'native key');keys.add(k);d=dict(zip(names,k));require(d['freq']==m['codes'][code],'frequency')
            for name,val in d.items():codes[name].add(val)
            n=0;positions+=len(ts)
            for cell,count in collections.Counter(v[1:]).items():
                if cell not in cache:
                    q=TOKEN.fullmatch(cell.strip());require(q is not None,'native token '+repr(cell));cache[cell]=(q['v']!=':',q['f'] or '')
                ok,flag=cache[cell];flags[('numeric' if ok else 'missing')+'|'+flag]+=count;n+=count if ok else 0
            numeric+=n;missing+=len(ts)-n;units[d['unit']]+=n
            if n:
                tset={t for t,cell in zip(ts,v[1:]) if cache[cell][0]};observed.update(tset)
                if d['geo'] in ('IT','DE','FR','ES'):geos[d['geo']].update(tset)
    q=dict(dimensions=names,series=len(keys),period_columns=sorted(ts),observed_periods=sorted(observed),counts=dict(positions=positions,numeric=numeric,missing=missing),flags=dict(flags),dimension_codes={k:sorted(v) for k,v in codes.items()},study_geography_periods={k:sorted(v) for k,v in geos.items()});require(q==a['profile'],'owner profile differs '+code)
    out=dict(code=code,counts=q['counts'],series=q['series'],first=min(observed),last=max(observed),flags=q['flags'],units=dict(units),unknown_codes={k:sorted(v-allowed[k]) for k,v in codes.items() if v-allowed[k]},data_sha256=a['sha256'],metadata_sha256=s['sha256'],dsd=ref,codelists=ids,study_geography={k:[min(v),max(v),len(v)] for k,v in geos.items()});print('FULL_MATRIX_PASS',code,out['counts'],out['unknown_codes'],flush=True);return out

def main():
    p=argparse.ArgumentParser();p.add_argument('--archive',type=Path,required=True);p.add_argument('--prior',type=Path);p.add_argument('--out',type=Path,required=True);p.add_argument('--workers',type=int,default=2);a=p.parse_args();require(digest(a.archive)==PIN,'archive pin')
    if a.prior:require(digest(a.prior)==OLD,'prior archive pin')
    with zipfile.ZipFile(a.archive) as z:
        require(z.testzip() is None and len(z.namelist())==len(set(z.namelist()))==19,'archive integrity');m=json.loads(z.read('manifest.json'));rs=m['receipts'];require(rs==json.loads(z.read('receipts.json')) and m['completed']==m['expected']==16,'manifest');require({r['path'] for r in rs.values()}=={n for n in z.namelist() if n.startswith('raw/')},'raw inventory');codes=m['codes'];data={k:v for k,v in rs.items() if k.endswith(':data')};require(sha(json.dumps(data,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode())==DATA_RECEIPTS,'R1 data receipt identity')
    if a.prior:
        with zipfile.ZipFile(a.prior) as z:require(data=={k:v for k,v in json.loads(z.read('manifest.json'))['receipts'].items() if k.endswith(':data')},'R1 exact receipt comparison')
    with ProcessPoolExecutor(max_workers=a.workers) as ex:res=list(ex.map(audit_one,[(a.archive,a.prior,c) for c in sorted(codes)]))
    out=dict(status='FULL_MATRIX_AND_DSD_REVIEW_COMPLETE',archive_sha256=PIN,prior_archive_sha256=OLD,raw_objects=16,unchanged_data_receipts=8,flows=res,total={k:sum(r['counts'][k] for r in res) for k in ('positions','numeric','missing')});a.out.write_bytes((json.dumps(out,indent=2,sort_keys=True)+'\n').encode());print('AUDIT_PASS',out['total'],digest(a.out),flush=True)
if __name__=='__main__':main()
