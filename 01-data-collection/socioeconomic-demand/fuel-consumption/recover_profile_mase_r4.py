#!/usr/bin/env python3
"""R4: exact R3 audit, targeted original-source recovery and native-matrix profiling."""
from __future__ import annotations
import argparse, collections, concurrent.futures, datetime as dt, hashlib, io, json, re, sys, time, urllib.error, urllib.request, zipfile
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from bs4 import BeautifulSoup

BASE='https://sisen.mase.gov.it/dgsaie/'
PIN='d36b46e47f66619f893c2e9f4ccd3147c292f65ee0005f292e983153e3c9caab'
HOSTS={'sisen.mase.gov.it','www.mase.gov.it','mase.gov.it','www.unem.it','unem.it','www.istat.it','istat.it'}
EXTRA=[('historical_mase','https://www.mase.gov.it/sites/default/files/archivio/biblioteca/Annuario_statistiche_ambientali_2009.pdf'),('historical_unem','https://www.unem.it/wp-content/uploads/2016/01/STATISTICHE.pdf'),('historical_istat','https://www.istat.it/wp-content/uploads/2019/03/cap_1.pdf')]
REFS=[('open-data','Open data'),('note-legali','Note legali'),('questionario-petrolifero','Questionario petrolifero')]
LIMIT=100*1024**2

def sha(b): return hashlib.sha256(b).hexdigest()
def now(): return dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')
def dump(p,v):
    p.parent.mkdir(parents=True,exist_ok=True); t=p.with_suffix('.tmp'); t.write_text(json.dumps(v,ensure_ascii=False,indent=2,default=str)+'\n',encoding='utf-8'); t.replace(p)
def allowed(u):
    p=urlsplit(u); return p.scheme=='https' and p.hostname in HOSTS and not p.username and not p.password and p.port in (None,443)
def kind(b):
    if not b or len(b)>LIMIT: raise ValueError('empty/oversized payload')
    if b.startswith(bytes.fromhex('d0cf11e0a1b11ae1')): return 'xls'
    if b.startswith(b'PK'):
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            if z.testzip() is not None: raise ValueError('ZIP CRC')
            n=set(z.namelist())
            if '[Content_Types].xml' in n and 'xl/workbook.xml' in n: return 'xlsx'
            if '[Content_Types].xml' in n and 'xl/workbook.bin' in n: return 'xlsb'
        raise ValueError('unexpected ZIP')
    if b.startswith(b'%PDF-') and b'%%EOF' in b[-8192:]: return 'pdf'
    if BeautifulSoup(b,'html.parser').select_one('table tr td'): return 'html'
    raise ValueError('unexpected source format')
def audit(z):
    if z.testzip() is not None: raise ValueError('R3 CRC')
    m=json.loads(z.read('manifest.json')); r=m['receipts']; occ=m['occurrences']
    if len(r)!=684 or len(occ)!=684 or set(r)!={x['url'] for x in occ}: raise ValueError('R3 URL census')
    objects={}; aliases=collections.defaultdict(list)
    for u,v in r.items():
        b=z.read(v['path']); h=sha(b)
        if v['status']!='OK' or h!=v['sha256'] or len(b)!=v['size_bytes']: raise ValueError('R3 original integrity')
        objects[h]=v; aliases[h].append(u)
    if len(objects)!=681: raise ValueError('R3 object census')
    plan={}
    for x in m['indexes']:
        b=z.read(x['path'])
        if sha(b)!=x['sha256']: raise ValueError('R3 index digest')
        if x['family'] not in ('bulletin','balance'): continue
        for a in BeautifulSoup(b,'html.parser').select('main a[href]'):
            u=urljoin(x['url'],a['href']); label=a.parent.get_text(' ',strip=True)
            if u in r or not allowed(u) or '/api/v1/cmis/documents/' not in u: continue
            if x['family']=='bulletin' and re.search(r'\b(?:vendite|consumi|immissioni)\b',label,re.I):
                plan[u]={'family':'bulletin_recovery','year':x['year'],'label':label,'index_url':x['url']}
            if x['family']=='balance' and re.fullmatch(r'BEN_\d{4}\.pdf',a.get_text(' ',strip=True),re.I):
                plan[u]={'family':'balance_review','year':None,'label':label,'index_url':x['url']}
    counts=collections.Counter(v['family'] for v in plan.values())
    if counts!={'bulletin_recovery':10,'balance_review':21}: raise ValueError(f'R4 candidate census {counts}')
    for family,u in EXTRA: plan[u]={'family':family,'year':None,'label':family,'index_url':u}
    return m,objects,dict(plan),{h:us for h,us in aliases.items() if len(us)>1}

class Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if not allowed(newurl): raise ValueError('redirect outside allowlist')
        return super().redirect_request(req,fp,code,msg,headers,newurl)
def fetch(u,meta):
    if not allowed(u): raise ValueError('source outside allowlist')
    op=urllib.request.build_opener(Redirect()); req=urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0 WDS University Research','Accept-Encoding':'identity','Referer':BASE})
    for attempt in range(2):
        try:
            with op.open(req,timeout=15) as res:
                if not allowed(res.geturl()): raise ValueError('final host')
                b=res.read(LIMIT+1); ext=kind(b); length=res.headers.get('Content-Length')
                if length and len(b)!=int(length): raise ValueError('incomplete HTTP body')
                if meta['family']!='bulletin_recovery' and ext!='pdf': raise ValueError('expected PDF')
                return b,dict(meta,status='OK',format=ext,sha256=sha(b),size_bytes=len(b),final_url=res.geturl(),retrieved_at_utc=now(),content_type=res.headers.get('Content-Type'),last_modified=res.headers.get('Last-Modified'))
        except urllib.error.HTTPError as e:
            if attempt or e.code not in (500,502,503,504): raise
            time.sleep(2)
        except (TimeoutError,urllib.error.URLError):
            if attempt: raise
            time.sleep(2)
def refs(root):
    from playwright.sync_api import sync_playwright
    out=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True); page=browser.new_page()
        for slug,heading in REFS:
            u=BASE+slug; p=root/'references'/f'{slug}.html'; p.parent.mkdir(exist_ok=True)
            try:
                page.goto(u,wait_until='domcontentloaded',timeout=30000)
                page.get_by_role('heading',name=re.compile(heading,re.I)).first.wait_for(timeout=20000)
                text=page.locator('main').inner_text(timeout=5000)
                if len(text)<100 or not allowed(page.url): raise ValueError('reference content not rendered')
                b=page.content().encode('utf-8'); p.write_bytes(b)
                out.append({'url':u,'path':p.relative_to(root).as_posix(),'sha256':sha(b),'status':'OK','retrieved_at_utc':now()})
            except Exception as e: out.append({'url':u,'status':'FAILED','error':str(e)[:500]})
        browser.close()
    return out

def rows(b,ext):
    # Native position export only: no inferred geography, dates, products or units.
    if ext=='xls':
        import xlrd
        w=xlrd.open_workbook(file_contents=b,on_demand=True)
        try:
            for i,s in enumerate(w.sheets(),1):
                for j in range(s.nrows):
                    cells=[[k+1,c.ctype,c.value] for k,c in enumerate(s.row(j)) if c.ctype not in (0,6)]
                    if cells: yield i,s.name,j+1,cells
        finally: w.release_resources()
    elif ext=='xlsx':
        import openpyxl
        w=openpyxl.load_workbook(io.BytesIO(b),read_only=True,data_only=True)
        try:
            for i,s in enumerate(w,1):
                for j,row in enumerate(s.iter_rows(),1):
                    cells=[[k+1,c.data_type,c.value] for k,c in enumerate(row) if c.value is not None]
                    if cells: yield i,s.title,j,cells
        finally: w.close()
    elif ext=='xlsb':
        import pyxlsb
        with pyxlsb.open_workbook(io.BytesIO(b)) as w:
            for i,name in enumerate(w.sheets,1):
                with w.get_sheet(i) as s:
                    for row in s.rows():
                        cells=[[c.c+1,'xlsb',c.v] for c in row if c.v is not None]
                        if cells: yield i,name,row[0].r+1,cells
    elif ext=='html':
        s=BeautifulSoup(b,'html.parser')
        for i,t in enumerate(s.select('table'),1):
            for j,tr in enumerate((r for r in t.select('tr') if r.find_parent('table') is t),1):
                cells=[[k+1,'html',c.get_text(' ',strip=False),c.get('rowspan','1'),c.get('colspan','1')] for k,c in enumerate(tr.find_all(['td','th'],recursive=False))]
                if cells: yield i,'table',j,cells
    elif ext=='pdf':
        import fitz
        with fitz.open(stream=b,filetype='pdf') as w:
            for i,p in enumerate(w,1): yield i,'pdf_page_text',1,[[1,'text',p.get_text('text')]]
    else: raise ValueError(ext)

def main():
    p=argparse.ArgumentParser();p.add_argument('--r3',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--audit-only',action='store_true');a=p.parse_args()
    if sha(a.r3.read_bytes())!=PIN: raise ValueError('R3 archive SHA')
    root=a.out.resolve();root.mkdir(parents=True,exist_ok=True); z=zipfile.ZipFile(a.r3)
    m,objects,plan,aliases=audit(z); dump(root/'recovery_plan.json',{'r3_sha256':PIN,'baseline_urls':684,'baseline_objects':681,'aliases':aliases,'candidates':plan})
    print('R3_AUDIT_PASS: 684 URLs / 681 objects; 34 recovery candidates',flush=True)
    if a.audit_only: return 0
    state=root/'new_receipts.json'; old=json.loads(state.read_text(encoding='utf-8')) if state.exists() else {}; result={}; errors=[]
    for u in plan:
        r=old.get(u,{}); h=r.get('sha256'); path=r.get('path')
        if r.get('status')=='OK' and h in objects: result[u]=r
        elif r.get('status')=='OK' and path:
            f=root/path
            if f.resolve().is_relative_to(root) and f.is_file() and sha(f.read_bytes())==h and f.stat().st_size==r['size_bytes']: result[u]=r
    pending=[u for u in plan if u not in result]
    for offset in range(0,len(pending),12):
        batch=pending[offset:offset+12]; bad=0
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            futures={pool.submit(fetch,u,plan[u]):u for u in batch}
            for f in concurrent.futures.as_completed(futures):
                u=futures[f]
                try:
                    b,r=f.result();h=r['sha256']
                    if h in objects: r.update(path=objects[h]['path'],archive='R3')
                    else:
                        path=f'raw/objects/{h}.{r["format"]}'; dest=root/path;dest.parent.mkdir(parents=True,exist_ok=True)
                        if not dest.exists(): dest.write_bytes(b)
                        if sha(dest.read_bytes())!=h: raise ValueError('object readback')
                        r.update(path=path,archive='R4')
                    result[u]=r
                except Exception as e: result[u]=dict(plan[u],status='FAILED',error=str(e)[:500]);bad+=1
                dump(state,result);print('RECOVERY',len(result),'/',len(plan),result[u]['status'],plan[u]['family'],u.rsplit('/',1)[-1],flush=True)
        if bad>=max(2,len(batch)//2): errors.append('recovery circuit breaker');break
    try: ref=refs(root)
    except Exception as e: ref=[{'status':'FAILED','error':str(e)[:500]}]
    new={r['sha256']:r for r in result.values() if r['status']=='OK' and r.get('archive')=='R4'}
    profiles=[]; total=0
    with (root/'native_rows.jsonl').open('w',encoding='utf-8',newline='\n') as out:
        for n,(h,r) in enumerate(sorted({**objects,**new}.items()),1):
            counts=collections.Counter(); positions=0; rec={'sha256':h,'format':r['format']}
            try:
                b=z.read(r['path']) if h in objects else (root/r['path']).read_bytes()
                for i,name,j,cells in rows(b,r['format']):
                    out.write(json.dumps([h,i,name,j,cells],ensure_ascii=False,default=str,allow_nan=False,separators=(',',':'))+'\n');counts[f'{i}:{name}']+=1;positions+=len(cells)
                rec.update(status='OK',rows=sum(counts.values()),positions=positions,sheets=dict(counts))
                total+=positions
            except Exception as e: rec.update(status='FAILED',error=str(e)[:500],partial_positions=positions)
            profiles.append(rec)
            if n%25==0 or n==len(objects)+len(new): print('PROFILE',n,'/',len(objects)+len(new),flush=True)
    dump(root/'profiles.json',profiles)
    summary={'baseline_objects':681,'candidates':len(plan),'new_successful_urls':sum(r['status']=='OK' for r in result.values()),'new_distinct_objects':len(new),'reference_pass':sum(r['status']=='OK' for r in ref),'profile_pass':sum(r['status']=='OK' for r in profiles),'profile_failed':sum(r['status']!='OK' for r in profiles),'native_positions':total}
    dump(root/'manifest.json',{'r3_sha256':PIN,'references':ref,'new_receipts':result,'errors':errors,'summary':summary,'finished_utc':now(),'native_rows_sha256':sha((root/'native_rows.jsonl').read_bytes())})
    z.close();archive=root.parent/(root.name+'_'+dt.datetime.now().strftime('%Y%m%d-%H%M%S')+'_EVIDENCE.zip')
    with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED,compresslevel=3) as out:
        for f in sorted(root.rglob('*')):
            if f.is_file() and f.suffix!='.tmp':out.write(f,f.relative_to(root).as_posix())
    with zipfile.ZipFile(archive) as check:
        if check.testzip() is not None: raise ValueError('R4 CRC')
    passed=summary['new_successful_urls']==len(plan) and summary['reference_pass']==3 and not summary['profile_failed'] and not errors
    print(json.dumps(summary),flush=True);print('EVIDENCE:',archive,flush=True);print('R4_PASS' if passed else 'R4_PARTIAL',flush=True);return 0 if passed else 2
if __name__=='__main__': sys.exit(main())
