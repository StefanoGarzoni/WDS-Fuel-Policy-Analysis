#!/usr/bin/env python3
"""Acquire ACI fleet source publications; archive original bytes and explicit gaps."""
import argparse, datetime as dt, hashlib, io, json, re, time, unicodedata, zipfile
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit, quote, unquote
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

ROOT='https://aci.gov.it/attivita-e-progetti/studi-e-ricerche/'
INDEXES={'autoritratto':ROOT+'autoritratto/', 'annuario':ROOT+'annuario-statistico/', 'open_data':ROOT+'open-data/', 'opv_notes':'https://opv.aci.it/WEBDMCircolante/noteOPV.html'}
SEEDS=[('autoritratto','fleet','https://aci.gov.it//app/uploads/2026/06/Autoritratto2025_Parco_veicolare.zip'),('autoritratto','fleet','https://aci.gov.it//app/uploads/2025/06/Autoritratto-2024-Parco-Veicolare.zip'),('autoritratto','fleet','https://aci.gov.it//app/uploads/2025/02/Autoritratto2002Parcoveicolare.zip'),('autoritratto','user_fleet','https://aci.gov.it//app/uploads/2026/07/Autoritratto2025_Parco_veicolare_UTILIZZATORE.zip'),('annuario','fleet','https://aci.gov.it//app/uploads/2026/05/Capitolo-3-2026.xlsx'),('annuario','fleet','https://aci.gov.it//app/uploads/2025/02/Capitolo-3_2007.xls'),('open_data','annuario_bundle','https://aci.gov.it//app/uploads/2026/05/Annuario-statistico-2026-OD.zip'),('historical_candidate','historical','https://www.isprambiente.gov.it/files/pubblicazioni/statoambiente/stato_ambiente_45_2013.pdf')]
HOSTS={'aci.gov.it','www.aci.gov.it','aci.it','www.aci.it','opv.aci.it','www.isprambiente.gov.it','isprambiente.gov.it'}
EXTS={'.zip','.rar','.xls','.xlsx','.ods','.pdf','.csv'}
EXPECTED={'autoritratto_fleet':24,'annuario_fleet':20,'open_data_autoritratto_bundle':7,'open_data_annuario_bundle':7}

def sha(b):return hashlib.sha256(b).hexdigest()
def utc():return dt.datetime.now(dt.timezone.utc).isoformat()
def norm(s):return ' '.join(unicodedata.normalize('NFKC',s).lower().split())
def canonical(base,href):
    u=urlsplit(urljoin(base,href))
    if u.scheme!='https' or u.hostname not in HOSTS:return None
    path=quote(re.sub(r'/+','/',u.path),safe="/%:@!$&'()*+,;=-._~")
    return urlunsplit((u.scheme,u.netloc,path,u.query,''))

class Rows(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.section='';self.h=None;self.row=None;self.rows=[];self.links=[]
    def handle_starttag(self,tag,attrs):
        if tag in ('h2','h3','h4','h5'):self.h=[]
        if tag=='tr':self.row={'section':self.section,'text':[],'hrefs':[]}
        if tag=='a':
            href=dict(attrs).get('href')
            if href:
                self.links.append((self.section,href))
                if self.row is not None:self.row['hrefs'].append(href)
    def handle_data(self,d):
        if self.h is not None:self.h.append(d)
        if self.row is not None:self.row['text'].append(d)
    def handle_endtag(self,tag):
        if tag in ('h2','h3','h4','h5') and self.h is not None:
            self.section=' '.join(' '.join(self.h).split());self.h=None
        if tag=='tr' and self.row is not None:
            self.rows.append(self.row);self.row=None

def classify(family,label,section,url):
    name=norm(unquote(urlsplit(url).path.rsplit('/',1)[-1]));t=norm(label);s=norm(section)
    if Path(urlsplit(url).path).suffix.lower() not in EXTS:return None
    if family=='autoritratto':
        if 'consistenza parco veicoli' in t or ('autoritratto' in name and re.search(r'parco.?veicolar',name)):
            return 'user_fleet' if 'utilizzatore' in t+' '+name else 'fleet'
        if 'prime iscrizioni' in t or 'immatricolazioni' in t:return 'first_registrations'
        if 'radiazioni' in t:return 'deregistrations'
        if 'nota metodologica' in t:return 'methodology'
    elif family=='annuario':
        if re.search(r'capitolo\s*3\b',t) or re.search(r'capitolo[-_ ]*3\b',name):return 'fleet' if Path(urlsplit(url).path).suffix.lower()!='.pdf' else 'fleet_notes'
        if re.search(r'capitolo\s*[24]\b',t):return 'flow_support'
        if 'nota informativa' in t or 'note metodologiche' in t:return 'methodology'
    elif family=='open_data':
        if Path(urlsplit(url).path).suffix.lower() not in {'.zip','.rar'}:return None
        if 'autoritratto' in name or 'autoritratto' in s:return 'autoritratto_bundle'
        if 'annuario' in name or 'annuario' in s:return 'annuario_bundle'
    return None

def discover(family,base,data):
    p=Rows();p.feed(data.decode('utf-8-sig',errors='replace'));out=[];seen=set()
    for row in p.rows:
        label=' '.join(' '.join(row['text']).split())
        for href in row['hrefs']:
            url=canonical(base,href)
            if not url:continue
            k=classify(family,label,row['section'],url)
            if k:
                out.append((url,k,label,row['section']));seen.add(url)
    for section,href in p.links:
        url=canonical(base,href)
        if not url or url in seen:continue
        k=classify(family,'',section,url)
        if k:out.append((url,k,'',section));seen.add(url)
    return out

def validate(b,ext):
    if ext in ('.zip','.xlsx','.ods'):
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            if not z.namelist() or z.testzip() is not None:raise ValueError('invalid ZIP CRC or empty archive')
            if ext=='.xlsx' and 'xl/workbook.xml' not in z.namelist():raise ValueError('not XLSX')
            if ext=='.ods' and 'content.xml' not in z.namelist():raise ValueError('not ODS')
            return 'zip_crc_pass',len(z.namelist())
    if ext=='.rar' and b.startswith(b'Rar!\x1a\x07'):return 'rar_magic_only',None
    if ext=='.xls' and b.startswith(bytes.fromhex('D0CF11E0A1B11AE1')):return 'ole_magic_only',None
    if ext=='.pdf' and b.startswith(b'%PDF-') and b'%%EOF' in b[-4096:]:return 'pdf_header_eof',None
    if ext=='.csv' and b and b'\x00' not in b[:4096] and not b.lstrip().lower().startswith((b'<html',b'<!doctype')):return 'csv_text_candidate',None
    raise ValueError('unexpected file signature '+ext)

def self_test():
    b=b'<h2>Autoritratto</h2><table><tr><td>Consistenza parco veicoli</td><td><a href="/app/uploads/fleet.zip">zip</a></td></tr><tr><td>Radiazioni veicoli</td><td><a href="/a.zip">zip</a></td></tr></table>'
    assert [x[1] for x in discover('autoritratto',ROOT,b)]==['fleet','deregistrations']
    assert discover('open_data',ROOT,b'<h2>Annuario Statistico</h2><table><tr><td>2026</td><td><a href="/test.zip">zip</a></td></tr></table>')[0][1]=='annuario_bundle'
    assert classify('annuario','Capitolo 3 - Consistenza parco veicoli','','https://aci.gov.it/a.xlsx')=='fleet'
    assert canonical(ROOT,'https://evil.example/a.zip') is None
    assert canonical(ROOT,'/app//a b.zip')=='https://aci.gov.it/app/a%20b.zip'
    z=io.BytesIO()
    with zipfile.ZipFile(z,'w') as f:f.writestr('sample.csv','a,b\n1,2\n')
    assert validate(z.getvalue(),'.zip')==('zip_crc_pass',1)
    try:validate(b'<html>error</html>','.zip')
    except (ValueError,zipfile.BadZipFile):pass
    else:raise AssertionError('invalid archive accepted')
    print('SELF_TEST_PASS',flush=True)

def get(url):
    for attempt in range(3):
        time.sleep(.35)
        try:
            with urlopen(Request(url,headers={'User-Agent':'WDS academic source acquisition/1.0','Accept':'*/*'}),timeout=75) as r:
                final=r.geturl()
                if urlsplit(final).scheme!='https' or urlsplit(final).hostname not in HOSTS:raise ValueError('unexpected redirect '+final)
                b=r.read()
                if not b:raise ValueError('empty response')
                return b,final,r.headers.get('Last-Modified'),r.headers.get('Content-Type')
        except HTTPError as e:
            if e.code not in (408,429,500,502,503,504) or attempt==2:raise
        except (URLError,TimeoutError):
            if attempt==2:raise
        time.sleep(2**attempt)
    raise RuntimeError('unreachable')

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path);ap.add_argument('--self-test',action='store_true');a=ap.parse_args();self_test()
    if a.self_test:return
    if not a.out:ap.error('--out required')
    root=a.out.resolve();root.mkdir(parents=True,exist_ok=False)
    for sub in ('html','raw','gap-recovery'): (root/sub).mkdir()
    m={'schema':1,'started_utc':utc(),'scope':'ACI fleet publications and supporting registration/deregistration flows; historical candidate separate','indexes':[],'attachments':[],'failures':[],'expected_index_counts':EXPECTED};jobs={}
    def fail(stage,url,e):
        m['failures'].append({'stage':stage,'url':url,'error':str(e)});print('FAILED',stage,url,str(e),flush=True)
    def add(f,k,u,label,section,origin):
        rec=jobs.setdefault(u,{'url':u,'references':[]});ref={'family':f,'kind':k,'label':label,'section':section,'discovered_on':origin}
        if ref not in rec['references']:rec['references'].append(ref)
    for f,u in INDEXES.items():
        try:
            b,final,lm,ct=get(u);h=sha(b);path='html/'+h+'.html';(root/path).write_bytes(b)
            found=discover(f,final,b);m['indexes'].append({'family':f,'url':u,'final_url':final,'sha256':h,'path':path,'bytes':len(b),'retrieved_utc':utc(),'last_modified_http':lm,'content_type':ct,'selected_links':len(found)})
            for url,k,label,section in found:add(f,k,url,label,section,u)
            print('INDEX',f,len(found),flush=True)
        except Exception as e:fail('index',u,e)
    for f,k,u in SEEDS:add(f,k,canonical(ROOT,u),'','', 'verified_reference_url')
    for i,rec in enumerate(sorted(jobs.values(),key=lambda x:x['url']),1):
        u=rec['url']
        try:
            b,final,lm,ct=get(u);ext=Path(urlsplit(u).path).suffix.lower();check,members=validate(b,ext);h=sha(b)
            path=('gap-recovery/' if any(x['family']=='historical_candidate' for x in rec['references']) else 'raw/')+h+ext
            (root/path).write_bytes(b);rec.update(path=path,sha256=h,bytes=len(b),final_url=final,retrieved_utc=utc(),last_modified_http=lm,content_type=ct,validation=check,archive_members=members)
            print('FILE',f'{i}/{len(jobs)}',len(b),h[:12],unquote(urlsplit(u).path.rsplit('/',1)[-1]),flush=True)
        except Exception as e:fail('attachment',u,e)
        m['attachments'].append(rec)
    counts={}
    for rec in m['attachments']:
        if 'sha256' not in rec:continue
        for key in {x['family']+'_'+x['kind'] for x in rec['references']}:counts[key]=counts.get(key,0)+1
    m['finished_utc']=utc();m['summary']={'indexes_ok':len(m['indexes']),'attachment_urls':len(jobs),'downloaded_urls':sum('sha256' in x for x in m['attachments']),'unique_sha256':len({x['sha256'] for x in m['attachments'] if 'sha256' in x}),'counts_by_family_kind':counts,'below_discovery_baseline':{k:{'actual':counts.get(k,0),'baseline':v} for k,v in EXPECTED.items() if counts.get(k,0)<v},'failures':len(m['failures'])}
    (root/'manifest.json').write_text(json.dumps(m,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    bundle=root.with_suffix('.zip')
    with zipfile.ZipFile(bundle,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=3,allowZip64=True) as z:
        for p in sorted(root.rglob('*')):
            if p.is_file():z.write(p,p.relative_to(root))
    with zipfile.ZipFile(bundle) as z:
        if z.testzip() is not None:raise ValueError('bundle CRC failed')
    with bundle.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    print('ACI_ACQUISITION_RESULT',json.dumps(m['summary']),flush=True);print('ZIP',bundle,flush=True);print('SHA256',digest,flush=True)
    print('ACQUISITION_COMPLETE_WITH_LIMITS' if m['failures'] or m['summary']['below_discovery_baseline'] else 'ACQUISITION_RUN_COMPLETE',flush=True)
if __name__=='__main__':main()
