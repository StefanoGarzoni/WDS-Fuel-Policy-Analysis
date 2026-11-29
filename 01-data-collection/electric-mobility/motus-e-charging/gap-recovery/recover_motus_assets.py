#!/usr/bin/env python3
"""Recover missing public chart attachments declared by frozen Motus-E HTML."""
import argparse, collections, datetime as dt, hashlib, html.parser, json, re, sys, zipfile
from pathlib import Path
from urllib.parse import urljoin, urlsplit, unquote, urldefrag
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
BASE='a047561053e94895a1ae8ac75fe2e363351103a03bfe46676c8befbf19229e76'
def sha(b):return hashlib.sha256(b).hexdigest()
def require(ok,msg):
 if not ok:raise ValueError(msg)
class Links(html.parser.HTMLParser):
 def __init__(self,base):super().__init__(convert_charrefs=True);self.base=base;self.links=set()
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  for k in ('href','src','data-orig-src','data-src','data-lazy-src'):
   v=a.get(k)
   if not v:continue
   try:u=urldefrag(urljoin(self.base,v))[0];p=urlsplit(u)
   except ValueError:continue
   if p.scheme!='https' or p.hostname not in ('www.motus-e.org','motus-e.org') or p.username or p.password or not p.path.startswith('/wp-content/uploads/'):continue
   name=unquote(p.path).rsplit('/',1)[-1].lower()
   if re.search(r'(distribuzione-geografica-dei-punti-di-ricarica|istogramma.storico|idr-text\.png)',name) and Path(name).suffix in ('.xlsx','.png','.jpg','.jpeg','.webp'):self.links.add(u)
def plan(base):
 with base.open('rb') as f:require(hashlib.file_digest(f,'sha256').hexdigest()==BASE,'base SHA-256 mismatch')
 with zipfile.ZipFile(base) as z:
  require(z.testzip() is None,'CRC');m=json.loads(z.read('manifest.json'));have={r['url'] for r in m['references']};missing=collections.defaultdict(set)
  for r in m['references']:
   b=z.read(r['path']);require(sha(b)==r['sha256'] and len(b)==r['bytes'],'object mismatch')
   if r['kind'] in ('article','landing'):
    p=Links(r['url']);p.feed(b.decode('utf8',errors='replace'));p.close()
    for u in p.links-have:missing[u].add(r['url'])
 return {u:sorted(v) for u,v in sorted(missing.items())}
def main():
 p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--out',type=Path);p.add_argument('--delay',type=float,default=4);p.add_argument('--plan-only',action='store_true');a=p.parse_args();missing=plan(a.base);print('RECOVERY_PLAN',len(missing),json.dumps(collections.Counter(Path(urlsplit(u).path).suffix for u in missing)),flush=True)
 if a.plan_only:
  print(json.dumps(missing,indent=2));return
 if not a.out or a.delay<3:p.error('--out required; delay >=3')
 from acquire_motus import Fetch, StopRate, check_asset, valid
 root=a.out.resolve();root.mkdir(parents=True,exist_ok=False);refs=[];failures=[];stopped=False;f=Fetch(a.delay)
 try:
  for u,parents in sorted(missing.items(),key=lambda t:(not t[0].lower().endswith('.xlsx'),t[0])):
   try:
    require(valid(u),'invalid source URL');b,final,headers=f.get(u);require(check_asset(final,b),'bad asset signature');h=sha(b);path='objects/'+h[:2]+'/'+h;dest=root/path;dest.parent.mkdir(parents=True,exist_ok=True)
    if not dest.exists():dest.write_bytes(b)
    refs.append(dict(kind='asset',url=u,final_url=final,parent_urls=parents,path=path,sha256=h,bytes=len(b),retrieved_utc=dt.datetime.now(dt.timezone.utc).isoformat(),content_type=headers.get('Content-Type',headers.get('content-type',''))));print('FILE',len(refs),len(missing),u,len(b),flush=True)
   except StopRate:raise
   except Exception as e:failures.append(dict(url=u,error=str(e)));print('FAILED',u,str(e),flush=True)
 except (StopRate,KeyboardInterrupt) as e:stopped=True;failures.append(dict(stage='stop',error=str(e)))
 summary=dict(requested=len(missing),acquired=len(refs),missing=sorted(set(missing)-{r['url'] for r in refs}),failures=len(failures),stopped=stopped)
 (root/'manifest.json').write_text(json.dumps(dict(base_sha256=BASE,plan=missing,references=refs,failures=failures,summary=summary),ensure_ascii=False,indent=2)+'\n',encoding='utf8');bundle=root.with_suffix('.zip')
 with zipfile.ZipFile(bundle,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
  for p in sorted(root.rglob('*')):
   if p.is_file():z.write(p,p.relative_to(root))
 with zipfile.ZipFile(bundle) as z:
  require(z.testzip() is None,'recovery CRC')
  for r in refs:require(sha(z.read(r['path']))==r['sha256'],'recovery object hash')
 with bundle.open('rb') as f:hash_value=hashlib.file_digest(f,'sha256').hexdigest()
 print('MOTUS_RECOVERY_RESULT',json.dumps(summary),flush=True);print('ZIP',bundle,flush=True);print('SHA256',hash_value,flush=True);print('RECOVERY_REVIEW_REQUIRED',flush=True)
if __name__=='__main__':main()
