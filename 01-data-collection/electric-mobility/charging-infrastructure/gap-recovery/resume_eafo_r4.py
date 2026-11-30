#!/usr/bin/env python3
"""Resume the stopped EAFO R3 acquisition, without re-fetching successful inputs.
Only published routes; bounded serial requests; stop immediately on HTTP 403/429.
"""
import argparse, collections, hashlib, json, time, zipfile
from pathlib import Path
from urllib.parse import urlsplit
from profile_eafo_r3 import PIN, profile, require, sha
import csv, io, datetime as dt
from html.parser import HTMLParser
from urllib.parse import urljoin
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError
ROOT='https://alternative-fuels-observatory.ec.europa.eu'
def utc():return dt.datetime.now(dt.timezone.utc).isoformat()
def valid(u,csv_only=False):
 p=urlsplit(u);return p.scheme=='https' and p.hostname==urlsplit(ROOT).hostname and not p.username and not p.password and (not csv_only or (p.path.startswith('/sites/default/files/csv/') and p.path.endswith('.csv')))
class Parser(HTMLParser):
 def __init__(self,url):super().__init__(convert_charrefs=True);self.url=url;self.buf=None;self.config=[]
 def handle_starttag(self,t,a):
  if t=='script' and dict(a).get('type')=='application/json':self.buf=[]
 def handle_data(self,s):
  if self.buf is not None:self.buf.append(s)
 def handle_endtag(self,t):
  if t!='script' or self.buf is None:return
  try:
   v=json.loads(''.join(self.buf))
   if isinstance(v,dict) and ('dataset' in v or 'service' in v):
    ds=v.get('dataset');u=ds.get('source') if isinstance(ds,dict) else None;self.config.append({'source':urljoin(self.url,u) if isinstance(u,str) else None,'configuration':v})
  except (ValueError,TypeError):pass
  self.buf=None
def parse(b,u):
 p=Parser(u);p.feed(b.decode('utf8'));return p
def validate(b,kind):
 if kind=='html':
  require(b'<html' in b[:65536].lower() or b'<!doctype html' in b[:65536].lower(),'not HTML');return {}
 s=b.decode('utf-8-sig');require(not s.lstrip().startswith('<'),'HTML instead of CSV');rows=list(csv.reader(io.StringIO(s),strict=True));require(rows and len(rows[0])>=2 and all(len(r)==len(rows[0]) for r in rows),'invalid CSV');return {'rows_including_header':len(rows),'columns':len(rows[0]),'first_row':rows[0]}
class Redirect(HTTPRedirectHandler):
 def redirect_request(self,req,fp,code,msg,headers,newurl):
  require(valid(newurl),'off-domain redirect rejected');return super().redirect_request(req,fp,code,msg,headers,newurl)
class StopCapture(Exception):pass
class Fetch:
 def __init__(self,delay):self.delay=delay;self.last=None;self.opener=build_opener(Redirect())
 def get(self,u):
  require(valid(u),'off-domain URL')
  if self.last is not None:time.sleep(max(0,self.delay-(time.monotonic()-self.last)))
  try:
   with self.opener.open(Request(u,headers={'User-Agent':'WDS academic research (serial recovery)','Accept':'*/*'}),timeout=45) as r:
    require(valid(r.geturl()),'off-domain response');b=r.read(32*1024*1024+1);require(0<len(b)<=32*1024*1024,'empty/oversize response');return b,r.geturl(),dict(r.headers.items())
  except HTTPError as e:
   if e.code in (403,429):raise StopCapture('HTTP '+str(e.code)+'; Retry-After='+str(e.headers.get('Retry-After')))
   raise
  finally:self.last=time.monotonic()

def load(path, base=False):
 with zipfile.ZipFile(path) as z:
  require(z.testzip() is None,'CRC '+path.name);m=json.loads(z.read('manifest.json'))
  if not base:require(m.get('r3_archive_sha256')==PIN and m.get('version')=='R4','wrong previous archive')
  refs=m['references'];objects={}
  for r in refs:
   b=z.read(r['path']);require(len(b)==r['bytes'] and sha(b)==r['sha256'],'object mismatch');objects[r['url']]=b
  return m,objects

def path(u):return urlsplit(u).path

def jobs(base,previous):
 missing={path(u) for u in base['baseline_missing_urls']};families={p.rsplit('/',1)[-1] for p in missing};done={r['url'] for r in base['references']};pages={r['key'] for r in base['references'] if r['kind']=='html'};candidates={u:set(keys) for u,keys in base['csv_candidates'].items()};terminal=set()
 for m,objects in previous:
  for a in m['attempts']:
   if a['status'] in ('ACQUIRED','HTTP_404','HTTP_410','INVALID_CONTENT'):terminal.add(a['url'])
  for r in m['references']:
   done.add(r['url'])
   if r['kind']!='html':continue
   pages.add(r['key']);p=parse(objects[r['url']],r['final_url'])
   for c in p.config:
    u=c['source']
    if u and valid(u,True) and (path(u) in missing or path(u).rsplit('/',1)[-1] in families or any(x in path(u).lower() for x in ('recharging_power','total_power','power_output'))):candidates.setdefault(u,set()).add(r['key'])
 queue=[]
 for u,ks in sorted(candidates.items()):
  if u not in done|terminal:queue.append({'key':','.join(sorted(ks)),'url':u,'kind':'csv','priority':0 if path(u) in missing else 2})
 for key,p in sorted(base['seed_pages'].items()):
  u=ROOT+p
  if key not in pages and u not in done|terminal:queue.append({'key':key,'url':u,'kind':'html','priority':1 if key in ('infra_norway','infra_portugal','infra_switzerland','infra_turkey','infra_united-kingdom') else 3})
 return sorted(queue,key=lambda j:(j['priority'],j['url']))

def main():
 a=argparse.ArgumentParser();a.add_argument('--r3',type=Path,required=True);a.add_argument('--previous',type=Path,nargs='*',default=[]);a.add_argument('--out',type=Path);a.add_argument('--delay',type=float,default=20);a.add_argument('--max-requests',type=int,default=20);a.add_argument('--plan-only',action='store_true');q=a.parse_args();require(q.delay>=15 and 1<=q.max_requests<=30,'delay >=15; 1..30 requests');profile(q.r3);base,_=load(q.r3,True);prev=[load(p) for p in q.previous];queue=jobs(base,prev)
 print('R4_PLAN',json.dumps({'pending':len(queue),'priorities':dict(collections.Counter(j['priority'] for j in queue)),'request_cap':q.max_requests}),flush=True)
 if q.plan_only:return
 require(q.out is not None,'out required');dest=q.out.resolve();bundle=dest.with_suffix('.zip');require(not bundle.exists(),'existing ZIP');dest.mkdir(parents=True,exist_ok=False);f=Fetch(q.delay);records=[];attempts=[];objects={};stopped=False;configs=[]
 for i in range(q.max_requests):
  current={'attempts':attempts,'references':records};queue=jobs(base,prev+[(current,objects)])
  tried={x['url'] for x in attempts};queue=[j for j in queue if j['url'] not in tried]
  if not queue:break
  j=queue[0];u=j['url'];attempt=dict(j,started_utc=utc());attempts.append(attempt)
  try:
   b,final,headers=f.get(u)
   if j['kind']=='csv':require(valid(final,True),'unexpected CSV redirect')
   try:shape=validate(b,j['kind'])
   except (ValueError,UnicodeError,zipfile.BadZipFile) as e:
    attempt.update(status='INVALID_CONTENT',error=str(e));print('OPEN',j['key'],attempt['status'],str(e),flush=True);continue
   h=sha(b);p='objects/'+h[:2]+'/'+h;target=dest/p;target.parent.mkdir(parents=True,exist_ok=True)
   if not target.exists():target.write_bytes(b)
   rec=dict(key=j['key'],url=u,kind=j['kind'],final_url=final,headers=headers,sha256=h,bytes=len(b),path=p,retrieved_utc=utc(),shape=shape);records.append(rec);objects[u]=b;attempt.update(status='ACQUIRED',sha256=h,bytes=len(b));print('ACQUIRED',j['key'],j['kind'],len(b),h[:12],flush=True)
   if j['kind']=='html':
    for n,c in enumerate(parse(b,final).config):configs.append(dict(page_key=j['key'],page_sha256=h,index=n,**c))
  except (StopCapture,KeyboardInterrupt) as e:
   stopped=True;attempt.update(status='STOP',error=str(e));print('STOP',u,str(e),flush=True);break
  except Exception as e:
   status=getattr(e,'code',None);attempt.update(status='HTTP_'+str(status) if status else 'ERROR',error=str(e));print('OPEN',u,attempt['status'],str(e),flush=True)
 final={'version':'R4','r3_archive_sha256':PIN,'previous_archives':{p.name:sha(p.read_bytes()) for p in q.previous},'references':records,'attempts':attempts,'chart_configurations':configs,'stopped':stopped,'finished_utc':utc(),'remaining_candidates':jobs(base,prev+[({'attempts':attempts,'references':records},objects)]),'scope':'Fresh declared routes only. Alternate routes/new tokens are not exact historical recovery; compare source content first.'}
 (dest/'manifest.json').write_bytes((json.dumps(final,ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode('utf8'))
 with zipfile.ZipFile(bundle,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
  for p in sorted(dest.rglob('*')):
   if p.is_file():z.write(p,p.relative_to(dest).as_posix())
 load(bundle);print('EAFO_R4_RESULT',json.dumps({'attempts':len(attempts),'statuses':dict(collections.Counter(a['status'] for a in attempts)),'acquired':len(records),'remaining_candidates':len(final['remaining_candidates']),'stopped':stopped}),flush=True);print('ZIP='+str(bundle),flush=True);print('SHA256='+sha(bundle.read_bytes()),flush=True)
if __name__=='__main__':main()
