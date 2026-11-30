#!/usr/bin/env python3
"""EAFO R3: targeted new official routes, preserve immutable response bytes.
No modification of certified R1/R2. No SQL or inferred data. Python 3.11+.
"""
import argparse, collections, datetime as dt, hashlib, io, json, re, time, zipfile
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, unquote
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError
from recover_eafo_csv import read_bundle, csv_shape, valid, self_test as prior_self_test

ROOT='https://alternative-fuels-observatory.ec.europa.eu'
NEWS='/general-information/news/'
PINS={'WDS_EAFO_20261127_140004.zip':'3172170c7a9c08052546d7338540e7c17be08ebc9098a7fa4f63f741e5fd0f56','WDS_EAFO_RECOVERY_20261127_140923.zip':'c4566b34e3beae72eb6f0b852b2f40edd478a15e54e743094f22d3616cc082e4'}
SEEDS={
 'faq':'/general-information/frequently-asked-questions',
 'comparison_eu':'/transport-mode/road/european-union-eu27/country-comparison',
 'comparison_node':'/node/40',
 'comparison_extended':'/transport-mode/road/eu27-uk-norway-iceland-switzerland-turkey-liechtenstein',
 'target_eu':'/transport-mode/road/european-union-eu27/target-tracker',
 'map':'/interactive-map',
 'power_2024':NEWS+'eafo-analysis-trends-ev-charging-infrastructure-across-europe',
 'hdv_first':NEWS+'new-public-hdv-recharging-infrastructure-data-now-live-eafo',
 'hdv_nov2025':NEWS+'heavy-duty-electric-truck-charging-infrastructure-europe-eafo-data-update',
 'hdv_apr2026':NEWS+'april-2026-heavy-duty-vehicle-charging-data-published-eafo',
 'news_feb2026':NEWS+'eafo-data-update-17-february-2026',
 'news_apr2026':NEWS+'eafo-data-update-16-april-2026',
 'news_may2026':NEWS+'eafo-data-update-15-may-2026',
 'news_jun2026':NEWS+'eafo-data-update-15-june-2026',
 **{'news_'+m+'2026':NEWS+'eafo-data-update-news-flash-'+m+'-2026' for m in ('july','august','september','october','november')},
}
BINARY={
 '/system/files/documents/2026-05/EAFO_April_2026_HDV%20Recharging%20Infrastructure.xlsx':'hdv_apr2026',
 '/system/files/documents/2026-06/Recharging%20points%20per%20power%20level%20%28AFIR%29%20dataset%20%282020%20-%20May%202026%29.xlsx':'faq',
 '/system/files/documents/2026-05/AF%20fleet%20and%20AF%20share%201.xlsx':'faq',
 '/system/files/documents/2026-03/EAFO%20Market%20Uptake%20Webinar%2019032026.pdf':'webinar_202603',
}
def sha(b):return hashlib.sha256(b).hexdigest()
def utc():return dt.datetime.now(dt.timezone.utc).isoformat()
def req(ok,msg):
 if not ok:raise ValueError(msg)
class Page(HTMLParser):
 def __init__(self,url):
  super().__init__(convert_charrefs=True);self.url=url;self.links=set();self.config=[];self.buf=None
 def handle_starttag(self,t,attrs):
  a=dict(attrs)
  if t=='a' and a.get('href'):
   u=urljoin(self.url,a['href'])
   if valid(u):self.links.add(u)
  if t=='script' and a.get('type','').lower()=='application/json':self.buf=[]
 def handle_data(self,s):
  if self.buf is not None:self.buf.append(s)
 def handle_endtag(self,t):
  if t=='script' and self.buf is not None:
   try:
    v=json.loads(''.join(self.buf))
    if isinstance(v,dict) and ('dataset' in v or 'service' in v):
     ds=v.get('dataset');u=ds.get('source') if isinstance(ds,dict) else None
     self.config.append({'source':urljoin(self.url,u) if isinstance(u,str) else None,'configuration':v})
   except (ValueError,TypeError):pass
   self.buf=None
def parse(b,u):
 p=Page(u);p.feed(b.decode('utf-8-sig',errors='replace'));return p
def classify(u,missing,known):
 path=urlsplit(u).path
 if u in missing:return 'fresh_page_redeclared_missing_exact_url'
 if path in {urlsplit(x).path for x in missing}:return 'same_path_new_declared_url'
 if path.rsplit('/',1)[-1] in {urlsplit(x).path.rsplit('/',1)[-1] for x in missing} and u not in known:return 'same_family_new_route_or_vintage'
 if u not in known and any(t in path.lower() for t in ('power_output','power_per','recharging_power','hdv','total_power')):return 'new_power_or_hdv_route'
 return None
def validate(b,kind):
 if kind=='csv':return csv_shape(b)
 if kind=='xlsx':
  with zipfile.ZipFile(io.BytesIO(b)) as z:
   req(z.testzip() is None and 'xl/workbook.xml' in z.namelist(),'not intact XLSX')
   return {'workbook_members':len(z.namelist())}
 if kind=='pdf':req(b.startswith(b'%PDF-'),'not PDF');return {}
 req(b'<html' in b[:65536].lower() or b'<!doctype html' in b[:65536].lower(),'not HTML')
 return {}
class Redirect(HTTPRedirectHandler):
 def redirect_request(self,req_,fp,code,msg,headers,newurl):
  req(valid(newurl),'off-domain redirect rejected')
  return super().redirect_request(req_,fp,code,msg,headers,newurl)
class StopCapture(Exception):pass
class Fetch:
 def __init__(self,delay):self.delay=delay;self.last=None;self.opener=build_opener(Redirect())
 def get(self,u):
  req(valid(u),'off-domain URL')
  if self.last is not None:time.sleep(max(0,self.delay-(time.monotonic()-self.last)))
  try:
   with self.opener.open(Request(u,headers={'User-Agent':'WDS academic research (serial recovery)','Accept':'*/*'}),timeout=45) as res:
    req(valid(res.geturl()),'off-domain response');b=res.read(32*1024*1024+1)
    req(0<len(b)<=32*1024*1024,'empty/oversize response')
    return b,res.geturl(),dict(res.headers.items())
  except HTTPError as e:
   if e.code in (403,429):raise StopCapture('HTTP '+str(e.code)+'; stop, Retry-After='+str(e.headers.get('Retry-After')))
   raise
  finally:self.last=time.monotonic()
def test():
 prior_self_test()
 u=ROOT+'/sites/default/files/csv/italy/eu_27_hdv.csv?token=1'
 p=parse(('<html><script type="application/json">'+json.dumps({'dataset':{'source':u}})+'</script><script type="application/json">{"dataset":{"source":[[1,2]]}}</script></html>').encode(),ROOT)
 req(len(p.config)==2 and p.config[1]['source'] is None,'inline fixture')
 req(classify(u,{u},set())=='fresh_page_redeclared_missing_exact_url','exact')
 req(classify(u[:-1]+'2',{u},set())=='same_path_new_declared_url','new token')
 req(classify(ROOT+'/sites/default/files/csv/italy/other.csv',{u},set()) is None,'unrelated')
 validate(b'a,b\n1,2\n','csv')
 print('R3_SELF_TEST_PASS',flush=True)
def main():
 a=argparse.ArgumentParser();a.add_argument('--repo',type=Path);a.add_argument('--out',type=Path);a.add_argument('--delay',type=float,default=8);a.add_argument('--plan-only',action='store_true');a.add_argument('--self-test',action='store_true');q=a.parse_args();test()
 if q.self_test:return
 req(q.repo is not None and q.delay>=5,'repo and delay >=5 required')
 raw=q.repo/'01-data-collection/electric-mobility/charging-infrastructure/raw'
 known=set();refs=0;missing=set()
 for n,h in PINS.items():
  m,items,digest=read_bundle(raw/n)
  req(digest==h,'frozen archive mismatch '+n);refs+=len(items)
  known.update(r['url'] for r,b in items if r['kind']=='http_data_response')
  if 'missing_csv' in m:missing=set(m['missing_csv'])
 req(refs==666 and len(known)==470 and len(missing)==25,'frozen census')
 seeds=dict(SEEDS)
 for u in sorted(missing):
  geo=urlsplit(u).path.split('/')[-2]
  if geo!='other-graphs':seeds['infra_'+geo]='/transport-mode/road/'+geo+'/infrastructure'
 for geo in ('italy','france','germany','spain'):
  seeds['target_'+geo]='/transport-mode/road/'+geo+'/target-tracker'
  seeds['infra_'+geo]='/transport-mode/road/'+geo+'/infrastructure'
 print('R3_PLAN',json.dumps({'baseline_refs':refs,'missing':len(missing),'pages':len(seeds),'explicit_binary':len(BINARY)}),flush=True)
 if q.plan_only:return
 req(q.out is not None,'out required');dest=q.out.resolve();dest.mkdir(parents=True,exist_ok=False);bundle=dest.with_suffix('.zip');req(not bundle.exists(),'ZIP already exists')
 f=Fetch(q.delay);records=[];errors=[];configs=[];candidates=collections.defaultdict(set);binaries=collections.defaultdict(set);stopped=False
 def capture(key,u,kind,reason):
  try:
   b,final,headers=f.get(u);shape=validate(b,kind);h=sha(b);path='objects/'+h[:2]+'/'+h;target=dest/path;target.parent.mkdir(parents=True,exist_ok=True)
   if not target.exists():target.write_bytes(b)
   records.append(dict(key=key,url=u,final_url=final,kind=kind,sha256=h,bytes=len(b),path=path,retrieved_utc=utc(),headers=headers,reason=reason,shape=shape))
   print('ACQUIRED',key,kind,len(b),h[:12],flush=True);return b,final,h
  except StopCapture:raise
  except Exception as e:
   errors.append(dict(key=key,url=u,kind=kind,reason=reason,error=str(e),http_status=getattr(e,'code',None)));print('OPEN',key,kind,str(e),flush=True);return None
 try:
  # Prioritize independent published workbooks before chart probes.
  for path,key in BINARY.items():capture(key,ROOT+path,'xlsx' if path.endswith('.xlsx') else 'pdf','official_publication_link')
  for key,path in seeds.items():
   hit=capture(key,ROOT+path,'html','new_official_page')
   if hit is None:continue
   b,final,h=hit;page=parse(b,final)
   for i,c in enumerate(page.config):
    configs.append(dict(page_key=key,page_sha256=h,index=i,**c))
    u=c['source']
    if u and valid(u,True):
     reason=classify(u,missing,known)
     if reason:candidates[u].add(key)
   if key in ('faq','hdv_apr2026'):
    for u in page.links:
     path=unquote(urlsplit(u).path).lower()
     if path.endswith('.xlsx') and any(x in path for x in ('hdv','recharging points','af fleet')):
      binaries[u].add(key)
  done={r['url'] for r in records}
  for u,keys in sorted(binaries.items()):
   if u not in done:capture(','.join(sorted(keys)),u,'xlsx','newly_discovered_official_download')
  for u,keys in sorted(candidates.items()):
   capture(','.join(sorted(keys)),u,'csv',classify(u,missing,known))
 except (StopCapture,KeyboardInterrupt) as e:
  stopped=True;errors.append({'stage':'stop','error':str(e)});print('STOP',str(e),flush=True)
 successful={r['url'] for r in records if r['kind']=='csv'}
 result={'version':'R3','baseline_archives':PINS,'baseline_missing_urls':sorted(missing),'seed_pages':seeds,'references':records,'errors':errors,'chart_configurations':configs,'csv_candidates':{u:sorted(k) for u,k in sorted(candidates.items())},'exact_old_url_recovered':sorted(missing&successful),'old_urls_not_exactly_recovered':sorted(missing-successful),'stopped':stopped,'finished_utc':utc(),'scope':'Acquisition only; fresh URL or alternative publication is not proof of equal vintage or grain.'}
 (dest/'manifest.json').write_bytes((json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode('utf8'))
 with zipfile.ZipFile(bundle,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
  for path in sorted(dest.rglob('*')):
   if path.is_file():z.write(path,path.relative_to(dest).as_posix())
 with zipfile.ZipFile(bundle) as z:
  req(z.testzip() is None,'bundle CRC')
  for r in records:
   b=z.read(r['path']);req(len(b)==r['bytes'] and sha(b)==r['sha256'],'bundle member')
 print('EAFO_R3_ACQUISITION',json.dumps({'acquired':dict(collections.Counter(r['kind'] for r in records)),'errors':len(errors),'chart_configurations':len(configs),'csv_candidates':len(candidates),'exact_old_recovered':len(missing&successful),'stopped':stopped}),flush=True)
 print('ZIP='+str(bundle),flush=True)
 with bundle.open('rb') as z:print('SHA256='+hashlib.file_digest(z,'sha256').hexdigest(),flush=True)
if __name__=='__main__':main()
