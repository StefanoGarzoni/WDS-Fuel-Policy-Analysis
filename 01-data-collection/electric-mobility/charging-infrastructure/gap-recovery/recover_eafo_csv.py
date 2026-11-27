#!/usr/bin/env python3
"""Recover official CSV URLs declared in EAFO HTML; serial, bounded, respectful retry."""
import argparse,csv,datetime as dt,hashlib,io,json,re,time,zipfile
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin,urlsplit
from urllib.request import Request,urlopen
from urllib.error import HTTPError,URLError

HOST='alternative-fuels-observatory.ec.europa.eu'
ROOT='https://'+HOST
BASE_SHA='3172170c7a9c08052546d7338540e7c17be08ebc9098a7fa4f63f741e5fd0f56'
EU27=set('austria belgium bulgaria croatia cyprus czech-republic denmark estonia finland france germany greece hungary ireland italy latvia lithuania luxembourg malta netherlands poland portugal romania slovakia slovenia spain sweden'.split())
PRIORITY=['italy','germany','france','spain','european-union-eu27']

def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def utc():return dt.datetime.now(dt.timezone.utc).isoformat()
def require(x,msg):
 if not x:raise ValueError(msg)
def valid(u,csv_only=False):
 p=urlsplit(u)
 return p.scheme=='https' and p.hostname==HOST and not p.username and not p.password and (not csv_only or (p.path.startswith('/sites/default/files/csv/') and p.path.endswith('.csv')))
class Page(HTMLParser):
 def __init__(self,base):
  super().__init__(convert_charrefs=True);self.base=base;self.links=[];self.js=None;self.configs=[]
 def handle_starttag(self,tag,attrs):
  d=dict(attrs)
  if tag=='a' and d.get('href'):
   u=urljoin(self.base,d['href'])
   if valid(u):self.links.append(u)
  if tag=='script' and d.get('type')=='application/json':self.js=[]
 def handle_data(self,d):
  if self.js is not None:self.js.append(d)
 def handle_endtag(self,tag):
  if tag=='script' and self.js is not None:
   try:
    d=json.loads(''.join(self.js));u=d.get('dataset',{}).get('source')
    if isinstance(u,str):
     u=urljoin(self.base,u)
     if valid(u,True):self.configs.append({'url':u,'service':d.get('service'),'configuration':d})
   except (ValueError,AttributeError,TypeError):pass
   self.js=None
def parse(b,u):
 p=Page(u);p.feed(b.decode('utf-8-sig',errors='replace'));return p
def csv_shape(b):
 s=b.decode('utf-8-sig');require(not s.lstrip().startswith('<'),'HTML instead of CSV')
 rows=list(csv.reader(io.StringIO(s),strict=True));require(len(rows)>=1 and len(rows[0])>=2,'invalid CSV')
 require(all(len(r)==len(rows[0]) for r in rows),'ragged CSV')
 return {'rows_including_header':len(rows),'columns':len(rows[0]),'first_row':rows[0]}
def read_bundle(path,base=False):
 h=digest(path)
 if base:require(h==BASE_SHA,'base archive SHA-256 mismatch')
 with zipfile.ZipFile(path) as z:
  require(z.testzip() is None,'ZIP CRC failed');m=json.loads(z.read('manifest.json'));out=[]
  for r in m['references']:
   b=z.read(r['path']);require(len(b)==r['bytes'] and sha(b)==r['sha256'],'object mismatch '+r['path']);out.append((r,b))
 return m,out,h
def self_test():
 p=parse(b'<script type="application/json">{"dataset":{"source":"/sites/default/files/csv/italy/a.csv?token=1"}}</script><a href="/transport-mode/road/italy/target-tracker">x</a>',ROOT)
 require(len(p.configs)==1 and len(p.links)==1,'HTML fixture')
 require(csv_shape(b'YEAR,AC,DC\n2020,1,\n')['columns']==3,'CSV fixture')
 require(not valid('https://'+HOST+'.example.org/sites/default/files/csv/a.csv',True),'host validation')
 for b in (b'<html>error</html>',b'a,b\n1,2,3'):
  try:csv_shape(b)
  except ValueError:pass
  else:raise AssertionError('bad CSV accepted')
 print('SELF_TEST_PASS',flush=True)
class Limited(Exception):pass
class Fetcher:
 def __init__(self,delay):self.delay=delay;self.last=None
 def get(self,url):
  require(valid(url),'unexpected host')
  for attempt in range(3):
   if self.last is not None:time.sleep(max(0,self.delay-(time.monotonic()-self.last)))
   try:
    with urlopen(Request(url,headers={'User-Agent':'WDS academic research (serial source acquisition)','Accept':'*/*'}),timeout=60) as res:
     final=res.geturl();require(valid(final),'unexpected redirect');b=res.read();require(b,'empty HTTP response')
     return b,final,dict(res.headers.items())
   except HTTPError as e:
    if e.code==429:
     if attempt==2:raise Limited('HTTP 429 persisted after two cooldowns; stop acquisition')
     raw=e.headers.get('Retry-After');wait=60*(2**attempt)
     if raw:
      try:wait=max(wait,float(raw))
      except ValueError:
       try:wait=max(wait,(parsedate_to_datetime(raw)-dt.datetime.now(dt.timezone.utc)).total_seconds())
       except (ValueError,TypeError):pass
     if wait>600:raise Limited('Retry-After exceeds 600 seconds; stop and resume later')
     print('RATE_LIMIT_COOLDOWN',int(wait),'seconds',url,flush=True);time.sleep(wait)
    elif e.code in (408,500,502,503,504) and attempt<2:time.sleep(30*(attempt+1))
    else:raise
   except (URLError,TimeoutError):
    if attempt==2:raise
    time.sleep(30*(attempt+1))
   finally:self.last=time.monotonic()
  raise RuntimeError('unreachable')
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--base',type=Path,required=True);ap.add_argument('--previous',type=Path,nargs='*',default=[]);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--delay',type=float,default=8);ap.add_argument('--plan-only',action='store_true');a=ap.parse_args();self_test();require(a.delay>=5,'minimum delay is 5 seconds')
 m,items,h=read_bundle(a.base,True);inputs={a.base.name:h};pages={};data={};configs={};failures=[];refs=[]
 for p in a.previous:
  mm,ii,hh=read_bundle(p);require(mm.get('base_sha256')==BASE_SHA,'previous recovery base mismatch');inputs[p.name]=hh;items+=ii
 for rec,b in items:
  if rec['kind']=='http_html' and rec.get('key'):
   pages[rec['key']]=(rec,b)
  elif rec['kind']=='http_data_response' and valid(rec['url'],True):data[rec['url']]=rec
 def inventory(key):
  rec,b=pages[key];p=parse(b,rec['url'])
  for c in p.configs:configs.setdefault(c['url'],set()).add(key)
  return p
 for key in sorted(pages):inventory(key)
 country_index=m['road_index_discovered'];slugs=[s for s in country_index if s!='eu27-uk-norway-iceland-switzerland-turkey-liechtenstein'];slugs=sorted(slugs,key=lambda s:(PRIORITY.index(s) if s in PRIORITY else len(PRIORITY),s))
 target_candidates=EU27|{'european-union-eu27'}
 print('BASE_VERIFIED',len(m['references']),'declared_urls',len(configs),'missing_csv',len(set(configs)-set(data)),'missing_infra',[s for s in slugs if 'infra:'+s not in pages],flush=True)
 if a.plan_only:return
 root=a.out.resolve();root.mkdir(parents=True,exist_ok=False);f=Fetcher(a.delay);stopped=False
 def put(b,kind,**kw):
  h=sha(b);path='objects/'+h[:2]+'/'+h;p=root/path;p.parent.mkdir(parents=True,exist_ok=True)
  if not p.exists():p.write_bytes(b)
  rec=dict(kind=kind,path=path,sha256=h,bytes=len(b),retrieved_utc=utc(),**kw);refs.append(rec);return rec
 def get_page(key,u):
  if key in pages:return inventory(key)
  try:
   b,final,headers=f.get(u);p=parse(b,final)
   require(p.configs,'no official CSV configurations in page')
   rec=put(b,'http_html',key=key,url=final,requested_url=u,headers=headers);pages[key]=(rec,b);inventory(key);print('PAGE',key,len(p.configs),flush=True);return p
  except Limited:raise
  except Exception as e:failures.append({'stage':'page','key':key,'url':u,'error':str(e)});print('FAILED_PAGE',key,str(e),flush=True)
 def fetch_csv(u):
  if u in data:return
  try:
   b,final,headers=f.get(u);require(valid(final,True),'unexpected CSV redirect');shape=csv_shape(b);rec=put(b,'http_data_response',key=sorted(configs[u])[0],url=u,final_url=final,headers=headers,shape=shape);data[u]=rec
   print('CSV',len(data),'/',len(configs),urlsplit(u).path,shape['rows_including_header'],flush=True)
  except Limited:raise
  except Exception as e:failures.append({'stage':'csv','url':u,'error':str(e)});print('FAILED_CSV',u,str(e),flush=True)
 def process(key):
  for u in sorted(configs):
   if key in configs[u]:fetch_csv(u)
 try:
  for s in slugs:
   key='infra:'+s;u=country_index[s]+'/infrastructure';page=get_page(key,u)
   if page is not None:process(key)
   if s in target_candidates and page is not None:
    tkey='target:'+s;path=urlsplit(country_index[s]).path+'/target-tracker'
    link=next((x for x in page.links if urlsplit(x).path.rstrip('/')==path),None)
    if tkey in pages:inventory(tkey);process(tkey)
    elif link:
     if get_page(tkey,link) is not None:process(tkey)
    else:failures.append({'stage':'target_link_missing','key':tkey,'url':u})
  for key in ['comparison:eu27','comparison:extended']:process(key)
  for u in sorted(set(configs)-set(data)):fetch_csv(u)
 except Limited as e:stopped=True;failures.append({'stage':'rate_limit_stop','error':str(e)});print('RATE_LIMIT_STOP',str(e),flush=True)
 except KeyboardInterrupt:stopped=True;failures.append({'stage':'manual_stop','error':'interrupted'});print('MANUAL_STOP',flush=True)
 summary={'infra_pages':sum('infra:'+s in pages for s in slugs),'infra_expected':len(slugs),'target_pages':sum('target:'+s in pages for s in target_candidates),'target_candidates':len(target_candidates),'declared_csv_urls':len(configs),'available_declared_csv':len(set(configs)&set(data)),'missing_declared_csv':len(set(configs)-set(data)),'new_objects':len(refs),'failures':len(failures),'stopped':stopped}
 manifest={'base_sha256':BASE_SHA,'inputs':inputs,'finished_utc':utc(),'references':refs,'summary':summary,'failures':failures,'declared_csv':{u:sorted(ks) for u,ks in configs.items()},'missing_csv':sorted(set(configs)-set(data)),'missing_infrastructure_pages':[s for s in slugs if 'infra:'+s not in pages],'missing_target_candidates':sorted(s for s in target_candidates if 'target:'+s not in pages)}
 (root/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8');bundle=root.with_suffix('.zip')
 with zipfile.ZipFile(bundle,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
  for p in sorted(root.rglob('*')):
   if p.is_file():z.write(p,p.relative_to(root))
 read_bundle(bundle);print('EAFO_RECOVERY_RESULT',json.dumps(summary),flush=True);print('ZIP',bundle,flush=True);print('SHA256',digest(bundle),flush=True)
 print('RECOVERY_REVIEW_REQUIRED',flush=True)
if __name__=='__main__':main()
