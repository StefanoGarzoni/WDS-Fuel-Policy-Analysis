#!/usr/bin/env python3
"""Bounded MIMIT source refresh; run one final baseline SQL regression only if no new source bytes."""
import argparse, csv, datetime as dt, hashlib, json, re, subprocess, sys, time, urllib.error, urllib.parse, urllib.request, zipfile
from html.parser import HTMLParser
from pathlib import Path

HOST = 'osservaprezzi.mise.gov.it'
INDEX = 'https://' + HOST + '/garante-per-la-sorveglianza-dei-prezzi/monitoraggi-2/carburanti/approfondimenti-mensili-ricarica-elettrica-per-autovetture'
FOLDER = '/documenti/Monitoraggi/approfondimenti_ricarica_elettrica_per_autovetture_mensili/'
EXTS = ('.pdf', '.csv', '.xlsx', '.xls', '.ods', '.zip', '.pptx', '.ppt')
MONTH_NAMES = dict(zip('gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre'.split(), range(1,13)))
LIMIT = 30 * 1024 * 1024

def require(ok, msg):
    if not ok: raise ValueError(msg)

def sha(b): return hashlib.sha256(b).hexdigest()
def digest(p): return sha(p.read_bytes())
def utc(): return dt.datetime.now(dt.timezone.utc).isoformat()
def dump(p, x): p.write_bytes((json.dumps(x, ensure_ascii=False, sort_keys=True, indent=2)+'\n').encode())
def allowed(u):
    p = urllib.parse.urlsplit(u)
    return p.scheme == 'https' and p.hostname == HOST and not p.username and not p.password and p.port in (None,443)

class Links(HTMLParser):
    def __init__(self): super().__init__(convert_charrefs=True); self.links=[]; self.item=None
    def handle_starttag(self, tag, attrs):
        if tag=='a': self.item=[dict(attrs).get('href',''),[]]
    def handle_data(self, data):
        if self.item is not None: self.item[1].append(data)
    def handle_endtag(self, tag):
        if tag=='a' and self.item is not None:
            self.links.append((self.item[0],' '.join(' '.join(self.item[1]).split()))); self.item=None

def month_of(url,label):
    m=re.search(r'(?<!\d)(20\d{2})(0[1-9]|1[0-2])(?!\d)',urllib.parse.unquote(url))
    if m: return ''.join(m.groups())
    for name,n in MONTH_NAMES.items():
        m=re.search(r'\b'+name+r'\s+(20\d{2})\b',label.lower())
        if m: return f'{m[1]}{n:02d}'
    return None

def index_links(data,base=INDEX):
    p=Links();p.feed(data.decode('utf-8',errors='replace'));out=[]
    for u,label in p.links:
        if not u:continue
        url=urllib.parse.urldefrag(urllib.parse.urljoin(base,u))[0]
        if not allowed(url):continue
        path=urllib.parse.unquote(urllib.parse.urlsplit(url).path).lower()
        if path.endswith(EXTS) and ('analisi_colonnine' in path or 'ricarica_elettrica_per_autovetture' in path or 'ricarica elettrica' in label.lower()):out.append((url,label,month_of(url,label)))
    return list(dict.fromkeys(out))

def plan(links,meta):
    known_urls={r['original_url'] for r in meta if r['acquisition_kind']=='official_live'}
    known_months={r['report_month'] for r in meta}; jobs={}
    def add(u,m,why):
        require(allowed(u),'source host');jobs.setdefault(u,{'url':u,'month_hint':m,'reason':why})
    for u,label,m in links:
        if u not in known_urls:add(u,m,'fresh indexed original or alternate asset')
    for r in meta:
        if r['acquisition_kind']=='archived_capture_identity_unverified':add(r['original_url'],r['report_month'],'verify archived capture against live original')
    # Target only the two full months after the frozen September 2026 cutoff.
    for m in ('202610','202611'):
        if m not in known_months:
            for prefix in ('','/images'):add('https://'+HOST+prefix+FOLDER+'Analisi_Colonnine_'+m+'.pdf',m,'bounded newer-month probe')
    return list(jobs.values())

class Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        require(allowed(newurl),'unexpected redirect host');return super().redirect_request(req,fp,code,msg,headers,newurl)

def fetch(u,fmt):
    require(allowed(u),'unexpected host')
    with urllib.request.build_opener(Redirect()).open(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0 (WDS academic research)','Accept':'*/*'}),timeout=30) as resp:
        final=resp.geturl();require(allowed(final),'unexpected final host');data=resp.read(LIMIT+1)
        info={'final_url':final,'http_status':resp.status,'content_type':resp.headers.get('Content-Type'),'retrieved_utc':utc()}
    require(0<len(data)<=LIMIT,'response length')
    if fmt=='.pdf':require(b'%PDF-' in data[:1024] and b'%%EOF' in data[-4096:],'PDF signature')
    elif fmt in ('.xlsx','.ods','.zip','.pptx'):require(data.startswith(b'PK\x03\x04'),'ZIP signature')
    elif fmt in ('.xls','.ppt'):require(data.startswith(bytes.fromhex('d0cf11e0a1b11ae1')),'OLE signature')
    elif fmt=='.csv':require(b'<html' not in data[:1024].lower() and b'<!doctype html' not in data[:1024].lower(),'CSV signature')
    else:require(b'<html' in data[:65536].lower(),'HTML signature')
    return data,info

def refresh(out, meta, fetcher=fetch, delay=3):
    known={r['source_snapshot_sha256'] for r in meta};records=[];links=[];stopped=False;objects=set();index_ok=False
    def get(job,fmt):
        nonlocal stopped
        rec=dict(job)
        if stopped:rec['status']='not_attempted_after_429';records.append(rec);return None,rec
        try:
            data,info=fetcher(job['url'],fmt);rec.update(info,sha256=sha(data),bytes=len(data),status='retrieved');records.append(rec);return data,rec
        except (OSError,ValueError) as e:
            rec.update(status='failed',error=str(e)[:500],http_status=getattr(e,'code',None),retrieved_utc=utc());records.append(rec);stopped=isinstance(e,urllib.error.HTTPError) and e.code==429;return None,rec
        finally:time.sleep(delay)
    data,rec=get({'url':INDEX,'reason':'fresh official index','month_hint':None},'.html')
    if data is not None:
        (out/'official_index.html').write_bytes(data);rec['path']='official_index.html';links=index_links(data,rec.get('final_url',INDEX));index_ok=bool(links)
    jobs=plan(links,meta);require(len(jobs)<=50,'bounded source plan exceeds 50 URLs; review required')
    found_months=set()
    for job in jobs:
        if job['reason']=='bounded newer-month probe' and job['month_hint'] in found_months:
            records.append({**job,'status':'not_attempted_alternate_already_found'});continue
        ext=Path(urllib.parse.unquote(urllib.parse.urlsplit(job['url']).path)).suffix.lower()
        data,rec=get(job,ext)
        if data is None:continue
        h=rec['sha256']
        if h in known:rec['status']='existing_original_hash';continue
        rec['status']='new_source_bytes';rec['path']='objects/'+h+ext
        target=out/rec['path'];target.parent.mkdir(exist_ok=True);target.write_bytes(data);objects.add(h)
        if ext=='.pdf' and job['month_hint']:found_months.add(job['month_hint'])
    result={'status':'NEW_SOURCE_REVIEW_REQUIRED' if objects else 'NO_NEW_SOURCE_BYTES_ACQUIRED','index_parsed':index_ok,'index_links':[dict(url=u,label=l,month_hint=m) for u,l,m in links],'requests':records,'new_objects':len(objects),'limitations':['Failure or cached index is not proof of no publication; retain 404/access limits.','Date hints require source verification. No inference from PDF metadata.','Earlier probes from 2024-01 and original source inventory retained; no indiscriminate repeat.']}
    dump(out/'source_refresh.json',result);return result

def self_test():
    import tempfile
    p='https://'+HOST+FOLDER
    h=b'%PDF-fixture\n%%EOF'
    meta=[{'original_url':p+'Analisi_Colonnine_202508.pdf','acquisition_kind':'archived_capture_identity_unverified','report_month':'202508','source_snapshot_sha256':sha(h)}]
    html=('<html><a href="'+p+'Analisi_Colonnine_202610.pdf">ottobre 2026</a><a href="https://evil.test/Analisi_Colonnine_202610.pdf">x</a></html>').encode()
    require(len(index_links(html))==1 and not allowed('https://'+HOST+'.evil.test/a'),'host filter')
    def fake(u,f):
        if u==INDEX:return html,{'final_url':u}
        if '202508' in u:return h,{'final_url':u}
        if '202610' in u:return h+b'new',{'final_url':u}
        raise urllib.error.HTTPError(u,429,'rate limited',None,None)
    with tempfile.TemporaryDirectory() as t:
        result=refresh(Path(t),meta,fake,0);status=[r['status'] for r in result['requests']]
        require(result['new_objects']==1 and 'existing_original_hash' in status and 'failed' in status and 'not_attempted_after_429' in status,'refresh fixture')
    print('MIMIT_POST_S09_SELF_TEST_PASS')

def main():
    p=argparse.ArgumentParser();p.add_argument('--self-test',action='store_true');p.add_argument('--out',type=Path);a=p.parse_args()
    if a.self_test:self_test();return
    require(a.out is not None and not a.out.exists(),'fresh out required')
    import fitz,pyodbc
    require(fitz.VersionBind=='1.26.7' and 'ODBC Driver 18 for SQL Server' in pyodbc.drivers(),'pinned environment required')
    ds=Path(__file__).resolve().parents[1];repo=ds.parents[2];contract=ds/'processed/sql_candidate_manifest.json';m=json.loads(contract.read_text(encoding='utf-8'))
    for name,h in m['input_sha256'].items():require(digest(ds/'raw'/name)==h,'archive hash '+name)
    for name,h in m['exports'].items():require(digest(ds/'processed'/name)==h,'export hash '+name)
    a.out.mkdir(parents=True,exist_ok=False)
    with (ds/'processed/mimit_report_metadata.csv').open(encoding='utf-8',newline='') as f:meta=list(csv.DictReader(f))
    require(len(meta)==14,'baseline census');res=refresh(a.out,meta)
    if res['new_objects']==0:
        replay=a.out/'replay';subprocess.run([sys.executable,str(ds/'normalize_mimit.py'),'--inputs',str(ds/'raw'),'--output',str(replay)],check=True)
        proof={name:digest(replay/name) for name in m['exports']};require(proof==m['exports'],'canonical replay hash mismatch')
        dump(a.out/'replay_evidence.json',dict(exports=proof,exact=True,pymupdf=fitz.VersionBind))
        subprocess.run([sys.executable,str(ds/'run_mimit_sql_local.py'),'--data',str(replay),'--contract',str(contract),'--repo',str(repo),'--ddl',str(repo/'01-data-collection/database/schema/044_mimit_charging.sql'),'--evidence',str(a.out/'sql_integration_evidence.json')],check=True)
        final='MIMIT_POST_S09_BASELINE_SQL_PASS'
    else:final='MIMIT_POST_S09_NEW_SOURCE_REVIEW_REQUIRED'
    dest=a.out.parent/(a.out.name+'_EVIDENCE.zip')
    with zipfile.ZipFile(dest,'x',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(a.out.rglob('*')):
            if f.is_file() and 'replay' not in f.relative_to(a.out).parts:z.write(f,f.relative_to(a.out).as_posix())
    with zipfile.ZipFile(dest) as z:require(z.testzip() is None,'ZIP CRC')
    print(final,'new_objects=',res['new_objects'],'index_parsed=',res['index_parsed'],'requests=',len(res['requests']),flush=True);print('EVIDENCE',dest,digest(dest),flush=True)

if __name__=='__main__':main()
