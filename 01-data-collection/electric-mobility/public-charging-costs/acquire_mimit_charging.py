#!/usr/bin/env python3
"""Download original MIMIT public EV charging survey publications, without editing them."""
import argparse
import concurrent.futures as cf
import datetime as dt
import hashlib
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from html.parser import HTMLParser
from pathlib import Path

HOST = 'https://osservaprezzi.mise.gov.it'
INDEX = HOST + '/garante-per-la-sorveglianza-dei-prezzi/monitoraggi-2/carburanti/approfondimenti-mensili-ricarica-elettrica-per-autovetture'
PARENT = INDEX.rsplit('/', 1)[0]
FOLDER = '/documenti/Monitoraggi/approfondimenti_ricarica_elettrica_per_autovetture_mensili/'
MONTH_RE = re.compile(r'(?<!\d)(20\d{2})(0[1-9]|1[0-2])(?!\d)')
MONTHS = dict(zip('gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre'.split(), range(1,13)))
EXTS = ('.pdf', '.xlsx', '.xls', '.csv', '.ods', '.zip', '.pptx', '.ppt')

class Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True); self.links=[]; self.current=None
    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            self.current=[dict(attrs).get('href',''), []]
    def handle_data(self, data):
        if self.current is not None: self.current[1].append(data)
    def handle_endtag(self, tag):
        if tag=='a' and self.current is not None:
            self.links.append((self.current[0], ' '.join(' '.join(self.current[1]).split())))
            self.current=None

def parse_links(data, base):
    p=Links(); p.feed(data.decode('utf-8',errors='replace'))
    return [(urllib.parse.urljoin(base,u),label) for u,label in p.links if u]

def month_of(url, label=''):
    m=MONTH_RE.search(urllib.parse.unquote(url))
    if m: return ''.join(m.groups())
    for name,number in MONTHS.items():
        m=re.search(r'\b'+name+r'\s+(20\d{2})\b',label.lower())
        if m: return f'{m[1]}{number:02d}'
    return None

def report_links(data, base):
    out=[]
    for url,label in parse_links(data,base):
        path=urllib.parse.unquote(urllib.parse.urlsplit(url).path).lower()
        if urllib.parse.urlsplit(url).hostname != urllib.parse.urlsplit(HOST).hostname: continue
        if path.endswith(EXTS) and ('analisi_colonnine' in path or 'ricarica_elettrica_per_autovetture' in path or 'ricarica elettrica' in label.lower()):
            out.append((url,label,month_of(url,label)))
    return list(dict.fromkeys(out))

def month_range(start, end):
    y,m=map(int,(start[:4],start[4:])); ey,em=map(int,(end[:4],end[4:]))
    while (y,m)<=(ey,em):
        yield f'{y}{m:02d}'; m+=1
        if m==13: y+=1; m=1

def candidates(month):
    name=f'Analisi_Colonnine_{month}.pdf'
    return [HOST+FOLDER+name,HOST+'/images'+FOLDER+name]

def sha(data): return hashlib.sha256(data).hexdigest()
def utc(): return dt.datetime.now(dt.timezone.utc).isoformat()

def valid(data, ext):
    if ext=='.pdf': return data[:1024].find(b'%PDF-')>=0 and b'%%EOF' in data[-4096:]
    if ext in ('.xlsx','.ods','.zip','.pptx'): return data.startswith(b'PK\x03\x04')
    if ext in ('.xls','.ppt'): return data.startswith(bytes.fromhex('d0cf11e0a1b11ae1'))
    if ext=='.csv': return bool(data.strip()) and b'<html' not in data[:1024].lower() and b'<!doctype html' not in data[:1024].lower()
    return bool(data.strip()) and b'<' in data[:4096]

def request(url, ext, timeout):
    attempts=[]
    for i in range(2):
        try:
            req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 (compatible; WDS university research archive)','Accept':'*/*'})
            with urllib.request.urlopen(req,timeout=timeout) as r:
                data=r.read(80*1024*1024+1)
                meta={'http_status':r.status,'final_url':r.geturl(),'content_type':r.headers.get('Content-Type'),'last_modified':r.headers.get('Last-Modified'),'etag':r.headers.get('ETag'),'retrieved_utc':utc()}
                if len(data)>80*1024*1024: raise ValueError('response exceeds 80 MiB safety bound')
                if not valid(data,ext):
                    return None,{**meta,'status':'INVALID_CONTENT','response_bytes':len(data),'response_sha256':sha(data),'attempts':attempts}
                return data,{**meta,'status':'OK','bytes':len(data),'sha256':sha(data),'attempts':attempts}
        except urllib.error.HTTPError as e:
            attempts.append({'http_status':e.code,'error':str(e),'utc':utc()})
            if e.code not in (408,429,500,502,503,504): break
        except (OSError,ValueError) as e:
            attempts.append({'error':str(e),'utc':utc()})
        if i==0: time.sleep(1.5)
    return None,{'status':'FAILED','attempts':attempts,'http_status':attempts[-1].get('http_status')}

def run(out, start, end, timeout):
    out.mkdir(parents=True,exist_ok=False)
    records=[]; discovered=[]
    def fetch(url, kind, label='', month=None):
        ext=Path(urllib.parse.urlsplit(url).path).suffix.lower() if kind=='report' else '.html'
        data,meta=request(url,ext,timeout)
        rec={'url':url,'kind':kind,'label':label,'month_hint':month,**meta}
        if data is not None:
            if kind=='report':
                basename=Path(urllib.parse.unquote(urllib.parse.urlsplit(url).path)).name
                basename=re.sub(r'[^A-Za-z0-9_.-]','_',basename)
                rel=f'raw/{month or "undated"}/{sha(data)[:16]}_{basename}'
            else: rel=f'metadata/{kind}_{sha(data)[:16]}.html'
            dest=out/rel; dest.parent.mkdir(parents=True,exist_ok=True); dest.write_bytes(data); rec['path']=rel
        return data,rec
    index,rec=fetch(INDEX,'archive_index'); records.append(rec)
    print('INDEX',rec['status'],flush=True)
    if index:
        discovered=report_links(index,rec.get('final_url',INDEX))
        for url,label in parse_links(index,rec.get('final_url',INDEX)):
            if 'note legali' in label.lower() and urllib.parse.urlsplit(url).hostname==urllib.parse.urlsplit(HOST).hostname:
                _,r=fetch(url,'legal_notice',label); records.append(r); break
    _,rec=fetch(PARENT,'parent_index'); records.append(rec)
    print('DISCOVERED',len(discovered),flush=True)
    indexed={}; undated=[]
    for u,label,m in discovered:
        if m: indexed.setdefault(m,[]).append((u,label))
        else: undated.append((u,label))
    def month_job(m):
        rr=[]; done=set(); success=False
        for u,label in indexed.get(m,[]):
            if u in done: continue
            done.add(u); _,r=fetch(u,'report',label,m); r['discovery']='archive_link'; rr.append(r)
            if r['status']=='OK' and Path(urllib.parse.urlsplit(u).path).suffix.lower()=='.pdf': success=True
        if not success:
            for u in candidates(m):
                if u in done: continue
                done.add(u); _,r=fetch(u,'report','',m); r['discovery']='filename_probe'; rr.append(r)
                if r['status']=='OK': success=True; break
        return m,rr,success
    months=sorted(set(month_range(start,end))|set(indexed))
    coverage={}
    with cf.ThreadPoolExecutor(max_workers=3) as ex:
        for f in cf.as_completed([ex.submit(month_job,m) for m in months]):
            m,rr,ok=f.result(); records.extend(rr)
            coverage[m]={'pdf_acquired':ok,'archive_links':len(indexed.get(m,[])),'attempted_urls':len(rr)}
            print(m,'OK' if ok else 'NOT_ACQUIRED',[(r['status'],r.get('http_status')) for r in rr],flush=True)
    for u,label in undated:
        _,r=fetch(u,'report',label); r['discovery']='archive_link'; records.append(r)
    records.sort(key=lambda r:(r['kind'],r['month_hint'] or '',r['url']))
    manifest={'source_id':'ELECTRIC_MOBILITY__PUBLIC_CHARGING_COSTS','archive_url':INDEX,'acquired_utc':utc(),'probe_start':start,'probe_end':end,'coverage':dict(sorted(coverage.items())),'discovered_report_links':[{'url':u,'label':l,'month_hint':m} for u,l,m in discovered],'requests':records,'limitations':['Filename probes are not proof that a missing edition was never published.','Month hints need verification against document contents.','Only actual source bytes are stored; aliases with identical content may share a path.','This acquisition does not establish redistribution permission.']}
    (out/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    archive=out.with_suffix('.zip')
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(out.rglob('*')):
            if f.is_file(): z.write(f,f.relative_to(out).as_posix())
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for r in records:
            if r['status']=='OK': assert sha(z.read(r['path']))==r['sha256']
    print('ARCHIVE='+str(archive)); print('SHA256='+sha(archive.read_bytes())); print('PDF_MONTHS='+str(sum(v['pdf_acquired'] for v in coverage.values())))
    print('ORIGINAL_REPORT_HASHES='+str(len({r['sha256'] for r in records if r['kind']=='report' and r['status']=='OK'})))
    print('UNACQUIRED_MONTHS='+','.join(m for m,v in sorted(coverage.items()) if not v['pdf_acquired']))
    print('RETURN_ARCHIVE')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--start',default='202401'); p.add_argument('--end',default=dt.date.today().strftime('%Y%m')); p.add_argument('--timeout',type=int,default=25); p.add_argument('--output-dir',type=Path,default=Path.home()/'Downloads'); a=p.parse_args()
    for v in (a.start,a.end):
        if not re.fullmatch(r'20\d{2}(0[1-9]|1[0-2])',v): p.error('dates must be YYYYMM')
    if a.start>a.end: p.error('start after end')
    stamp=dt.datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    run(a.output_dir/f'WDS_MIMIT_CHARGING_{stamp}',a.start,a.end,a.timeout)
