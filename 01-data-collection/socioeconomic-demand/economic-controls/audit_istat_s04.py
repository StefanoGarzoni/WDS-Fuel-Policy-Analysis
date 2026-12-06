#!/usr/bin/env python3
"""Independent frozen ISTAT macro native-series audit (Python 3.11+)."""
import argparse, collections, hashlib, json, re, zipfile
from pathlib import Path
from lxml import etree as ET
PIN='66f1dc57fd9988c90fd2c2f34ff7da42a4429ca245223ae4452f8f90815f0b47'
NUM=re.compile(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][+-]?\d+)?\Z')
def require(ok,msg):
    if not ok: raise ValueError(msg)
def tag(e):return e.tag.rsplit('}',1)[-1]
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def codebook(raw,ref):
    x=ET.fromstring(raw);d=[e for e in x.iter() if tag(e)=='DataStructure' and [e.get(k) for k in ('agencyID','id','version')]==ref];require(len(d)==1,'DSD identity')
    cls={(e.get('agencyID'),e.get('id'),e.get('version')):{v.get('id') for v in e if tag(v)=='Code'} for e in x.iter() if tag(e)=='Codelist'}
    result={}
    for e in d[0].iter():
        if tag(e)!='Dimension' or not e.get('id'):continue
        r=[v for v in e.iter() if tag(v)=='Ref' and v.get('class')=='Codelist'];require(len(r)==1,'dimension enumeration');result[e.get('id')]=cls[tuple(r[0].get(k) for k in ('agencyID','id','version'))]
    return result

def audit(p, selected=None):
    require(digest(p)==PIN,'archive pin');out=[]
    with zipfile.ZipFile(p) as z:
        require(z.testzip() is None,'archive CRC');m=json.loads(z.read('manifest.json'));require(m['receipts']==json.loads(z.read('receipts.json')),'receipts');raw={r['sha256']:r for r in m['receipts'].values() if r['status']=='OK'};require(len(raw)==42,'objects')
        for h,r in raw.items():
            b=z.read(r['path']);require(len(b)==r['size_bytes'] and sha(b)==h,'raw integrity')
        for fid,info in sorted(m['official_flows'].items()):
            if fid not in m['completed'] or (selected and info['family'] not in selected):continue
            c=m['completed'][fid];r=raw[c['data_sha256']];dims=codebook(z.read(raw[c['structure_sha256']]['path']),info['dsd']);keys=set();periods=set();freqs=collections.Counter();states=collections.Counter();at=collections.Counter();unknown=collections.defaultdict(set);codes=collections.defaultdict(set);header=False;n=0
            with z.open(r['path']) as f:
                for _,e in ET.iterparse(f,events=('end',),tag=('{*}Header','{*}Series')):
                    t=tag(e)
                    if t=='Header':header=any(tag(v)=='Ref' and v.get('id')==fid and v.get('agencyID')=='IT1' and v.get('version')=='1.0' for v in e.iter())
                    if t!='Series':continue
                    ks=e.findall('{*}SeriesKey');require(len(ks)==1,'series key');pairs=tuple(sorted((v.get('id'),v.get('value')) for v in ks[0] if tag(v)=='Value'));d=dict(pairs);require(len(d)==len(pairs) and set(d)==set(dims) and pairs not in keys,'series identity '+fid);keys.add(pairs)
                    for k,v in pairs:
                        codes[k].add(v)
                        if v not in dims[k]:unknown[k].add(v)
                    freq=d['FREQ'];pat={'A':r'\d{4}','M':r'\d{4}-(0[1-9]|1[0-2])','Q':r'\d{4}-Q[1-4]'}[freq];seen=set()
                    for o in e.iterchildren('{*}Obs'):
                        pp=[v.get('value') for v in o.iterchildren('{*}ObsDimension')];vv=[v.get('value') for v in o.iterchildren('{*}ObsValue')];require(len(pp)==1 and len(vv)<=1,'fields');t=pp[0];require(re.fullmatch(pat,t or '') and int(t[:4])>=1970 and t not in seen,'period/frequency/duplicate '+fid);seen.add(t);periods.add(t);n+=1;freqs[freq]+=1;v=vv[0] if vv else None;states['missing' if v in (None,'') else 'numeric' if NUM.fullmatch(v) else 'nonnumeric']+=1
                        at.update(v.get('id') for a in o.iterchildren('{*}Attributes') for v in a.iterchildren('{*}Value'))
                    e.clear()
                    while e.getprevious() is not None:del e.getparent()[0]
            q=c['profile'];require(header and n==q['observations'] and len(keys)==q['series'] and states['missing']==q['missing_value_positions'] and sorted(periods)==q['periods'] and dict(at)==q['observation_attributes'],'profile mismatch '+fid)
            row=dict(flow=fid,family=info['family'],positions=n,series=len(keys),states=dict(states),frequencies=dict(freqs),first=min(periods),last=max(periods),dimension_code_counts={k:len(v) for k,v in codes.items()},unknown_codes={k:sorted(v) for k,v in unknown.items()},data_sha256=c['data_sha256'],structure_sha256=c['structure_sha256']);out.append(row);print('FLOW_PASS',row['family'],n,row['unknown_codes'],flush=True)
    require({x['family'] for x in out}==set(selected) if selected else len(out)==17 and sum(x['positions'] for x in out)==4050753,'scope');return dict(status='S04_BASE_NATIVE_STRUCTURE_AUDITED' if not selected else 'S04_SUBSET_NATIVE_STRUCTURE_AUDITED',archive_sha256=PIN,flows=out,positions=sum(x['positions'] for x in out),states={k:sum(x['states'].get(k,0) for x in out) for k in ('numeric','missing','nonnumeric')})
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--families',nargs='+');a=p.parse_args();q=audit(a.base,a.families);a.out.write_bytes((json.dumps(q,sort_keys=True,indent=2)+'\n').encode());print('AUDIT_COMPLETE',q['positions'],q['states'],digest(a.out),flush=True)
