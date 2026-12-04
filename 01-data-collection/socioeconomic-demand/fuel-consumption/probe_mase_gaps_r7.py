#!/usr/bin/env python3
"""Bounded recapture: only new source links or explicitly reviewed revisions."""
import argparse,collections,concurrent.futures,datetime as dt,hashlib,io,json,re,time,urllib.request,zipfile
from pathlib import Path
from urllib.parse import urljoin,urlsplit,urldefrag
from bs4 import BeautifulSoup
BASE='https://sisen.mase.gov.it/dgsaie/'
PIN='592180ed57d29d61080f99513378ebb86c2eba46b6844152db8395520bfb5059'
HANDOFF='c1e97be4ae8973bf1578b52478c19a39daff4522eba1a39e3f4ac3617ce5cd36'
SOURCE_ASSET='WDS_MASE_SISEN_ORIGINALS_R4.zip'
HOST='sisen.mase.gov.it'
ANNUAL=re.compile(r'Consumi_Petrol(?:io|iferi)_(?:Definitivi_)?(\d{4})(?:_\d{1,2})?\.xlsx?$',re.I)
BULLETIN=re.compile(r'^(?:tab|tav)\.?\s*[\d\w–-]+\s*:\s*(?:vendite\b|immissioni\b|consumi\b)',re.I)
LIMIT=100*1024**2

def sha(b):return hashlib.sha256(b).hexdigest()
def now():return dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')
def allowed(u):
    p=urlsplit(u);return p.scheme=='https' and p.hostname==HOST and not p.username and not p.password and p.port in (None,443)
def dump(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2,sort_keys=True)+'\n',encoding='utf8')
def inventory(b,url,year):
    s=BeautifulSoup(b,'html.parser');main=s.select_one('main')
    if main is None:return [],'no_main'
    if main.select_one('.white-overlay'):return [],'loading'
    if year and not any(e.get_text(' ',strip=True)==f'Anno {year}' for e in main.select('h1,h2,h3,h4,h5')):return [],'year_not_rendered'
    rows=[]
    for a in main.select('a[href]'):
        u=urldefrag(urljoin(url,a['href']))[0];t=a.get_text(' ',strip=True);label=a.parent.get_text(' ',strip=True)
        if not allowed(u):continue
        file='/api/v1/cmis/documents/' in urlsplit(u).path or re.search(r'\.(?:xlsx?|xlsb|pdf|html?)$',urlsplit(u).path,re.I)
        if not file:continue
        if year and (BULLETIN.match(label) or BULLETIN.match(t)):rows.append(dict(url=u,label=label,anchor=t,year=year,family='bulletin',index_url=url))
        elif not year and ANNUAL.fullmatch(t):rows.append(dict(url=u,label=t,anchor=t,year=int(ANNUAL.fullmatch(t)[1]),family='consumption',index_url=url))
    return rows,'rendered' if rows else 'rendered_no_selected_links'
def reason(x,old):
    if x['url'] not in old:return 'new_url'
    y=x['year'];label=x['label'].lower()
    if x['family']=='consumption' and y in (2022,2023,2026):return 'explicit_annual_revision_check'
    if x['family']=='bulletin' and ((y==2023 and 'luglio' in label and re.match(r'tab\.\s*11:',label)) or (y==2026 and re.search(r'settembre|ottobre|novembre|dicembre',label))):return 'explicit_month_revision_check'
    return None
class Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if not allowed(newurl):raise ValueError('redirect outside SISEN')
        return super().redirect_request(req,fp,code,msg,headers,newurl)
def fetch(u):
    req=urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0 WDS University Research','Accept-Encoding':'identity','Referer':BASE})
    with urllib.request.build_opener(Redirect()).open(req,timeout=15) as res:
        if not allowed(res.geturl()):raise ValueError('unexpected final host')
        b=res.read(LIMIT+1);n=res.headers.get('Content-Length')
        if not b or len(b)>LIMIT or (n is not None and int(n)!=len(b)):raise ValueError('invalid length')
        if b.startswith(bytes.fromhex('d0cf11e0a1b11ae1')):ext='xls'
        elif b.startswith(b'PK'):
            with zipfile.ZipFile(io.BytesIO(b)) as z:
                assert z.testzip() is None;names=set(z.namelist());ext='xlsx' if 'xl/workbook.xml' in names else 'xlsb' if 'xl/workbook.bin' in names else None
                if not ext:raise ValueError('not workbook')
        elif b.startswith(b'%PDF-') and b'%%EOF' in b[-8192:]:ext='pdf'
        elif BeautifulSoup(b,'html.parser').select_one('table tr td'):ext='html'
        else:raise ValueError('invalid source body')
        return b,dict(sha256=sha(b),size_bytes=len(b),format=ext,final_url=res.geturl(),retrieved_at_utc=now(),content_disposition=res.headers.get('Content-Disposition'),last_modified=res.headers.get('Last-Modified'))

def main():
    p=argparse.ArgumentParser();p.add_argument('--handoff',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--self-test',action='store_true');a=p.parse_args()
    with a.handoff.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==HANDOFF
    with zipfile.ZipFile(a.handoff) as h:b=h.read(SOURCE_ASSET)
    assert sha(b)==PIN
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        m=json.loads(z.read('manifest.json'));old=m['receipts'];objects=m['objects'];assert len(old)==715 and len(objects)==712
        base=next(x for x in m['indexes'] if x['family']=='consumption');r,status=inventory(z.read(base['path']),base['url'],None);assert len(r)==25 and status=='rendered'
        assert len([x for x in r if reason(x,old)])==3
        b26=next(x for x in m['indexes'] if x['year']==2026);r,status=inventory(z.read(b26['path']),b26['url'],2026);assert len(r)==27 and status=='rendered'
        assert inventory(z.read(b26['path']),b26['url'],1996)[1]=='year_not_rendered'
        assert inventory(b'<main><div class="white-overlay"></div></main>',BASE,None)[1]=='loading'
        r,status=inventory(b'<main><a href="/dgsaie/api/v1/cmis/documents/new">Consumi_Petrolio_2026_10.xls</a></main>',BASE,None);assert len(r)==1 and reason(r[0],old)=='new_url'
    print('FROZEN_BASELINE_AND_SELECTOR_PASS',flush=True)
    if a.self_test:return 0
    root=a.out;root.mkdir(parents=True,exist_ok=False);(root/'indexes').mkdir();(root/'raw').mkdir();indexes=[];occ=[];receipts={};errors=[]
    from playwright.sync_api import sync_playwright
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(headless=True);page=browser.new_page()
            tasks=[(BASE+'consumi-petroliferi',None)]+[(BASE+'bollettino-petrolifero?anno='+str(y),y) for y in (2026,2023,*range(2002,1995,-1))]
            for i,(u,y) in enumerate(tasks):
                b=b'';rows=[];status='navigation_failed'
                try:
                    page.goto(u,wait_until='domcontentloaded',timeout=25000)
                    start=time.monotonic();last=None;stable=0
                    while time.monotonic()-start<15:
                        b=page.content().encode('utf8');rows,status=inventory(b,u,y);sig=(status,tuple(x['url'] for x in rows));stable=stable+1 if sig==last else 0;last=sig
                        if status=='rendered' and stable>=4:break
                        page.wait_for_timeout(500)
                    if not allowed(page.url):raise ValueError('index redirected outside SISEN')
                except Exception as e:errors.append(dict(url=u,error=str(e)[:300]));rows=[];status='navigation_failed'
                path=f'indexes/{i:02d}.html';(root/path).write_bytes(b);indexes.append(dict(url=u,year=y,status=status,path=path,sha256=sha(b),selected=len(rows)));occ.extend(rows);print('INDEX',y or 'consumption',status,len(rows),flush=True)
            browser.close()
        plan={}
        for x in occ:
            why=reason(x,old)
            if why:plan.setdefault(x['url'],dict(reason=why,occurrences=[]))['occurrences'].append(x)
        dump(root/'plan.json',plan)
        if len(plan)>250:raise ValueError('bounded delta exceeds 250 URLs; review saved plan')
        for off in range(0,len(plan),12):
            batch=list(plan)[off:off+12];bad=0
            with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
                fs={ex.submit(fetch,u):u for u in batch}
                for f in concurrent.futures.as_completed(fs):
                    u=fs[f]
                    try:
                        b,v=f.result();prev=old.get(u,{}).get('sha256');h=v['sha256'];status='UNCHANGED' if h==prev else 'EXISTING_OBJECT' if h in objects else 'NEW_OBJECT';path=None
                        if status=='NEW_OBJECT':path=f'raw/{h}.{v["format"]}';(root/path).write_bytes(b);assert sha((root/path).read_bytes())==h
                        receipts[u]=dict(v,status=status,previous_sha256=prev,path=path,reason=plan[u]['reason'])
                    except Exception as e:receipts[u]=dict(status='FAILED',error=str(e)[:300],reason=plan[u]['reason']);bad+=1
                    print('DELTA',len(receipts),'/',len(plan),receipts[u]['status'],u.rsplit('/',1)[-1],flush=True)
            if bad>=max(2,len(batch)//2):errors.append(dict(error='download circuit breaker'));break
    except Exception as e:errors.append(dict(error=str(e)[:500]))
    summary={'indexes':len(indexes),'index_statuses':dict(collections.Counter(x['status'] for x in indexes)),'receipt_statuses':dict(collections.Counter(x['status'] for x in receipts.values())),'errors':len(errors)}
    dump(root/'manifest.json',dict(baseline_sha256=PIN,indexes=indexes,occurrences=occ,receipts=receipts,errors=errors,summary=summary));archive=root.parent/(root.name+'_EVIDENCE.zip')
    with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for f in sorted(root.rglob('*')):
            if f.is_file():z.write(f,f.relative_to(root).as_posix())
    with zipfile.ZipFile(archive) as z:assert z.testzip() is None
    partial=bool(errors) or any(x['status']=='FAILED' for x in receipts.values()) or any(x['status']!='rendered' for x in indexes[:3]) or len(indexes)!=10
    print(json.dumps(summary,sort_keys=True),flush=True);print('EVIDENCE:',archive,flush=True);print('PROBE_PARTIAL' if partial else 'PROBE_COMPLETE_REVIEW_PENDING',flush=True);return 2 if partial else 0
if __name__=='__main__':raise SystemExit(main())
