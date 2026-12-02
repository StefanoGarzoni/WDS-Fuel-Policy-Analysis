"""Bounded follow-up of the two historical price annexes missed by the first collector."""
import argparse, datetime as dt, gzip, hashlib, io, json, time, urllib.error, urllib.parse, urllib.request, zipfile
from pathlib import Path
PACKAGE='13f15cce7628eb8a912730055a0d7bd684fd3a9765501834d06d5b1a78ec063d'
URLS={
 'household':'https://ec.europa.eu/eurostat/cache/metadata/Annexes/nrg_prc_e_sims_an_Historical_data_(prior_to_2007.gz',
 'non_household':'https://ec.europa.eu/eurostat/cache/metadata/Annexes/nrg_prc_e_sims_an_Historical_data_(_prior_to_200.gz',
}
LIMIT=32*1024*1024

def require(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def allowed(u):
 p=urllib.parse.urlsplit(u);return p.scheme=='https' and p.hostname=='ec.europa.eu' and not p.username and not p.password and p.port in (None,443)
class Redirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,req,fp,code,msg,headers,newurl):
  require(allowed(newurl),'unexpected redirect');return super().redirect_request(req,fp,code,msg,headers,newurl)
def fetch(url):
 require(allowed(url),'host');req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 (WDS academic research)','Accept-Encoding':'identity'})
 with urllib.request.build_opener(Redirect()).open(req,timeout=45) as r:
  b=r.read(LIMIT+1);require(allowed(r.geturl()),'final host');return b,dict(final_url=r.geturl(),http_status=r.status,content_type=r.headers.get('Content-Type'))
def collect(out,fetcher=fetch,delay=3):
 records=[];objects={};stop=False
 for label,url in URLS.items():
  rec=dict(label=label,url=url,retrieved_utc=dt.datetime.now(dt.timezone.utc).isoformat());records.append(rec)
  if stop:rec['status']='not_attempted_after_429';continue
  try:
   data,info=fetcher(url);rec.update(info);require(0<len(data)<=LIMIT,'response length');require(data.startswith(b'\x1f\x8b'),'gzip signature')
   with gzip.GzipFile(fileobj=io.BytesIO(data)) as g:raw=g.read(4*LIMIT+1)
   require(0<len(raw)<=4*LIMIT,'decoded size');h=sha(data);path='objects/'+h+'.gz';objects[path]=data
   rec.update(status='retrieved',path=path,sha256=h,bytes=len(data),decoded_sha256=sha(raw),decoded_bytes=len(raw),decoded_prefix_hex=raw[:16].hex())
  except (OSError,ValueError,EOFError) as e:
   rec.update(status='failed',http_status=getattr(e,'code',rec.get('http_status')),error=str(e)[:500]);stop=isinstance(e,urllib.error.HTTPError) and e.code==429
  finally:time.sleep(delay)
 m=dict(scope='historical price annex acquisition only',parent_package_sha256=PACKAGE,requests=records,unique_objects=len(objects))
 with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
  for path,data in sorted(objects.items()):z.writestr(path,data)
  z.writestr('manifest.json',json.dumps(m,indent=2,sort_keys=True)+'\n')
 with zipfile.ZipFile(out) as z:
  require(z.testzip() is None,'ZIP CRC')
  for path,data in objects.items():require(z.read(path)==data,'object mismatch')
 return m
def self_test():
 import tempfile
 def fake(u):
  if u==URLS['household']:return gzip.compress(b'fixture',mtime=0),dict(http_status=200,final_url=u)
  raise urllib.error.HTTPError(u,404,'fixture',None,None)
 with tempfile.TemporaryDirectory() as td:
  m=collect(Path(td)/'test.zip',fake,0);require(m['unique_objects']==1 and [r['status'] for r in m['requests']]==['retrieved','failed'],'fixture')
  def rate(u):raise urllib.error.HTTPError(u,429,'fixture',None,None)
  m=collect(Path(td)/'rate.zip',rate,0);require([r['status'] for r in m['requests']]==['failed','not_attempted_after_429'],'429')
 print('ELECTRICITY_HISTORICAL_SELF_TEST_PASS')
def main():
 p=argparse.ArgumentParser();p.add_argument('--self-test',action='store_true');p.add_argument('--package',type=Path);p.add_argument('--out',type=Path);a=p.parse_args()
 if a.self_test:self_test();return
 require(a.package is not None and sha(a.package.read_bytes())==PACKAGE,'original package pin');require(a.out is not None and not a.out.exists(),'fresh ZIP required');m=collect(a.out)
 print('ELECTRICITY_HISTORICAL_PACKAGE_PASS',json.dumps({'statuses':{r['label']:r['status'] for r in m['requests']},'unique_objects':m['unique_objects'],'sha256':sha(a.out.read_bytes()),'bytes':a.out.stat().st_size},sort_keys=True));print('ZIP:',a.out)
if __name__=='__main__':main()
