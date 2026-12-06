#!/usr/bin/env python3
"""Frozen ISTAT native series with exact payload dedup and physical response bindings."""
import argparse, collections, gzip, hashlib, io, json, re, zipfile
from pathlib import Path
from lxml import etree as E
PINS={'economic':'66f1dc57fd9988c90fd2c2f34ff7da42a4429ca245223ae4452f8f90815f0b47','employment':'8c7dc01c3ab51149c9fcff9ecd614ec3a845cf4eea9d0b4c43d111f60736fb74','tourism':'629ec35ed9748573925e71a06dcbc61d7ca8768d6c02b8637bcd8e2e3148b04b'}
EMP='150_872_DF_DCCV_TAXOCCUMENS1_1'
NUM=re.compile(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][+-]?\d+)?\Z')
def require(ok,msg):
    if not ok:raise ValueError(msg)
def j(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'),sort_keys=True)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def fingerprint(x):return sha(j(x).encode())
def tag(x):return x.tag.rsplit('}',1)[-1]
def pairs(nodes):
    x=[(v.get('id'),v.get('value')) for v in nodes];require(all(a and b is not None for a,b in x) and len(dict(x))==len(x),'attribute/dimension key');return tuple(sorted(x))
def attrs(e):return pairs(v for a in e.iterchildren('{*}Attributes') for v in a.iterchildren('{*}Value'))
def codebook(raw,ref):
    x=E.fromstring(raw);d=[e for e in x.iter('{*}DataStructure') if [e.get(k) for k in ('agencyID','id','version')]==ref];require(len(d)==1,'DSD identity');cl={(e.get('agencyID'),e.get('id'),e.get('version')):{v.get('id') for v in e.iterchildren('{*}Code')} for e in x.iter('{*}Codelist')};out={}
    for e in d[0].iter('{*}Dimension'):
        if not e.get('id'):continue
        rr=[v for v in e.iter('{*}Ref') if v.get('class')=='Codelist'];require(len(rr)==1,'dimension enumeration');out[e.get('id')]=cl[tuple(rr[0].get(k) for k in ('agencyID','id','version'))]
    return out

def read_series(raw,flow,book):
    root=E.iterparse(io.BytesIO(raw),events=('end',),tag=('{*}Header','{*}Series','{*}DataSet'))
    header=False;datasets=0;seen=set()
    for _,e in root:
        t=tag(e)
        if t=='Header':header=any(v.get('id')==flow and v.get('agencyID')=='IT1' and v.get('version')=='1.0' for v in e.iter('{*}Ref'));continue
        if t=='DataSet':
            datasets+=1;require(not attrs(e) and all(tag(v)=='Series' for v in e),'dataset payload');continue
        require(header and all(tag(v) in ('SeriesKey','Attributes','Obs') for v in e),'series shape/header');ks=e.findall('{*}SeriesKey');require(len(ks)==1,'series key');key=pairs(ks[0].iterchildren('{*}Value'));d=dict(key);require(set(d)==set(book) and all(v in book[k] for k,v in key) and key not in seen,'native dimension/duplicate series '+flow);seen.add(key);a=attrs(e);obs=[];periods=set();pat={'A':r'\d{4}','M':r'\d{4}-(0[1-9]|1[0-2])','Q':r'\d{4}-Q[1-4]'}[d['FREQ']]
        for o in e.iterchildren('{*}Obs'):
            require(all(tag(v) in ('ObsDimension','ObsValue','Attributes') for v in o),'observation shape');ps=o.findall('{*}ObsDimension');vs=o.findall('{*}ObsValue');require(len(ps)==1 and len(vs)<=1 and ps[0].get('id') in (None,'TIME_PERIOD'),'observation fields');p=ps[0].get('value');require(re.fullmatch(pat,p or '') and int(p[:4])>=1970 and p not in periods,'native period');periods.add(p);v=vs[0].get('value') if vs else None;require(v is None or v=='' or NUM.fullmatch(v),'unexpected value token');obs.append((p,v,attrs(o),bool(vs)))
        require(obs,'empty series');yield key,a,obs;e.clear()
        while e.getprevious() is not None:del e.getparent()[0]
    require(header and datasets==1,'response identity')

def group(name,items,out):
    # Each observation retains its exact series/observation attributes and value-element presence.
    data={};expected={};receipts=[];physical=collections.Counter();unique=collections.Counter();books={}
    for flow,r,z,meta,mz,ref in items:
        raw=z.read(r['path']);structure=mz.read(meta['path']);require(len(raw)==r['size_bytes'] and sha(raw)==r['sha256'] and len(structure)==meta['size_bytes'] and sha(structure)==meta['sha256'],'raw/DSD pin');h=r['sha256'];require(h not in expected,'repeated response');expected[h]=[];books.setdefault(meta['sha256'],codebook(structure,ref));book=books[meta['sha256']];n=0;missing=0
        for i,(k,a,obs) in enumerate(read_series(raw,flow,book),1):
            series=data.setdefault(k,{'facts':{},'bindings':[]});f=series['facts'];periods=[]
            for p,v,oa,present in obs:
                payload=(v,a,oa,present);state='missing' if v in (None,'') else 'numeric';physical[state]+=1;n+=1;missing+=state=='missing';periods.append(p)
                if p in f:require(f[p]==payload,'conflicting shared native observation '+name)
                else:f[p]=payload;unique[state]+=1
            series['bindings'].append((h,i,periods));expected[h].append(fingerprint([k,a,obs]))
        q=r['profile'];require(n==q.get('observations',q.get('positions')) and missing==q['missing_value_positions'] and len(expected[h])==q['series'],'owner census '+flow);receipts.append({'flow':flow,'data_sha256':h,'metadata_sha256':meta['sha256'],'dsd':ref,'series':len(expected[h]),'positions':n})
    header={'scope':name,'source_id':'SOCIOECONOMIC_DEMAND__'+('TOURISM_SEASONALITY' if name=='tourism' else 'ECONOMIC_CONTROLS'),'responses':receipts};path=out/(name+'.jsonl.gz');canonical=hashlib.sha256()
    with path.open('wb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0,compresslevel=3) as g,io.TextIOWrapper(g,encoding='utf-8',newline='\n') as t:
        t.write(j(header)+'\n')
        for k,s in sorted(data.items()):
            line=j([k,sorted(s['facts'].items()),s['bindings']])+'\n';t.write(line);canonical.update(line.encode())
    del data
    restored={h:{} for h in expected};actual=hashlib.sha256();nf=0;ns=0;last=None
    with gzip.open(path,'rt',encoding='utf-8',newline='') as f:
        require(json.loads(f.readline())==header,'header readback')
        for line in f:
            actual.update(line.encode());k,obs,bindings=json.loads(line);ks=tuple(map(tuple,k));require(last is None or last<ks,'series order/duplicate');last=ks;d=dict(obs);require(len(d)==len(obs),'fact key');nf+=len(d);ns+=1;referenced=set()
            for h,i,periods in bindings:
                require(i not in restored[h] and periods and len(set(periods))==len(periods),'binding identity');a=d[periods[0]][1];require(all(d[p][1]==a for p in periods),'series attribute reconstruction');referenced.update(periods);restored[h][i]=fingerprint([k,a,[[p,d[p][0],d[p][2],d[p][3]] for p in periods]])
            require(referenced==set(d),'unreferenced fact')
    require(actual.digest()==canonical.digest() and nf==sum(unique.values()),'output exact readback');require(all([v for i,v in sorted(restored[h].items())]==x and sorted(restored[h])==list(range(1,len(x)+1)) for h,x in expected.items()),'physical response reconstruction');return {'scope':name,'flows':sorted({x['flow'] for x in receipts}),'responses':len(receipts),'series':ns,'physical':dict(physical),'unique':dict(unique),'repeated':sum(physical.values())-nf,'response_fingerprints':{h:sha(''.join(x).encode()) for h,x in expected.items()},'semantic_sha256':canonical.hexdigest(),'output_sha256':digest(path),'output_bytes':path.stat().st_size}

def run(paths,out,selected):
    out.mkdir(parents=True,exist_ok=True);zs={};ms={};rs={};groups={}
    try:
        for k,p in paths.items():
            require(digest(p)==PINS[k],'archive pin '+k);zs[k]=zipfile.ZipFile(p);ms[k]=json.loads(zs[k].read('manifest.json'));require(ms[k]['receipts']==json.loads(zs[k].read('receipts.json')),'receipt manifest');rs[k]={r['sha256']:r for r in ms[k]['receipts'].values() if r['status']=='OK'}
        m=ms['economic'];z=zs['economic'];r=rs['economic']
        for flow,c in m['completed'].items():
            info=m['official_flows'][flow];groups[info['family']]=[(flow,r[c['data_sha256']],z,r[c['structure_sha256']],z,info['dsd'])]
        e=m['official_flows'][EMP];meta=next(v for v in r.values() if v['family']=='DSD:'+e['dsd'][1]);groups[e['family']]=[(EMP,v,zs['employment'],meta,z,e['dsd']) for v in sorted(rs['employment'].values(),key=lambda x:x['family']) if v['kind']=='data']
        t=ms['tourism'];z=zs['tourism'];r=rs['tourism'];meta=next(v for v in r.values() if v['family']=='istat_tourism_dsd');groups['tourism']=[(flow,r[h],z,meta,z,['IT1','DCSC_TUR','1.0']) for flow,c in sorted(t['istat_data'].items()) for h in c['objects']];require(len(groups)==19 and sum(len(x) for x in groups.values())==27,'scope inventory')
        reports=[]
        for name,items in sorted(groups.items()):
            if selected and name not in selected:continue
            q=group(name,items,out);reports.append(q);print('GROUP_PASS',name,q['physical'],q['unique'],q['repeated'],flush=True)
        require(set(x['scope'] for x in reports)==(set(selected) if selected else set(groups)),'selected scope');q={'status':'ISTAT_NATIVE_ROUNDTRIP_PASS','groups':reports,'flows':sum(len(x['flows']) for x in reports),'physical':sum(sum(x['physical'].values()) for x in reports),'unique':sum(sum(x['unique'].values()) for x in reports),'repeated':sum(x['repeated'] for x in reports),'sql_server':'NOT_RUN'}
        if not selected:require((q['flows'],q['physical'],q['unique'],q['repeated'])==(23,5499274,4965400,533874),'full census')
        (out/'istat_native_qa.json').write_bytes((json.dumps(q,sort_keys=True,indent=2)+'\n').encode());print('ISTAT_NATIVE_PASS',q['flows'],q['physical'],q['unique'],q['repeated'],digest(out/'istat_native_qa.json'),flush=True)
    finally:
        for z in zs.values():z.close()
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in (*PINS,'out'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--scopes',nargs='+');a=p.parse_args();run({k:getattr(a,k) for k in PINS},a.out,a.scopes)
