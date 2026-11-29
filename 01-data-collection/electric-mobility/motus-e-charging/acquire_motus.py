#!/usr/bin/env python3
"""Acquire publicly linked Motus-E source bytes; serial, bounded, no restricted routes."""
import argparse,collections,datetime as dt,hashlib,html.parser,json,re,time,urllib.error,urllib.request,urllib.parse,xml.etree.ElementTree as ET,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
HOSTS={'www.motus-e.org','motus-e.org'}
LIMIT=64*1024*1024
ASSETS={'.pdf','.png','.jpg','.jpeg','.webp','.xlsx','.xls','.csv','.zip'}
BLOCK=('area-riservata','acquista','carrello','checkout','my-account','login','wp-admin')
def sha(b):return hashlib.sha256(b).hexdigest()
def utc():return dt.datetime.now(dt.timezone.utc).isoformat()
def valid(u):
 try:
  p=urllib.parse.urlsplit(u)
  return p.scheme=='https' and p.hostname in HOSTS and not p.username and not p.password and not any(x in p.path.lower() for x in BLOCK)
 except (ValueError,TypeError):return False
def resolve(base,u):
 try:return urllib.parse.urldefrag(urllib.parse.urljoin(base,u))[0]
 except (ValueError,TypeError):return ''
def article(u):
 p=urllib.parse.urlsplit(u).path
 return bool(re.fullmatch(r'/analisi-di-mercato/[^/]+/?',p)) and not re.search(r'/page/?$',p)
def news(u):
 p=urllib.parse.urlsplit(u).path
 return bool(re.fullmatch(r'/(news|news-associative)/[^/]+/?',p)) and bool(re.search(r'ricaric|colonnin|infrastruttur',p,re.I))
def asset(u):
 p=urllib.parse.urlsplit(u).path
 return p.startswith('/wp-content/uploads/') and Path(p).suffix.lower() in ASSETS
def related(u,txt):
 return bool(re.search(r'ricaric|infrastruttur|colonnin|(?:^|[_/@-])idr(?:[_/@.-]|$)|charging',urllib.parse.unquote(u)+' '+txt,re.I))
class Links(html.parser.HTMLParser):
 def __init__(self,base):
  super().__init__(convert_charrefs=True);self.base=base;self.links=[];self.a=None
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag=='a' and a.get('href'):self.a=[resolve(self.base,a['href']),a.get('title') or '']
  elif tag=='img':
   for k in ('src','data-src','data-lazy-src'):
    if a.get(k):self.links.append((resolve(self.base,a[k]),(a.get('alt') or '')+' '+(a.get('title') or '')))
 def handle_data(self,t):
  if self.a is not None:self.a[1]+=' '+t
 def handle_endtag(self,tag):
  if tag=='a' and self.a is not None:self.links.append(tuple(self.a));self.a=None
def links(b,u):
 p=Links(u);p.feed(b.decode('utf8',errors='replace'));p.close();return [(v,t) for v,t in p.links if valid(v)]
def xml_links(b):
 root=ET.fromstring(b);kind=root.tag.rsplit('}',1)[-1]
 if kind not in ('sitemapindex','urlset'):raise ValueError('not sitemap')
 return kind,[e.text.strip() for e in root.iter() if e.tag.rsplit('}',1)[-1]=='loc' and e.text and valid(e.text.strip())]
def check_asset(u,b):
 ext=Path(urllib.parse.urlsplit(u).path).suffix.lower()
 if ext=='.pdf':return b.startswith(b'%PDF-') and b'%%EOF' in b[-4096:]
 if ext=='.png':return b.startswith(b'\x89PNG\r\n\x1a\n')
 if ext in ('.jpg','.jpeg'):return b.startswith(b'\xff\xd8\xff')
 if ext=='.webp':return b[:4]==b'RIFF' and b[8:12]==b'WEBP'
 if ext in ('.xlsx','.zip'):return zipfile.is_zipfile(__import__('io').BytesIO(b))
 if ext=='.xls':return b.startswith(bytes.fromhex('d0cf11e0a1b11ae1'))
 if ext=='.csv':return bool(b.strip()) and not b.lstrip().startswith(b'<')
 return False
class Redirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,req,fp,code,msg,headers,newurl):
  if not valid(newurl):raise ValueError('blocked redirect '+newurl)
  return super().redirect_request(req,fp,code,msg,headers,newurl)
class StopRate(Exception):pass
class Fetch:
 def __init__(self,delay):self.delay=delay;self.last=0;self.op=urllib.request.build_opener(Redirect())
 def get(self,u):
  if not valid(u):raise ValueError('blocked URL '+u)
  for attempt in range(3):
   time.sleep(max(0,self.delay-(time.monotonic()-self.last)))
   try:
    with self.op.open(urllib.request.Request(u,headers={'User-Agent':'WDS university research / sequential public source capture','Accept':'*/*'}),timeout=90) as res:
     b=res.read(LIMIT+1)
     if not b or len(b)>LIMIT or not valid(res.geturl()):raise ValueError('invalid or oversized response')
     return b,res.geturl(),dict(res.headers.items())
   except urllib.error.HTTPError as e:
    if e.code==429:
     if attempt==2:raise StopRate('persistent HTTP 429')
     from email.utils import parsedate_to_datetime
     raw=e.headers.get('Retry-After','');wait=60*(2**attempt)
     try:wait=max(wait,float(raw))
     except ValueError:
      try:wait=max(wait,(parsedate_to_datetime(raw)-dt.datetime.now(dt.timezone.utc)).total_seconds())
      except (ValueError,TypeError):pass
     if wait>600:raise StopRate('Retry-After exceeds 600 seconds')
     print('RATE_LIMIT_COOLDOWN',int(wait),flush=True);time.sleep(wait)
    elif e.code in (408,500,502,503,504) and attempt<2:time.sleep(20*(attempt+1))
    else:raise
   except (urllib.error.URLError,TimeoutError):
    if attempt==2:raise
    time.sleep(20*(attempt+1))
   finally:self.last=time.monotonic()
def self_test():
 base='https://www.motus-e.org/analisi-di-mercato/example/'
 ls=links(b'<a href="/wp-content/uploads/2026/a.pdf">Scarica infografica ricarica</a><a href="/area-riservata-report/">private</a>',base)
 assert len(ls)==1 and asset(ls[0][0]) and related(*ls[0])
 assert article(base) and not article('https://www.motus-e.org/analisi-di-mercato/page/2/')
 assert not valid('https://www.motus-e.org.evil.test/')
 assert check_asset('https://www.motus-e.org/wp-content/uploads/a.pdf',b'%PDF-1.4\n%%EOF')
 assert not check_asset('https://www.motus-e.org/wp-content/uploads/a.pdf',b'<html>login</html>')
 assert xml_links(b'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>https://www.motus-e.org/analisi-di-mercato/test/</loc></url></urlset>')[0]=='urlset'
 # Real-world HTML permits valueless attributes; regression for the owner crash.
 fixtures=[
  (b'<img src="/wp-content/uploads/a.png" alt title="ricarica" />',1,'ricarica'),
  (b'<img src="/wp-content/uploads/a.png" alt="ricarica" title />',1,'ricarica'),
  (b'<img src="/wp-content/uploads/a.png" alt title />',1,''),
  (b'<a href="/wp-content/uploads/a.pdf" title>Scarica ricarica</a>',1,'Scarica ricarica'),
  (b'<img src alt title /><a href title>empty</a>',0,''),
  (b'<a href="https://[invalid">bad</a><a href="/wp-content/uploads/a.pdf">good</a>',1,'good'),
  (b'<a href="https://www.motus-e.org.evil.test/a.pdf">bad</a><a href="/area-riservata/a.pdf">bad</a>',0,''),
  (b'<img data-src="/wp-content/uploads/a.png" alt title /><img data-lazy-src="/wp-content/uploads/b.png" alt="ricarica" title />',2,'ricarica')]
 for b,n,t in fixtures:
  found=links(b,base);assert len(found)==n and (not t or any(t in x[1] for x in found))
 print('PARSER_REGRESSION_PASS',len(fixtures),flush=True)
 print('SELF_TEST_PASS',flush=True)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path);ap.add_argument('--delay',type=float,default=4);ap.add_argument('--self-test',action='store_true');ap.add_argument('--max-articles',type=int,default=180);a=ap.parse_args();self_test()
 if a.self_test:return
 if not a.out or a.delay<3 or a.max_articles<1:ap.error('--out required; delay >=3; positive max-articles')
 seed=json.loads((HERE/'source_seeds.json').read_text(encoding='utf8'));root=a.out.resolve();root.mkdir(parents=True,exist_ok=False)
 refs=[];fail=[];seen={};f=Fetch(a.delay);sitemaps=set();discovered=set();pending_assets={};stopped=False;unexpected=None
 def get(u,kind,parent=None):
  if u in seen:return seen[u]
  try:
   b,final,h=f.get(u)
   if kind=='asset' and not check_asset(final,b):raise ValueError('invalid asset format')
   if kind in ('landing','article','index') and ('<html' not in b[:8192].decode('utf8',errors='ignore').lower() and b'<!DOCTYPE' not in b[:8192]):raise ValueError('not HTML')
   digest=sha(b);path='objects/'+digest[:2]+'/'+digest;obj=root/path;obj.parent.mkdir(parents=True,exist_ok=True)
   if not obj.exists():obj.write_bytes(b)
   refs.append(dict(kind=kind,url=u,final_url=final,parent=parent,path=path,sha256=digest,bytes=len(b),retrieved_utc=utc(),content_type=h.get('Content-Type',h.get('content-type','')),last_modified=h.get('Last-Modified',h.get('last-modified'))))
   seen[u]=b;print('FILE',kind,len(b),u,flush=True);return b
  except StopRate:raise
  except Exception as e:fail.append(dict(kind=kind,url=u,parent=parent,error=str(e)));print('FAILED',kind,u,str(e),flush=True);return None
 def queue_assets(b,u,landing=False):
  for v,t in links(b,u):
   if asset(v) and related(v,t) and (not landing or re.search(r'scaric|infografic',t,re.I)):
    pending_assets.setdefault(v,u)
 def page(u,kind='article'):
  b=get(u,kind)
  if b:
   queue_assets(b,u,kind=='landing')
   for v,t in links(b,u):
    if article(v) or news(v):discovered.add(v)
  return b
 try:
  for edition in seed['annual']:
   page(edition['landing'],'landing')
   for u in edition['assets']:get(u,'asset',edition['landing'])
  for u in seed['extra_assets']:get(u,'asset')
  for u in seed['public_articles']:page(u)
  # Standard public sitemap probes are discovery candidates, not promised endpoints.
  robots=get(seed['discovery_probes'][0],'robots')
  todo=list(seed['discovery_probes'][1:3])
  if robots:
   for line in robots.decode('utf8',errors='replace').splitlines():
    if line.lower().startswith('sitemap:'):
     u=line.split(':',1)[1].strip()
     if valid(u):todo.append(u)
  while todo and len(sitemaps)<30:
   u=todo.pop(0)
   if u in sitemaps:continue
   sitemaps.add(u);b=get(u,'sitemap')
   if not b:continue
   try:kind,urls=xml_links(b)
   except (ValueError,ET.ParseError) as e:fail.append(dict(kind='sitemap_parse',url=u,error=str(e)));continue
   if kind=='sitemapindex':
    todo.extend(v for v in urls if re.search(r'analisi|mercato|news|post|studi',v,re.I))
   else:discovered.update(v for v in urls if article(v) or news(v))
  for u in seed['discovery_probes'][3:]:
   b=page(u,'index')
   # Follow only explicitly linked archive pagination, bounded to 25 pages total.
   pending=[v for v,t in links(b,u) if re.fullmatch(re.escape(urllib.parse.urlsplit(u).path.rstrip('/'))+r'/page/\d+/?',urllib.parse.urlsplit(v).path)] if b else []
   visited={u}
   while pending and len(visited)<25:
    v=pending.pop(0)
    if v in visited:continue
    visited.add(v);bb=page(v,'index')
    if bb:pending.extend(w for w,t in links(bb,v) if re.fullmatch(re.escape(urllib.parse.urlsplit(u).path.rstrip('/'))+r'/page/\d+/?',urllib.parse.urlsplit(w).path) and w not in visited)
  extra=sorted(discovered-set(seen));print('DISCOVERED_ADDITIONAL_ARTICLES',len(extra),flush=True)
  for u in extra[:a.max_articles]:page(u)
  for u,parent in sorted(pending_assets.items()):get(u,'asset',parent)
 except (StopRate,KeyboardInterrupt) as e:
  stopped=True;fail.append(dict(kind='stop',error=str(e)));print('ACQUISITION_STOP',str(e),flush=True)
 except Exception as e:
  # Preserve all successful responses even when the discovery code fails.
  import traceback
  unexpected=traceback.format_exc();stopped=True;fail.append(dict(kind='unexpected_error',error=str(e),traceback=unexpected));print('ACQUISITION_ERROR',str(e),flush=True)
 summary=dict(references=len(refs),unique_objects=len({r['sha256'] for r in refs}),annual_landings=sum(r['kind']=='landing' for r in refs),assets=sum(r['kind']=='asset' for r in refs),articles=sum(r['kind']=='article' for r in refs),discovered_articles=len(discovered),unacquired_discovered_articles=sorted(discovered-set(seen)),unacquired_linked_assets=sorted(set(pending_assets)-set(seen)),failures=len(fail),stopped=stopped)
 m=dict(scope='public annual reports and published market/charging updates; paid content excluded',finished_utc=utc(),seed_sha256=sha((HERE/'source_seeds.json').read_bytes()),references=refs,failures=fail,summary=summary,discovery_sitemap_cap=30,additional_article_cap=a.max_articles)
 (root/'manifest.json').write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 bundle=root.with_suffix('.zip')
 with zipfile.ZipFile(bundle,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
  for q in sorted(root.rglob('*')):
   if q.is_file():z.write(q,q.relative_to(root))
 with zipfile.ZipFile(bundle) as z:
  assert z.testzip() is None
  for rec in refs:
   b=z.read(rec['path']);assert sha(b)==rec['sha256'] and len(b)==rec['bytes']
 with bundle.open('rb') as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
 print('MOTUS_ACQUISITION_RESULT',json.dumps(summary,ensure_ascii=False),flush=True);print('ZIP',bundle,flush=True);print('SHA256',digest,flush=True);print('ACQUISITION_REVIEW_REQUIRED',flush=True)
 if unexpected:
  print(unexpected,flush=True)
  raise SystemExit(1)
if __name__=='__main__':main()
