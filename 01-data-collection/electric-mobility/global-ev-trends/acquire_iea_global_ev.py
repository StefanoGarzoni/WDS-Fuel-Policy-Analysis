#!/usr/bin/env python3
"""IEA original-source acquisition, no login automation; Python 3.11 stdlib."""
import argparse, collections, csv, datetime as dt, hashlib, io, json, time, urllib.request, urllib.parse, zipfile
from pathlib import Path
BASE='https://api.iea.org/electric-vehicles'
EXPLORER='https://www.iea.org/data-and-statistics/data-tools/global-ev-data-explorer'
PRODUCT='https://www.iea.org/data-and-statistics/data-product/global-ev-outlook-2026'
REPORT='https://www.iea.org/reports/global-ev-outlook-2026'
COLS={'region','category','parameter','mode','powertrain','year','unit','value'}

def utc():return dt.datetime.now(dt.timezone.utc).isoformat()
def sha(b):return hashlib.sha256(b).hexdigest()
def url(**params):return BASE+'?'+urllib.parse.urlencode(params,safe=',')
def profile(b):
    r=csv.DictReader(io.StringIO(b.decode('utf-8-sig'),newline=''))
    if not r.fieldnames or not COLS.issubset(r.fieldnames):raise ValueError(f'Unexpected CSV header: {r.fieldnames}')
    rows=list(r)
    if not rows or any(None in x or any(v is None for v in x.values()) for x in rows):raise ValueError('Empty or irregular CSV')
    years=collections.Counter(x['year'] for x in rows)
    return {'columns':r.fieldnames,'rows':len(rows),'years':dict(sorted(years.items())), 'categories':dict(collections.Counter(x['category'] for x in rows)), 'parameters':dict(collections.Counter(x['parameter'] for x in rows)), 'regions':sorted(set(x['region'] for x in rows)), 'modes':sorted(set(x['mode'] for x in rows)), 'units':sorted(set(x['unit'] for x in rows)), 'powertrains':sorted(set(x['powertrain'] for x in rows))}
def acquire(u,kind):
    req=urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0 (compatible; WDS academic data acquisition)','Accept':'text/csv,*/*' if kind=='csv' else 'text/html,*/*'})
    with urllib.request.urlopen(req,timeout=45) as response:
        b=response.read(100_000_001)
        if len(b)>100_000_000:raise ValueError('Response exceeds 100 MB safety limit')
        if not b:raise ValueError('Empty response')
        meta={'final_url':response.geturl(),'http_status':response.status,'content_type':response.headers.get('Content-Type'),'etag':response.headers.get('ETag'),'last_modified':response.headers.get('Last-Modified')}
    if kind=='csv': meta['profile']=profile(b)
    elif b'<html' not in b[:8192].lower() and b'<!doctype html' not in b[:8192].lower():raise ValueError('Expected HTML')
    return b,meta

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=Path.home()/'Downloads');p.add_argument('--workbook',type=Path,action='append',default=[]);a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=True)
    stamp=dt.datetime.now().strftime('%Y%m%d_%H%M%S_%f');out=a.output/f'WDS_IEA_EV_{stamp}.zip'
    yearlist=','.join(map(str,range(2010,2026)))
    jobs=[('raw/all_unfiltered.csv',url(csv='true'),'csv'),('raw/historical_unfiltered.csv',url(category='Historical',csv='true'),'csv'),('raw/historical_2010_2025.csv',url(category='Historical',year=yearlist,csv='true'),'csv'),('raw/historical_1970_2009.csv',url(category='Historical',year=','.join(map(str,range(1970,2010))),csv='true'),'csv'),('raw/historical_2026.csv',url(category='Historical',year='2026',csv='true'),'csv'),('raw/projection_steps.csv',url(category='Projection-STEPS',csv='true'),'csv'),('raw/projection_cps.csv',url(category='Projection-CPS',csv='true'),'csv'),('metadata/explorer.html',EXPLORER,'html'),('metadata/product_2026.html',PRODUCT,'html'),('metadata/report_2026.html',REPORT,'html'),('metadata/terms.html','https://www.iea.org/terms','html')]
    results=[];success=[]
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for name,u,kind in jobs:
            print('DOWNLOAD',name,flush=True);row={'path':name,'url':u,'kind':kind,'started_utc':utc(),'attempts':[]}
            for attempt in range(2):
                try:
                    b,m=acquire(u,kind);row.update(m,bytes=len(b),sha256=sha(b),retrieved_utc=utc(),status='OK');z.writestr(name,b);success.append(name)
                    print('  OK',len(b),row['sha256'],json.dumps({k:m['profile'][k] for k in ('rows','years','categories')} if kind=='csv' else {},ensure_ascii=False),flush=True);break
                except Exception as e:
                    row['attempts'].append({'utc':utc(),'error':str(e)});print('  FAILED',str(e),flush=True)
                    if attempt==0 and getattr(e,'code',None) not in (400,401,403,404):time.sleep(2)
                    else:break
            else:pass
            if row.get('status')!='OK':row['status']='FAILED'
            results.append(row)
        for i,f in enumerate(a.workbook,1):
            b=f.read_bytes()
            with zipfile.ZipFile(io.BytesIO(b)) as x:
                if '[Content_Types].xml' not in x.namelist() or 'xl/workbook.xml' not in x.namelist() or x.testzip() is not None:raise ValueError(f'Invalid XLSX {f}')
            name=f'raw/manual/{i:02d}_{f.name}';z.writestr(name,b);results.append({'path':name,'kind':'xlsx','status':'OK','bytes':len(b),'sha256':sha(b),'source_page':PRODUCT,'local_acquisition_method':'owner browser download; exact URL/edition to be confirmed','packaged_utc':utc()});success.append(name)
        z.writestr('manifest.json',json.dumps({'schema_version':1,'created_utc':utc(),'scope':'Original API responses, unfiltered and explicit coverage probes; projections separate; no corrections; no redistribution permission inferred','results':results},ensure_ascii=False,indent=2)+'\n')
    with zipfile.ZipFile(out) as z:assert z.testzip() is None
    print('ARCHIVE='+str(out));print('SHA256='+sha(out.read_bytes()));print(f'ACQUIRED={len(success)}/{len(results)}');print('CSV_OK='+str(sum(r['kind']=='csv' and r['status']=='OK' for r in results)));print('ACQUISITION_COMPLETE' if len(success)==len(results) else 'ACQUISITION_PARTIAL: preserve archive; optional probes may fail')
if __name__=='__main__':main()
