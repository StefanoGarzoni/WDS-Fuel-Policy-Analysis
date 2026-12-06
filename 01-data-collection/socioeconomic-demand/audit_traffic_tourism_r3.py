#!/usr/bin/env python3
"""Independent native matrix audit of the frozen R1 and R2 traffic/tourism archives."""
import argparse, collections, gzip, hashlib, io, json, re, zipfile
from pathlib import Path
import xml.etree.ElementTree as ET

PINS=('629ec35ed9748573925e71a06dcbc61d7ca8768d6c02b8637bcd8e2e3148b04b','e256ab420da9ab89525ff8f47795e4f5a005259f45e1f2daca0738bbf29faee9')
FREQ={'road_go_ta_tott':'A','road_go_tq_tott':'Q','tour_occ_arm':'M','tour_occ_nim':'M','tour_occ_nin2m':'A'}
PAT={'A':r'\d{4}','M':r'\d{4}-(0[1-9]|1[0-2])','Q':r'\d{4}-Q[1-4]'}
TOKEN=re.compile(r'(?P<v>[:]|[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)(?:\s+(?P<f>[^\s]+(?:\s+[^\s]+)*))?\Z')
def require(ok,msg):
    if not ok:raise ValueError(msg)
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def sha(b):return hashlib.sha256(b).hexdigest()
def tag(e):return e.tag.rsplit('}',1)[-1]
def checked_archive(z,pin,path):
    require(digest(path)==pin,'archive pin');require(z.testzip() is None and len(z.namelist())==len(set(z.namelist())),'ZIP integrity')
    m=json.loads(z.read('manifest.json'));rs=json.loads(z.read('receipts.json'));require(rs==m['receipts'],'receipt mismatch');ok=[v for v in rs.values() if v['status']=='OK'];raw={}
    for r in ok:
        name=r['path'];require(re.fullmatch(r'raw/[0-9a-f]{64}\.[a-z.]+',name) and name.split('/')[1].split('.')[0]==r['sha256'],'raw path');b=z.read(name);require(len(b)==r['size_bytes'] and sha(b)==r['sha256'],'raw hash/size');raw[name]=r
    require(set(raw)=={n for n in z.namelist() if n.startswith('raw/')},'raw inventory');return m,ok,raw

def structure(b,agency,identifier):
    root=ET.fromstring(b);require(tag(root)=='Structure','SDMX structure root');ds=[e for e in root.iter() if tag(e)=='DataStructure' and e.get('agencyID')==agency and e.get('id')==identifier];require(len(ds)==1,'DSD identity');d=ds[0];version=d.get('version')
    if agency=='ESTAT':
        flows=[e for e in root.iter() if tag(e)=='Dataflow' and e.get('id')==identifier and e.get('agencyID')==agency];require(len(flows)==1,'flow identity');refs=[e for e in flows[0].iter() if tag(e)=='Ref' and e.get('class')=='DataStructure'];require(len(refs)==1 and all(refs[0].get(k)==d.get(k) for k in ('id','agencyID','version')),'flow reference')
    dims=sorted([e for e in d.iter() if tag(e) in ('Dimension','TimeDimension') and e.get('position')],key=lambda e:int(e.get('position')));require(dims[-1].get('id')=='TIME_PERIOD','time dimension');allowed={};ids={}
    for e in dims[:-1]:
        refs=[v for v in e.iter() if tag(v)=='Ref' and v.get('class')=='Codelist'];require(len(refs)==1,'codelist ref');ref={k:refs[0].get(k) for k in ('agencyID','id','version')};cl=[x for x in root.iter() if tag(x)=='Codelist' and all(x.get(k)==v for k,v in ref.items())];require(len(cl)==1,'codelist identity');name=e.get('id');allowed[name]={x.get('id') for x in cl[0] if tag(x)=='Code'};ids[name]=ref
    return version,allowed,ids

def eurostat(z,r,zs,s):
    code=r['identity'];freq=FREQ[code];version,allowed,ids=structure(zs.read(s['path']),'ESTAT',code.upper());seen=set();codes=collections.defaultdict(set);flags=collections.Counter();counts=collections.Counter();periods=set();months=set();units=collections.Counter();study={}
    with gzip.GzipFile(fileobj=io.BytesIO(z.read(r['path']))) as g,io.TextIOWrapper(g,encoding='utf-8-sig',newline='') as f:
        h=f.readline().rstrip('\r\n').split('\t');head,sep,axis=h[0].partition('\\');dims=head.split(',');ts=[t.strip() for t in h[1:]];require(sep and axis.upper()=='TIME_PERIOD' and dims==list(allowed) and ts and len(ts)==len(set(ts)) and all(re.fullmatch(PAT[freq],t) for t in ts),'TSV header')
        for line in f:
            row=line.rstrip('\r\n').split('\t');k=tuple(row[0].split(','));require(len(row)==len(h) and len(k)==len(dims) and k not in seen,'native row');seen.add(k);d=dict(zip(dims,k));require(d['freq']==freq,'frequency')
            for name,v in d.items():codes[name].add(v)
            for t,cell in zip(ts,row[1:]):
                q=TOKEN.fullmatch(cell.strip());require(q is not None,'native token');v=q['v'];state='missing' if v==':' else 'numeric';counts[state]+=1;flags[state+'|'+(q['f'] or '')]+=1
                if state=='numeric':
                    periods.add(t);units[d['unit']]+=1
                    if code=='tour_occ_nin2m' and re.fullmatch(r'M(0[1-9]|1[0-2])',d['month']):months.add(t+'-'+d['month'][1:])
                    if code in ('tour_occ_nim','tour_occ_nin2m') and d['unit']=='NR' and d['nace_r2']=='I551-I553' and d['geo'] in ('IT','DE','FR','ES') and d['c_resid'] in ('DOM','FOR','TOTAL'):
                        if code=='tour_occ_nim':period=t
                        elif re.fullmatch(r'M(0[1-9]|1[0-2])',d['month']):period=t+'-'+d['month'][1:]
                        else:continue
                        key=(d['geo'],d['c_resid'],period);require(key not in study,'study duplicate');study[key]=(v,q['f'] or '')
    unknown={k:sorted(v-allowed[k]) for k,v in codes.items() if v-allowed[k]};require(not unknown,'unknown dimension codes '+str(unknown));q=r['profile'];require(dict(counts)==q['counts'] and dict(flags)==q['flags'] and len(seen)==q['series'] and {k:sorted(v) for k,v in codes.items()}==q['dimension_codes'],'owner profile differs')
    if code=='tour_occ_nin2m':require(sorted(months)==q['calendar_months'] and sorted(periods)==q['native_years'],'regional time profile')
    else:require(sorted(periods)==q['periods'],'period profile')
    return dict(code=code,version=version,dimensions=dims,series=len(seen),numeric=counts['numeric'],missing=counts['missing'],native_first=min(periods),native_last=max(periods),calendar_months=len(months),geo_codes=len(codes['geo']),units=dict(units),flags=dict(flags),unknown_codes=unknown,data_sha256=r['sha256'],dsd_sha256=s['sha256']),study

def main():
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--delta',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    with zipfile.ZipFile(a.base) as b,zipfile.ZipFile(a.delta) as d:
        m,br,bo=checked_archive(b,PINS[0],a.base);n,dr,do=checked_archive(d,PINS[1],a.delta);require(len(bo)==66 and len(do)==8 and not (set(bo)&set(do)) and n['baseline_sha256']==PINS[0],'delta scope');allr=[(b,r) for r in br]+[(d,r) for r in dr];s={r['identity'][1].lower():(z,r) for z,r in allr if r['kind']=='structure' and r['identity'][0]=='ESTAT'};out=[];study={}
        for z,r in sorted([(z,r) for z,r in allr if r['kind']=='tsv'],key=lambda x:x[1]['identity']):
            zs,sr=s[r['identity']];q,diag=eurostat(z,r,zs,sr);out.append(q);study[r['identity']]=diag;print('MATRIX_PASS',q['code'],q['numeric'],q['missing'],flush=True)
        require({q['code'] for q in out}==set(FREQ),'flow inventory');old=study['tour_occ_nim'];new=study['tour_occ_nin2m'];keys=sorted(old.keys()&new.keys());from decimal import Decimal
        overlap=dict(common=len(keys),equal_numeric=sum(Decimal(old[k][0])==Decimal(new[k][0]) for k in keys),equal_token_and_flag=sum(old[k]==new[k] for k in keys),by_geo={g:{'common':sum(k[0]==g for k in keys),'different_numeric':sum(k[0]==g and Decimal(old[k][0])!=Decimal(new[k][0]) for k in keys)} for g in ('IT','DE','FR','ES')})
        report=dict(status='SELECTED_STATISTICAL_ACQUISITION_STRUCTURAL_PASS',base_sha256=PINS[0],delta_sha256=PINS[1],base_objects=len(bo),delta_objects=len(do),unique_objects=len(bo)+len(do),raw_bytes=sum(r['size_bytes'] for r in list(bo.values())+list(do.values())),delta_failed_receipts=sum(v['status']=='FAILED' for v in n['receipts'].values()),eurostat_flows=out,eurostat_total_numeric=sum(q['numeric'] for q in out),eurostat_total_missing=sum(q['missing'] for q in out),national_nights_overlap_diagnostic=overlap)
    a.out.write_bytes((json.dumps(report,indent=2,sort_keys=True)+'\n').encode());print('AUDIT_PASS',digest(a.out),overlap,flush=True)
if __name__=='__main__':main()
