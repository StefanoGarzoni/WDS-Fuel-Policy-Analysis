#!/usr/bin/env python3
"""Capture public EAFO charts and export evidence. No login or TLS bypass."""
import argparse, hashlib, json, re, zipfile, datetime as dt
from pathlib import Path
from urllib.parse import urlsplit, urljoin

HOST='alternative-fuels-observatory.ec.europa.eu'
ROOT='https://'+HOST
ROAD=ROOT+'/transport-mode/road'
EU='european-union-eu27'
EXT='eu27-uk-norway-iceland-switzerland-turkey-liechtenstein'
COUNTRIES='italy germany france spain austria belgium bulgaria croatia cyprus czech-republic denmark estonia finland greece hungary ireland latvia lithuania luxembourg malta netherlands poland portugal romania slovakia slovenia sweden iceland liechtenstein norway switzerland turkey united-kingdom'.split()
META=ROOT+'/system/files/documents/2025-03/Annex%20III%20for%20MOVE%20-%20EAFO_v2%20250117.pdf'
FAQ=ROOT+'/general-information/frequently-asked-questions'
NEWS=ROOT+'/general-information/news/eafo-data-update-news-flash-november-2026'
LEGAL='https://commission.europa.eu/legal-notice_en'

def sha(b):return hashlib.sha256(b).hexdigest()
def utc():return dt.datetime.now(dt.timezone.utc).isoformat()
def valid(u):
 p=urlsplit(u);return p.scheme=='https' and (p.hostname==HOST or p.hostname=='commission.europa.eu') and not p.username and not p.password

def discover(links):
 found={}
 for href in links:
  u=urljoin(ROAD+'/',href);p=urlsplit(u)
  if not valid(u) or p.hostname!=HOST:continue
  m=re.fullmatch(r'/transport-mode/road/([^/]+)/?',p.path)
  if m:found[m.group(1)]=ROOT+p.path.rstrip('/')
 return found

# Executed against the public rendered graph runtime. Preserve both the native
# CSV export (if available) and the complete series, including hidden series.
CHART_JS=r'''() => {
 const safe = v => {try{return JSON.parse(JSON.stringify(v));}catch(e){return null;}};
 const heading = el => {const a=[...document.querySelectorAll('h1,h2,h3,h4')].filter(h=>h.compareDocumentPosition(el)&4);return a.length?a[a.length-1].innerText:null;};
 const charts=[];
 for(const c of (window.Highcharts?.charts||[]).filter(Boolean)){
   let csv=null,rows=null,errors=[];
   try{if(typeof c.getCSV==='function')csv=c.getCSV(false);}catch(e){errors.push('getCSV '+String(e));}
   try{if(typeof c.getDataRows==='function')rows=safe(c.getDataRows());}catch(e){errors.push('getDataRows '+String(e));}
   const series=(c.series||[]).map(s=>({name:s.name,type:s.type,visible:s.visible,options_data:safe(s.options?.data),user_data:safe(s.userOptions?.data),points:safe((s.points||[]).map(p=>({x:p.x,y:p.y,name:p.name,category:p.category,value:p.value,options:p.options}))),xAxis:s.xAxis?.options?.id??null,yAxis:s.yAxis?.options?.id??null}));
   charts.push({engine:'Highcharts',index:c.index,container:c.renderTo?.id||null,heading:c.renderTo?heading(c.renderTo):null,title:c.title?.textStr??c.options?.title?.text??null,subtitle:c.subtitle?.textStr??c.options?.subtitle?.text??null,xAxis:(c.xAxis||[]).map(a=>({categories:safe(a.categories),names:safe(a.names),options:safe(a.userOptions)})),yAxis:(c.yAxis||[]).map(a=>safe(a.userOptions)),series,csv,rows,errors});
 }
 const tables=[...document.querySelectorAll('table')].map(t=>({heading:heading(t),html:t.outerHTML}));
 const controls=[...document.querySelectorAll('button,select,[role=button],input')].map(e=>({tag:e.tagName,text:(e.innerText||e.getAttribute('aria-label')||e.getAttribute('title')||'').trim(),options:e.tagName==='SELECT'?[...e.options].map(o=>({text:o.text,value:o.value,selected:o.selected})):null}));
 return {charts,tables,controls,headings:[...document.querySelectorAll('h1,h2,h3,h4')].map(x=>x.innerText),title:document.title,text:document.body?.innerText||''};
}'''

class Store:
 def __init__(self,root):
  self.root=root;root.mkdir(parents=True,exist_ok=False);self.refs=[]
 def put(self,b,kind,**meta):
  h=sha(b);path='objects/'+h[:2]+'/'+h;f=self.root/path;f.parent.mkdir(parents=True,exist_ok=True)
  if not f.exists():f.write_bytes(b)
  rec=dict(kind=kind,path=path,sha256=h,bytes=len(b),**meta);self.refs.append(rec);return rec
 def js(self,obj,kind,**meta):return self.put(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False).encode('utf8'),kind,**meta)
 def finish(self,manifest):
  manifest['references']=self.refs
  (self.root/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
  bundle=self.root.with_suffix('.zip')
  with zipfile.ZipFile(bundle,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=3,allowZip64=True) as z:
   for p in sorted(self.root.rglob('*')):
    if p.is_file():z.write(p,p.relative_to(self.root))
  with zipfile.ZipFile(bundle) as z:
   assert z.testzip() is None
   for r in self.refs:
    b=z.read(r['path']);assert len(b)==r['bytes'] and sha(b)==r['sha256']
  with bundle.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
  return bundle,digest

def self_test():
 import tempfile
 assert len(set(COUNTRIES))==33
 assert discover([ROAD+'/italy',ROAD+'/germany/', 'https://example.com/transport-mode/road/fake'])=={'italy':ROAD+'/italy','germany':ROAD+'/germany'}
 assert not valid('https://'+HOST+'.example.com/a')
 with tempfile.TemporaryDirectory() as d:
  s=Store(Path(d)/'test');a=s.put(b'abc','raw');b=s.put(b'abc','alias');assert a['path']==b['path'];s.finish({'test':True})
 print('SELF_TEST_PASS',flush=True)

def capture(page,url,key,store,failures,settle):
 responses=[]
 # Playwright caches its wrapper on the callable; builtin list.append cannot
 # accept that attribute. Use the same Python function for on/remove_listener.
 def on_response(response):
  responses.append(response)
 page.on('response',on_response)
 result={'key':key,'url':url,'charts':0,'csv':0,'tables':0,'frames':0,'links':[]};
 def fail(stage,e):failures.append({'key':key,'url':url,'stage':stage,'error':str(e)});print('WARNING',key,stage,str(e)[:220],flush=True)
 try:
  r=page.goto(url,wait_until='domcontentloaded',timeout=60000)
  if r is None or not r.ok or not valid(page.url):raise RuntimeError('navigation '+str(r.status if r else None)+' '+page.url)
  result['final_url']=page.url;store.put(r.body(),'http_html',key=key,url=r.url,status=r.status)
  page.wait_for_timeout(settle)
  # Lazy charts can mount when scrolled into view.
  for h in page.locator('h2,h3').all()[:50]:
   try:h.scroll_into_view_if_needed(timeout=1800);page.wait_for_timeout(150)
   except Exception:pass
  page.wait_for_timeout(settle)
  result['links']=page.locator('a[href]').evaluate_all('(els)=>els.map(e=>e.href)')
  store.put(page.content().encode('utf8'),'rendered_html',key=key,url=page.url)
  for i,frame in enumerate(page.frames):
   try:
    data=frame.evaluate(CHART_JS);result['frames']+=1
    store.js(data,'rendered_runtime',key=key,frame=i,url=frame.url)
    for j,c in enumerate(data['charts']):
     result['charts']+=1
     if isinstance(c.get('csv'),str) and c['csv'].strip():
      store.put(c['csv'].encode('utf8'),'native_chart_csv',key=key,frame=i,chart=j,heading=c.get('heading'),url=frame.url);result['csv']+=1
    result['tables']+=len(data['tables'])
   except Exception as e:fail('frame_'+str(i),e)
  for r in responses:
   try:
    ct=r.headers.get('content-type','').lower()
    if r.request.resource_type not in ('xhr','fetch') or not r.ok or not valid(r.url):continue
    if not any(x in ct for x in ('json','csv','xml','excel','spreadsheet','text/plain','text/html')):continue
    store.put(r.body(),'http_data_response',key=key,url=r.url,status=r.status,content_type=ct)
   except Exception as e:fail('response_body',e)
  if key.startswith(('infra:','target:','comparison:')) and result['charts']==0 and result['tables']==0:fail('no_chart_or_table','runtime not identified; inspect HTML/network and retry')
  result['status']='captured'
 except Exception as e:fail('page',e);result['status']='failed'
 finally:page.remove_listener('response',on_response)
 print('PAGE',key,result['status'],'charts',result['charts'],'csv',result['csv'],'tables',result['tables'],flush=True)
 return result

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path);ap.add_argument('--self-test',action='store_true');ap.add_argument('--settle-ms',type=int,default=2500);ap.add_argument('--only',nargs='+');a=ap.parse_args();self_test()
 if a.self_test:return
 if not a.out:ap.error('--out required')
 from playwright.sync_api import sync_playwright
 s=Store(a.out.resolve());failures=[];pages=[];manifest={'started_utc':utc(),'scope':'public road infrastructure; default graph state; target tracker and comparisons','discovery_baseline':COUNTRIES+[EU,EXT]}
 with sync_playwright() as pw:
  browser=None
  for channel in ('msedge','chrome',None):
   try:browser=pw.chromium.launch(channel=channel,headless=True);manifest['browser']=channel or 'playwright-chromium';break
   except Exception as e:failures.append({'stage':'browser_launch','channel':channel,'error':str(e)})
  if browser is None:raise RuntimeError('No browser available. Install Edge or run python -m playwright install chromium')
  ctx=browser.new_context(locale='en-GB',accept_downloads=True,ignore_https_errors=False);page=ctx.new_page()
  index=capture(page,ROAD,'index',s,failures,a.settle_ms);pages.append(index);found=discover(index['links']);manifest['road_index_discovered']=found
  slugs=list(dict.fromkeys(COUNTRIES+[EU]+[k for k in found if k!=EXT]));slugs=[k for k in slugs if not a.only or k in a.only]
  for slug in slugs:
   u=found.get(slug,ROAD+'/'+slug);res=capture(page,u+'/infrastructure','infra:'+slug,s,failures,a.settle_ms);pages.append(res)
   target=next((x for x in res['links'] if valid(x) and urlsplit(x).path.rstrip('/')==urlsplit(u).path+'/target-tracker'),None)
   if target:pages.append(capture(page,target,'target:'+slug,s,failures,a.settle_ms))
   else:failures.append({'key':'target:'+slug,'stage':'link_not_found','url':u})
  if not a.only:
   for key,u in [('comparison:eu27',ROOT+'/node/40'),('comparison:extended',found.get(EXT,ROAD+'/'+EXT)),('faq',FAQ),('news',NEWS),('legal',LEGAL)]:pages.append(capture(page,u,key,s,failures,a.settle_ms))
   try:
    r=ctx.request.get(META,timeout=60000);b=r.body()
    if not r.ok or not valid(r.url) or not b.startswith(b'%PDF-') or b'%%EOF' not in b[-4096:]:raise RuntimeError('metadata PDF not verified')
    s.put(b,'methodology_pdf',url=r.url,status=r.status)
   except Exception as e:failures.append({'stage':'metadata_pdf','url':META,'error':str(e)})
  ctx.close();browser.close()
 manifest.update(finished_utc=utc(),pages=pages,failures=failures,summary={'pages_requested':len(pages),'pages_captured':sum(p['status']=='captured' for p in pages),'infra_requested':len(slugs),'infra_with_charts':sum(p['key'].startswith('infra:') and p['charts']>0 for p in pages),'charts':sum(p['charts'] for p in pages),'native_csv':sum(p['csv'] for p in pages),'tables':sum(p['tables'] for p in pages),'failures':len(failures)})
 bundle,h=s.finish(manifest);print('EAFO_ACQUISITION_RESULT',json.dumps(manifest['summary']),flush=True);print('ZIP',bundle,flush=True);print('SHA256',h,flush=True)
 print('CAPTURE_COMPLETE_REVIEW_REQUIRED',flush=True)
if __name__=='__main__':main()
