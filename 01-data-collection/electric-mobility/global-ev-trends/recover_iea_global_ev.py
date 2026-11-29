#!/usr/bin/env python3
"""Bounded IEA gap recovery. Original responses only; no authentication bypass."""
import argparse,csv,datetime as dt,hashlib,io,json,urllib.parse,urllib.request,urllib.error,zipfile
from pathlib import Path
BASE='https://api.iea.org/electric-vehicles'
COLS=['region','category','parameter','mode','powertrain','year','unit','value']
def url(category,years,**kw):
 return BASE+'?'+urllib.parse.urlencode(dict(category=category,year=','.join(map(str,years)),csv='true',**kw),safe=',')
def jobs():
 out=[]
 for cat in ('Projection-STEPS','Projection-CPS'):
  for label,ys in [('2035',[2035]),('other_years',list(range(2026,2035)))]:out.append((f'raw/{cat}_{label}.csv',url(cat,ys),'csv',cat,ys))
 for label,ys in [('1970_1979',range(1970,1980)),('1980_1989',range(1980,1990)),('1990_1999',range(1990,2000)),('2000_2009',range(2000,2010)),('2026',[2026]),('2020',[2020])]:
  out.append((f'raw/historical_{label}.csv',url('Historical',ys),'csv','Historical',list(ys)))
 for name,u in [('GEVO_2016.pdf','https://iea.blob.core.windows.net/assets/c6fb4849-c171-407e-91de-43d0532c7df9/Global_EV_Outlook_2016.pdf'),('GEVO_2020.pdf','https://www.iea.org/files/af46e012-18c2-44d6-becd-bad21fa844fd/Global_EV_Outlook_2020.pdf')]:out.append(('raw/legacy/'+name,u,'pdf',None,None))
 return out
def inspect(b,kind,cat,years):
 if not b.strip():return {'status':'EMPTY_RESPONSE','rows':0}
 if kind=='pdf':
  if not b.startswith(b'%PDF-') or b'%%EOF' not in b[-4096:]:raise ValueError('not a complete PDF')
  return {'status':'OK'}
 r=csv.DictReader(io.StringIO(b.decode('utf-8-sig'),newline=''))
 if r.fieldnames!=COLS:raise ValueError('unexpected header '+repr(r.fieldnames))
 rows=list(r)
 if any(None in x or any(v is None for v in x.values()) for x in rows):raise ValueError('irregular CSV')
 if any(x['category']!=cat or int(x['year']) not in years for x in rows):raise ValueError('unexpected returned scope')
 return {'status':'OK' if rows else 'HEADER_ONLY','rows':len(rows),'years':sorted({int(x['year']) for x in rows}),'parameters':sorted({x['parameter'] for x in rows})}
def main():
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=Path.home()/'Downloads');a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
 out=a.output/('WDS_IEA_EV_RECOVERY_'+dt.datetime.now().strftime('%Y%m%d_%H%M%S_%f')+'.zip');results=[]
 with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
  for name,u,kind,cat,years in jobs():
   print('DOWNLOAD',name,flush=True);rec={'path':name,'url':u,'kind':kind,'retrieved_utc':dt.datetime.now(dt.timezone.utc).isoformat()}
   try:
    req=urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0','Accept':'text/csv,*/*' if kind=='csv' else 'application/pdf,*/*'})
    with urllib.request.urlopen(req,timeout=35) as resp:
     b=resp.read(100_000_001);rec.update(http_status=resp.status,final_url=resp.geturl(),content_type=resp.headers.get('Content-Type'))
    if len(b)>100_000_000:raise ValueError('response too large')
    rec.update(bytes=len(b),sha256=hashlib.sha256(b).hexdigest());z.writestr(name,b);rec.update(inspect(b,kind,cat,years))
   except urllib.error.HTTPError as e:
    b=e.read(100_000);err='errors/'+name.replace('/','_')+'.txt';z.writestr(err,b);rec.update(status='HTTP_ERROR',http_status=e.code,error=str(e),error_body_path=err,error_body_sha256=hashlib.sha256(b).hexdigest())
   except Exception as e:rec.update(status='FAILED',error=str(e))
   results.append(rec);print(' ',rec['status'],rec.get('rows',''),rec.get('error',''),flush=True)
  z.writestr('manifest.json',json.dumps({'scope':'Targeted API probes and separate original legacy report vintages; no synthetic backfill','results':results},indent=2)+'\n')
 with zipfile.ZipFile(out) as z:assert z.testzip() is None
 print('ARCHIVE='+str(out));print('SHA256='+hashlib.sha256(out.read_bytes()).hexdigest());print('RESULTS='+json.dumps({r['path']:r['status'] for r in results}));print('RETURN_ARCHIVE')
if __name__=='__main__':main()
