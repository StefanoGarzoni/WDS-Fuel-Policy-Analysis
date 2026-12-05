#!/usr/bin/env python3
"""Offline audit of the pinned five ISTAT employment-rate responses; preserve all originals."""
import argparse, collections, hashlib, json, re, zipfile
from pathlib import Path
import xml.etree.ElementTree as ET
BASE='66f1dc57fd9988c90fd2c2f34ff7da42a4429ca245223ae4452f8f90815f0b47'
DELTA='8c7dc01c3ab51149c9fcff9ecd614ec3a845cf4eea9d0b4c43d111f60736fb74'
FID='150_872_DF_DCCV_TAXOCCUMENS1_1'
DIMS={'FREQ','REF_AREA','DATA_TYPE','ADJUSTMENT','SEX','AGE','EDITION'}
WINDOWS={'1970-01':('2004-01','2009-12',84960),'2009-01':('2009-01','2014-12',84960),'2014-01':('2014-01','2019-12',84960),'2019-01':('2019-01','2024-12',71640),'2024-01':('2024-01','2026-10',11900)}
def require(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def tag(e):return e.tag.rsplit('}',1)[-1]
def attrs(e):
    return tuple(sorted((v.get('id'),v.get('value')) for a in e if tag(a)=='Attributes' for v in a if tag(v)=='Value'))
def months(start,end):
    y,m=map(int,start.split('-'));out=[]
    while f'{y:04d}-{m:02d}'<=end:
        out.append(f'{y:04d}-{m:02d}');y,m=(y+1,1) if m==12 else (y,m+1)
    return out

def verify_archive(z):
    require(z.testzip() is None and len(z.namelist())==len(set(z.namelist())),'ZIP CRC/member identities')
    m=json.loads(z.read('manifest.json'));require(m['receipts']==json.loads(z.read('receipts.json')),'receipt manifest mismatch')
    ok=[r for r in m['receipts'].values() if r['status']=='OK'];paths=set()
    for r in ok:
        p=r['path'];require(re.fullmatch(r'raw/[0-9a-f]{64}\.[a-z]+',p) is not None,'raw path');b=z.read(p)
        require(len(b)==r['size_bytes'] and sha(b)==r['sha256'] and p.split('/')[1].split('.')[0]==r['sha256'],'raw integrity '+p);paths.add(p)
    require(paths=={n for n in z.namelist() if n.startswith('raw/')},'raw inventory')
    return m,ok

def parse(b):
    root=ET.fromstring(b);require(tag(root)=='GenericData','GenericData root')
    h=[x for x in root if tag(x)=='Header'];ds=[x for x in root if tag(x)=='DataSet'];require(len(h)==len(ds)==1,'header/dataset count')
    refs=[x for x in h[0].iter() if tag(x)=='Ref' and x.get('id')==FID and x.get('agencyID')=='IT1' and x.get('version')=='1.0'];require(len(refs)==1,'flow identity')
    require(ds[0].get('action')=='Information' and ds[0].get('structureRef')=='IT1_'+FID+'_1_0' and all(tag(s)=='Series' for s in ds[0]),'dataset scope')
    out={};series=set()
    for s in ds[0]:
        require(not s.attrib and all(tag(x) in ('SeriesKey','Attributes','Obs') for x in s),'unexpected series payload')
        kk=[x for x in s if tag(x)=='SeriesKey'];require(len(kk)==1,'series key count');pairs=tuple(sorted((v.get('id'),v.get('value')) for v in kk[0] if tag(v)=='Value'));d=dict(pairs)
        require(len(pairs)==len(d)==7 and set(d)==DIMS and all(d.values()) and d['FREQ']=='M' and d['DATA_TYPE']=='EMP_R','series dimension identity')
        require(pairs not in series,'duplicate series');series.add(pairs)
        for o in s:
            if tag(o)!='Obs':continue
            require(not o.attrib and all(tag(x) in ('ObsDimension','ObsValue','Attributes') for x in o),'observation payload')
            pp=[x for x in o if tag(x)=='ObsDimension'];vv=[x for x in o if tag(x)=='ObsValue'];require(len(pp)==len(vv)==1 and pp[0].get('id')=='TIME_PERIOD','observation fields')
            t=pp[0].get('value');v=vv[0].get('value');require(re.fullmatch(r'\d{4}-(0[1-9]|1[0-2])',t or '') and re.fullmatch(r'-?\d+(?:\.\d+)?',v or ''),'month/value token')
            k=(pairs,t);require(k not in out,'duplicate native key in response');out[k]=(attrs(s),v,attrs(o))
    return out

def audit(base,delta):
    require(digest(base)==BASE and digest(delta)==DELTA,'archive pins')
    with zipfile.ZipFile(base) as z:
        m,ok=verify_archive(z);require(len(ok)==42 and len(m['completed'])==17 and FID not in m['completed'],'base scope');positions=sum(q['profile']['observations'] for q in m['completed'].values());require(positions==4050753,'base positions')
    union={};repeats=0;rows=[]
    with zipfile.ZipFile(delta) as z:
        m,ok=verify_archive(z);require(m['baseline_archive_sha256']==BASE and m['flow']==FID and len(ok)==5,'delta identity')
        for r in sorted(ok,key=lambda x:x['family']):
            start=r['family'].removeprefix('employment_rate_monthly_');require(start in WINDOWS,'unexpected window');first,last,count=WINDOWS[start]
            local=parse(z.read(r['path']));ts=sorted({t for k,t in local});require(ts==months(first,last) and len(local)==count==r['profile']['observations'],'returned window census')
            overlap=0
            for k,v in local.items():
                if k in union:require(union[k]==v,'conflicting overlap');overlap+=1
                else:union[k]=v
            repeats+=overlap;rows.append(dict(start=start,actual_first=first,actual_last=last,positions=count,overlap=overlap,sha256=r['sha256'],size_bytes=r['size_bytes']))
    require({x['start'] for x in rows}==set(WINDOWS),'window inventory')
    periods=months('2004-01','2026-10');series=collections.defaultdict(list);editions=collections.defaultdict(list)
    for k,t in union:series[k].append(t)
    for k,ts in series.items():
        ts.sort();require(ts==periods[:len(ts)],'gap in native series');editions[dict(k)['EDITION']].append(ts)
    require(len(series)==1180 and len(editions)==59 and all(len(v)==20 and all(t==v[0] for t in v) for v in editions.values()),'edition census')
    require(editions['2026M12G2'][0]==periods and len(union)==289100 and repeats==49320,'union census')
    h=hashlib.sha256()
    for k in sorted(union):h.update((json.dumps([k,union[k]],ensure_ascii=False,separators=(',',':'))+'\n').encode())
    return dict(status='S03_SELECTED_ACQUISITION_VERIFIED',base_sha256=BASE,delta_sha256=DELTA,base_objects=42,delta_objects=5,base_positions=positions,delta_positions=sum(x['positions'] for x in rows),delta_unique_keys=len(union),delta_equal_repeats=repeats,delta_conflicting_overlaps=0,delta_series=len(series),delta_editions=len(editions),delta_months=len(periods),delta_latest_edition='2026M12G2',delta_latest_edition_months=len(periods),delta_missing_value_positions=0,delta_series_gaps=0,delta_canonical_sha256=h.hexdigest(),combined_selected_flows=18,combined_objects=47,combined_positions_after_delta_dedup=positions+len(union),windows=rows)

def main():
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--delta',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();q=audit(a.base,a.delta);a.out.write_bytes((json.dumps(q,indent=2,sort_keys=True)+'\n').encode());print(json.dumps(q,sort_keys=True))
if __name__=='__main__':main()
