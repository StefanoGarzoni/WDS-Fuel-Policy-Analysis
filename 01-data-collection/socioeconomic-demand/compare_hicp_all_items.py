#!/usr/bin/env python3
"""Diagnostic only: compare archived CP00 with successor TOTAL, same country/month/unit."""
import argparse, gzip, hashlib, io, json, zipfile
from decimal import Decimal
from pathlib import Path
PIN='55843ef4d00d3be7fcb720bb1310bcef2b7675441900a55ba037956da0a74ff1'
OLD_CODES=('prc_hicp_midx','prc_hicp_manr','prc_hicp_mmor','prc_hicp_mv12r')
COUNTRIES=('IT','DE','FR','ES')
def require(ok,msg):
    if not ok:raise ValueError(msg)
def read(z,r,code):
    raw=z.read(r['path']);require(hashlib.sha256(raw).hexdigest()==r['sha256'],'raw SHA');target='TOTAL' if code=='prc_hicp_minr' else 'CP00';out={}
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as g,io.TextIOWrapper(g,encoding='utf-8-sig',newline='') as f:
        h=f.readline().rstrip('\r\n').split('\t');require(h[0]==('freq,unit,coicop18,geo\\TIME_PERIOD' if code=='prc_hicp_minr' else 'freq,unit,coicop,geo\\TIME_PERIOD'),'dimension header');periods=[t.strip() for t in h[1:]]
        for row in f:
            vals=row.rstrip('\r\n').split('\t');freq,unit,cl,geo=vals[0].split(',')
            if geo not in COUNTRIES or cl!=target:continue
            require(freq=='M' and len(vals)==len(h),'row width/frequency')
            for period,v in zip(periods,vals[1:]):
                parts=v.split();require(parts,'empty cell')
                if parts[0]==':':continue
                k=(unit,geo,period);require(k not in out,'duplicate key');out[k]=(Decimal(parts[0]),' '.join(parts[1:]))
    return out

def compare(p):
    with p.open('rb') as f:require(hashlib.file_digest(f,'sha256').hexdigest()==PIN,'archive pin')
    with zipfile.ZipFile(p) as z:
        r=json.loads(z.read('manifest.json'))['receipts'];new=read(z,r['prc_hicp_minr:data'],'prc_hicp_minr');out=[]
        for code in OLD_CODES:
            old=read(z,r[code+':data'],code);keys=sorted(old.keys()&new.keys());require(keys,'empty comparison');diff=[abs(old[k][0]-new[k][0]) for k in keys];study=[k for k in keys if '2019-01'<=k[2]<='2025-12']
            out.append(dict(code=code,common_numeric=len(keys),equal_numeric=sum(d==0 for d in diff),equal_numeric_and_flag=sum(old[k]==new[k] for k in keys),max_absolute_difference=str(max(diff)),common_study_period=len(study),different_numeric_study_period=sum(old[k][0]!=new[k][0] for k in study),examples=[dict(unit=k[0],geo=k[1],period=k[2],old=str(old[k][0]),new=str(new[k][0])) for k in keys if old[k][0]!=new[k][0]][:2]))
    return dict(status='DIAGNOSTIC_ONLY_NO_SPLICE',archive_sha256=PIN,old_classification_code='CP00',new_classification_code='TOTAL',countries=list(COUNTRIES),comparisons=out)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--archive',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();q=compare(a.archive);a.out.write_bytes((json.dumps(q,sort_keys=True,indent=2)+'\n').encode());print(json.dumps(q,sort_keys=True))
