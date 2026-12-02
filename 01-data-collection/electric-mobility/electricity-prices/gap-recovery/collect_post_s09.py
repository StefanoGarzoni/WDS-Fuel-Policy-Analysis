#!/usr/bin/env python3
"""One bounded official Eurostat price-family acquisition, no SQL or DB writes."""
import argparse, datetime as dt, gzip, hashlib, json, re, time, urllib.error, urllib.parse, urllib.request, zipfile
from html.parser import HTMLParser
from pathlib import Path

HOSTS={'ec.europa.eu','eurostat.ec.europa.eu','circabc.europa.eu'}
API='https://ec.europa.eu/eurostat/api/dissemination/'
META='https://ec.europa.eu/eurostat/cache/metadata/en/nrg_prc_e_sims.htm'
CODES=('nrg_pc_204','nrg_pc_205','nrg_pc_204_c','nrg_pc_205_c','nrg_pc_204_h','nrg_pc_205_h')
PIN='ae6f67aaaeac9351f325baa363b2ea030641ee928a2aad0b9f726629630c0ec3'
LIMIT=32*1024*1024

def require(ok,msg):
    if not ok: raise ValueError(msg)
def sha(b): return hashlib.sha256(b).hexdigest()
def utc(): return dt.datetime.now(dt.timezone.utc).isoformat()
def allowed(u):
    p=urllib.parse.urlsplit(u)
    return p.scheme=='https' and p.hostname in HOSTS and not p.username and not p.password and p.port in (None,443)
class Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        require(allowed(newurl),'unexpected redirect host')
        return super().redirect_request(req,fp,code,msg,headers,newurl)

def fetch(url):
    require(allowed(url),'unexpected host')
    req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 (WDS academic research)','Accept':'*/*','Accept-Encoding':'identity'})
    with urllib.request.build_opener(Redirect()).open(req,timeout=60) as r:
        data=r.read(LIMIT+1);info=dict(final_url=r.geturl(),http_status=r.status,content_type=r.headers.get('Content-Type'),retrieved_utc=utc())
    require(allowed(info['final_url']) and 0<len(data)<=LIMIT,'response length/host')
    return data,info

def tsv(data):
    plain=gzip.decompress(data) if data.startswith(b'\x1f\x8b') else data
    lines=plain.decode('utf-8-sig').splitlines();require(len(lines)>1,'TSV lines')
    header=lines[0].split('\t');require('\\TIME_PERIOD' in header[0] and len(header)>1,'TSV header')
    dims=header[0].split('\\')[0].split(',');periods=[x.strip() for x in header[1:]]
    require(len(periods)==len(set(periods)),'duplicate periods');keys=set();n=0;missing=0
    for line in lines[1:]:
        fields=line.split('\t');key=fields[0];require(len(fields)==len(header) and len(key.split(','))==len(dims) and key not in keys,'TSV shape/duplicate');keys.add(key)
        for cell in fields[1:]:
            v=cell.split();require(v and re.fullmatch(r':|[+-]?\d+(?:\.\d+)?',v[0]),'invalid cell '+repr(cell)[:80]);n+=v[0]!=':';missing+=v[0]==':'
    return dict(dimensions=dims,periods=periods,series=len(keys),numeric=n,missing=missing,uncompressed_sha256=sha(plain)),'.tsv.gz' if data.startswith(b'\x1f\x8b') else '.tsv'

def jsonstat(data):
    j=json.loads(data);require(j.get('class')=='dataset' and j.get('id') and j.get('dimension') and isinstance(j.get('value'),(dict,list)),'JSON-stat dataset')
    return dict(dimensions=j['id'],size=j['size'],updated=j.get('updated')),'.json'

class Links(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.links=[];self.item=None
    def handle_starttag(self,tag,attrs):
        if tag=='a':self.item=[dict(attrs).get('href',''),[]]
    def handle_data(self,data):
        if self.item is not None:self.item[1].append(data)
    def handle_endtag(self,tag):
        if tag=='a' and self.item is not None:
            self.links.append((self.item[0],' '.join(' '.join(self.item[1]).split())));self.item=None

def annex_links(data,base):
    p=Links();p.feed(data.decode('utf-8',errors='replace'));out={}
    for link,label in p.links:
        url=urllib.parse.urldefrag(urllib.parse.urljoin(base,link))[0];s=(urllib.parse.unquote(url)+' '+label).lower()
        if not allowed(url) or not re.search(r'histor|prior to 2007|until 2007|before 2007|pre.2007|nrg_pc_20[45]_h',s):continue
        if not re.search(r'electric|household|domestic|industrial|nrg_prc_e|nrg_pc_20[45]_h',s):continue
        if re.search(r'transmission|distribution|natural gas',s) and not re.search(r'household|domestic|industrial',s):continue
        if re.search(r'\.(?:xls[xmb]?|zip|csv|tsv|pdf|gz)(?:\?|$)',url,re.I) or 'download' in url.lower():out[url]=label
    require(len(out)<=12,'too many annex candidates')
    return list(out.items())

def annex_format(data):
    if data.startswith(b'PK\x03\x04'):
        import io
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            require(len(z.infolist())<=10000,'annex archive member count')
            return '.xlsx' if 'xl/workbook.xml' in z.namelist() else '.zip'
    if data.startswith(bytes.fromhex('d0cf11e0a1b11ae1')):return '.xls'
    if data.startswith(b'%PDF-'):return '.pdf'
    if data.startswith(b'\x1f\x8b'):return '.gz'
    require(b'<html' not in data[:65536].lower() and b'<!doctype html' not in data[:65536].lower() and b'\n' in data,'annex format');return '.txt'

def collect(baseline,out,fetcher=fetch,delay=2):
    base,ext=tsv(baseline);records=[];objects={};stopped=False
    def get(label,url,validator):
        nonlocal stopped
        rec=dict(label=label,url=url);records.append(rec)
        if stopped:rec['status']='not_attempted_after_429';return None,rec
        try:
            data,info=fetcher(url);rec.update(info);profile,ext=validator(data);rec.update(sha256=sha(data),bytes=len(data),profile=profile,status='retrieved')
            if label=='nrg_pc_204' and profile.get('uncompressed_sha256')==base['uncompressed_sha256']:
                rec['status']='same_baseline_payload';return data,rec
            name='objects/'+rec['sha256']+ext;objects[name]=data;rec['path']=name;return data,rec
        except (OSError,ValueError,TypeError,KeyError,EOFError,zipfile.BadZipFile) as e:
            rec.update(status='failed',error=str(e)[:500],http_status=getattr(e,'code',rec.get('http_status')),retrieved_utc=utc());stopped=isinstance(e,urllib.error.HTTPError) and e.code==429;return None,rec
        finally:time.sleep(delay)
    for code in CODES:
        data,rec=get(code,API+'sdmx/2.1/data/'+code+'?format=TSV&compressed=true',tsv)
        if data is None and not stopped and code in CODES[:4]:get(code,API+'statistics/1.0/data/'+code+'?lang=en',jsonstat)
    def html(b):
        require(b'<html' in b[:65536].lower() or b'<!doctype html' in b[:65536].lower(),'metadata HTML');return {},'.html'
    data,rec=get('methodology',META,html)
    links=annex_links(data,rec.get('final_url',META)) if data else []
    for url,label in links:get('historical_annex: '+label,url,lambda b:({},annex_format(b)))
    manifest=dict(scope='acquisition only; no new S09 or SQL',baseline_sha256=sha(baseline),baseline_profile=base,requests=records,annex_candidates=len(links),unique_objects=len(objects),limitations=['Unavailable or unlinked historical sources remain unresolved; no imputation.','TSV and JSON-stat are alternative representations; do not merge as independent observations.','Current data can revise historic cells; preserve vintage and compare exact keys before loading.'])
    with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
        for name,data in sorted(objects.items()):z.writestr(name,data)
        z.writestr('manifest.json',json.dumps(manifest,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
    with zipfile.ZipFile(out) as z:
        require(z.testzip() is None,'ZIP CRC')
        for r in records:
            if r.get('path'):require(sha(z.read(r['path']))==r['sha256'],'object hash')
    return manifest

def self_test():
    import tempfile
    raw=b'freq,geo\\TIME_PERIOD\t2025-S1\t2025-S2\nS,IT\t0.2 p\t: \n';base=gzip.compress(raw,mtime=0);require(tsv(base)[0]['numeric']==1,'fixture')
    url='https://ec.europa.eu/eurostat/historical_household.xlsx';html=('<html><a href="'+url+'">Historical data for household electricity prices prior to 2007</a><a href="https://evil.test/historical.xlsx">Historical household electricity</a></html>').encode();require(len(annex_links(html,META))==1,'annex filter')
    def fake(u):
        info={'final_url':u,'http_status':200}
        if 'nrg_pc_204?' in u:return base,info
        if 'nrg_pc_205?' in u:return gzip.compress(raw.replace(b'0.2',b'0.3'),mtime=0),info
        if 'sdmx/2.1/data/nrg_pc_204_c?' in u:raise urllib.error.HTTPError(u,400,'fixture',None,None)
        if 'statistics/1.0/data/nrg_pc_204_c' in u:return b'{"class":"dataset","id":["geo"],"size":[1],"dimension":{"geo":{}},"value":{"0":1}}',info
        raise urllib.error.HTTPError(u,429,'fixture',None,None)
    with tempfile.TemporaryDirectory() as d:
        m=collect(base,Path(d)/'evidence.zip',fake,0);status=[r['status'] for r in m['requests']];require(status.count('same_baseline_payload')==1 and m['unique_objects']==2 and 'not_attempted_after_429' in status,'fixture batch')
    print('ELECTRICITY_POST_S09_SELF_TEST_PASS')

def main():
    p=argparse.ArgumentParser();p.add_argument('--self-test',action='store_true');p.add_argument('--out',type=Path);a=p.parse_args()
    if a.self_test:self_test();return
    require(a.out is not None and not a.out.exists(),'fresh ZIP required');baseline=(Path(__file__).resolve().parents[1]/'raw/nrg_pc_204_2026-11-26.tsv.gz').read_bytes();require(sha(baseline)==PIN,'baseline pin')
    m=collect(baseline,a.out);print('ELECTRICITY_POST_S09_PACKAGE_PASS',json.dumps(dict(statuses={s:sum(r['status']==s for r in m['requests']) for s in sorted({r['status'] for r in m['requests']})},unique_objects=m['unique_objects'],annex_candidates=m['annex_candidates'],bytes=a.out.stat().st_size,sha256=sha(a.out.read_bytes())),sort_keys=True));print('ZIP:',a.out)
if __name__=='__main__':main()
