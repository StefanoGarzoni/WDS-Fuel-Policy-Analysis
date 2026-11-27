#!/usr/bin/env python3
"""Fetch the two identified official historical comparison PDFs; no interpolation."""
import argparse, datetime as dt, hashlib, json, zipfile
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlsplit
JOBS=[
 ('istat_tax_paid_1926_1984.pdf','https://www.istat.it/it/files/2011/03/sommariostatistichestoriche1926-1985_pp201-300.pdf'),
 ('mit_cnit_2004.pdf','https://www.mit.gov.it/nfsmitgov/files/media/pubblicazioni/2018-08/CNIT___Conto_nazionale_Infrastrutture_e_Anno_2004_intero.pdf')]
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 root=a.out.resolve();root.mkdir(parents=True,exist_ok=False)
 m={'scope':'historical comparison sources, not equivalent PRA stock by assumption','attachments':[],'failures':[]}
 for name,url in JOBS:
  rec={'name':name,'url':url}
  try:
   with urlopen(Request(url,headers={'User-Agent':'WDS academic research/1.0'}),timeout=120) as r:
    final=r.geturl();u=urlsplit(final)
    if u.scheme!='https' or u.hostname not in ('www.istat.it','istat.it','www.mit.gov.it','mit.gov.it'):raise ValueError('unexpected redirect '+final)
    b=r.read()
   if not b.startswith(b'%PDF-') or b'%%EOF' not in b[-4096:]:raise ValueError('not complete PDF')
   (root/name).write_bytes(b);rec.update(path=name,final_url=final,bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),retrieved_utc=dt.datetime.now(dt.timezone.utc).isoformat())
   print('FILE',name,len(b),rec['sha256'],flush=True)
  except Exception as e:
   rec['error']=str(e);m['failures'].append(rec.copy());print('FAILED',name,str(e),flush=True)
  m['attachments'].append(rec)
 m['summary']={'requested':len(JOBS),'downloaded':sum('sha256' in r for r in m['attachments']),'failures':len(m['failures'])}
 (root/'manifest.json').write_text(json.dumps(m,indent=2)+'\n',encoding='utf8')
 bundle=root.with_suffix('.zip')
 with zipfile.ZipFile(bundle,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
  for f in sorted(root.iterdir()):z.write(f,f.name)
 with zipfile.ZipFile(bundle) as z:
  if z.testzip() is not None:raise ValueError('ZIP CRC')
 with bundle.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
 print('ACI_EARLY_COMPARISON',json.dumps(m['summary']));print('ZIP',bundle);print('SHA256',digest)
if __name__=='__main__':main()
