#!/usr/bin/env python3
"""Acquire original gap-recovery candidates; no extraction, paid access, or Actions.
Run from repo root. Output is independent of the certified November 24 archive.
"""
import argparse, concurrent.futures, datetime as dt, hashlib, html.parser, json, re, tempfile, urllib.parse, urllib.request, zipfile
from pathlib import Path
from collections import Counter

PIN='ce236d714fa0d67cfba20f9ceb2441bced85a74dade049cc093a8ec0056fbc9d'
HOSTS={'osservaprezzi.mise.gov.it','garanteprezzi.mise.gov.it','www.figisc.it','figisc.it','www.opec.org','opec.org','www.iea.org','iea.org','iea.blob.core.windows.net','archive.org','web.archive.org'}
FIGISC='https://www.figisc.it'
EXTRAS={
 'figisc_monthly_2000_2024':('2024/06/23/andamento-greggio-raffinati-e-prezzi-italia-mase-dati-mensili-2000-2024/','2024/06/GREGGIO_RAFFINATI_PREZZI-ITALIA_MENSILI_2000_2024.pdf','38684'),
 'figisc_annual_1996_2022':('2023/01/08/quotazioni-e-prezzi-italia-ministero-medie-annuali-1996-2022/','2023/01/NEWSLETTER_PREZZI_009_2023_MEDIE_ANNUE_1996_2022.pdf','36338'),
 'figisc_annual_1997_2025':('2026/01/11/prezzi-medi-italia-del-mase-annualita-dal-1997-al-2025/','2026/01/NEWSLETTER_PREZZI_015_2026_PREZZI_1997_2025.pdf','43129'),
 'figisc_network_margin_2015_2025':('2026/01/11/statistiche-margini-lordi-di-rete-gennaio-dicembre-2025-storico-2015-2025/','2026/01/NEWSLETTER_PREZZI_016_2025_MARGINI_GEN_DIC_2025.pdf',None),
 'figisc_annual_1997_2024':('2025/01/08/prezzi-medi-italia-del-mase-annualita-dal-1997-al-2024/','2025/01/NEWSLETTER_PREZZI_015_2025_PREZZI_1997_2024.pdf',None),
 'figisc_network_margin_2015_2024':('2024/04/07/margini-lordi-e-netti-di-distribuzione-in-rete-gennaio-marzo-2024/',None,None),
 'figisc_network_margin_2025_june':('2025/07/04/margini-industriali-lordi-rete-medie-annue-2015-2025-e-mensili-2025/',None,None),
}
MONTHS='january february march april may june july august september october november december'.split()
sha=lambda b:hashlib.sha256(b).hexdigest()
now=lambda:dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')
def allowed(u):
 p=urllib.parse.urlsplit(u);return p.scheme=='https' and p.hostname in HOSTS and not p.username and not p.password and p.port in (None,443)
class Redirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,req,fp,code,msg,headers,newurl):
  if not allowed(newurl):raise ValueError('redirect outside allowlist: '+newurl)
  return super().redirect_request(req,fp,code,msg,headers,newurl)
class Links(html.parser.HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.links=[];self.href=None;self.parts=[]
 def handle_starttag(self,tag,attrs):
  if tag=='a':self.href=dict(attrs).get('href');self.parts=[]
 def handle_data(self,data):
  if self.href:self.parts.append(data)
 def handle_endtag(self,tag):
  if tag=='a' and self.href:self.links.append((self.href,' '.join(''.join(self.parts).split())));self.href=None

def links(b,base):
 p=Links();p.feed(b.decode('utf-8',errors='replace'));return [(urllib.parse.urljoin(base,u),label) for u,label in p.links]
def valid(b,kind):
 if kind=='pdf':return b.startswith(b'%PDF-') and b'%%EOF' in b[-8192:]
 if kind=='html':return b'<html' in b[:65536].lower() or b'<!doctype html' in b[:65536].lower()
 if kind=='json':json.loads(b);return True
 return False

def fetch(u,kind):
 if not allowed(u):raise ValueError('URL outside allowlist: '+u)
 req=urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0 WDS academic research','Accept':'*/*','Accept-Encoding':'identity'})
 with urllib.request.build_opener(Redirect()).open(req,timeout=25) as r:
  if not allowed(r.geturl()):raise ValueError('unexpected final URL')
  limit=150*1024**2;b=r.read(limit+1)
  if len(b)>limit:raise ValueError('150 MiB per-document limit')
  size=r.headers.get('Content-Length')
  if size and int(size)!=len(b):raise ValueError('incomplete HTTP body')
  if not valid(b,kind):raise ValueError('unexpected body; expected '+kind)
  return b,dict(final_url=r.geturl(),http_status=r.status,content_type=r.headers.get('Content-Type'),last_modified=r.headers.get('Last-Modified'))

def candidates_mimit(u):
 path=urllib.parse.urlsplit(u).path
 return list(dict.fromkeys([u,'https://garanteprezzi.mise.gov.it'+path,'https://osservaprezzi.mise.gov.it/images'+path,'https://garanteprezzi.mise.gov.it/images'+path]))
def wayback_url(u,ts):
 if not re.fullmatch(r'\d{14}',ts):raise ValueError('invalid archive timestamp')
 return 'https://web.archive.org/web/'+ts+'id_/'+u

def task(root,job,archive_lookup=True):
 ident,kind,urls=job; attempts=[];records=[]
 def save(u,k):
  a={'requested_url':u,'kind':k,'retrieved_at_utc':now()}
  try:
   b,meta=fetch(u,k);a.update(meta,sha256=sha(b),size_bytes=len(b),status='OK');p=Path('raw')/ident/(sha(b)+'.'+k);d=root/p;d.parent.mkdir(parents=True,exist_ok=True);d.write_bytes(b);a['relative_path']=p.as_posix();records.append(dict(a));attempts.append(a);return b,meta['final_url']
  except Exception as e:a.update(status='FAIL',error=str(e),http_status=getattr(e,'code',None));attempts.append(a);return None
 def first(urls,k):
  for u in dict.fromkeys(urls):
   if save(u,k):return True
  return False
 def archived(u):
  query='https://archive.org/wayback/available?'+urllib.parse.urlencode({'url':u})
  got=save(query,'json')
  if not got:return False
  x=json.loads(got[0]).get('archived_snapshots',{}).get('closest',{})
  if x.get('available') and x.get('status')=='200' and x.get('timestamp'):return bool(save(wayback_url(u,x['timestamp']),'pdf'))
  return False
 if kind=='figisc':
  article,direct,plugin=urls;got=save(article,'html');pdfs=[]
  if got:
   for u,label in links(*got):
    if allowed(u) and (urllib.parse.urlsplit(u).path.lower().endswith('.pdf') or '/download-attachments/' in u):pdfs.append(u)
  if direct:pdfs.append(direct)
  if plugin:pdfs.append(plugin)
  # Every distinct advertised attachment is a candidate, not a guessed observation.
  for u in dict.fromkeys(pdfs):save(u,'pdf')
  if archive_lookup and not any(r['kind']=='pdf' for r in records):
   for u in dict.fromkeys(pdfs):
    if archived(u):break
 elif kind=='iea':
  got=save(urls[0],'html')
  if got:
   pdfs=[u for u,label in links(*got) if allowed(u) and ('download pdf' in label.casefold() or re.search(r'/OMR_\d{4}\.pdf$',u,re.I))]
   first(pdfs,'pdf')
 elif kind=='pdf':
  success=first(urls,'pdf')
  if not success and archive_lookup and ident.startswith('mimit_'):
   for u in urls[:2]:
    if archived(u):break
 return dict(id=ident,kind=kind,files=records,attempts=attempts,pdf_acquired=any(r['kind']=='pdf' for r in records))

def jobs(archive,historical):
 if sha(archive.read_bytes())!=PIN:raise ValueError('certified source archive SHA mismatch')
 with zipfile.ZipFile(archive) as z:j=json.loads(z.read('manifest.json'))
 missing=[r for r in j['errors'] if r['family']=='mimit_monthly' and r.get('kind')=='pdf']
 if len(missing)!=24:raise ValueError('unexpected missing MIMIT inventory')
 out=[('mimit_'+str(i+1).zfill(2)+'_'+sha(r['url'].encode())[:8],'pdf',candidates_mimit(r['url'])) for i,r in enumerate(missing)]
 for k,(article,pdf,plugin) in EXTRAS.items():out.append((k,'figisc',[FIGISC+'/blog/'+article,FIGISC+'/wp-content/uploads/'+pdf if pdf else None,FIGISC+'/wp-content/plugins/download-attachments/includes/download.php?id='+plugin if plugin else None]))
 if historical:
  for y in range(1990,2012):out.append((f'iea_{y}','iea',[f'https://www.iea.org/reports/oil-market-report-{y}-archives']))
  for y in range(2003,2012):
   for n,m in enumerate(MONTHS,1):out.append((f'opec_{y}_{n:02}','pdf',[f'https://www.opec.org/assets/assetdb/momr-{m}-{y}.pdf',f'https://www.opec.org/opec_web/static_files_project/media/downloads/publications/MR{n:02}{y}.pdf',f'https://www.opec.org/opec_web/static_files_project/media/downloads/publications/MOMR_{n:02}{y}.pdf']))
 return out

def selftest():
 u='https://osservaprezzi.mise.gov.it/documenti/x.pdf';assert len(candidates_mimit(u))==4 and candidates_mimit(u)[1]=='https://garanteprezzi.mise.gov.it/documenti/x.pdf'
 assert valid(b'%PDF-1.7\n%%EOF','pdf') and not valid(b'<html>error</html>','pdf')
 assert allowed(wayback_url(u,'20250101000000')) and not allowed('https://example.org/x')
 assert links(b'<a href="/x.pdf">Download PDF</a>','https://www.iea.org/y')==[('https://www.iea.org/x.pdf','Download PDF')]
 print('4/4 offline contract checks PASS')
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--archive',type=Path,default=Path.home()/'WDS_CIF_MED_SOURCE_HANDOFF.zip');p.add_argument('--out',type=Path,default=Path.home()/'WDS_CIF_MED_GAP_RECOVERY.zip');p.add_argument('--historical',action='store_true');p.add_argument('--no-wayback',action='store_true');p.add_argument('--self-test',action='store_true');a=p.parse_args()
 if a.self_test:selftest();return
 if a.out.exists():p.error('output exists; preserve it and choose another --out')
 work=jobs(a.archive,a.historical);a.out.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='wds_gap_',dir=a.out.parent) as tmp:
  root=Path(tmp);results=[]
  with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
   fut={ex.submit(task,root,j,not a.no_wayback):j[0] for j in work}
   for f in concurrent.futures.as_completed(fut):
    r=f.result();results.append(r);print(f"[{len(results)}/{len(work)}] {r['id']}: PDF={'OK' if r['pdf_acquired'] else 'MISSING'}; {len(r['attempts'])} attempts",flush=True)
  results.sort(key=lambda r:r['id']);manifest={'status':'GAP_RECOVERY_CANDIDATES_NOT_CERTIFIED','created_at_utc':now(),'base_archive_sha256':PIN,'historical_candidates':a.historical,'wayback_enabled':not a.no_wayback,'jobs':results,'summary':dict(Counter('pdf_acquired' if r['pdf_acquired'] else 'pdf_missing' for r in results))}
  (root/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8');files=sorted(p for p in root.rglob('*') if p.is_file());(root/'SHA256SUMS.txt').write_text(''.join(f'{sha(p.read_bytes())}  {p.relative_to(root).as_posix()}\n' for p in files),encoding='utf8')
  partial=a.out.with_suffix('.zip.partial')
  try:
   with zipfile.ZipFile(partial,'w',zipfile.ZIP_DEFLATED,allowZip64=True) as z:
    for f in sorted(root.rglob('*')):
     if f.is_file():z.write(f,f.relative_to(root).as_posix())
   with zipfile.ZipFile(partial) as z:
    if z.testzip():raise ValueError('ZIP CRC failure')
   partial.replace(a.out)
  finally:partial.unlink(missing_ok=True)
  print('GAP_RECOVERY_RESULT '+json.dumps(manifest['summary'])+' '+str(a.out),flush=True)
if __name__=='__main__':main()
