#!/usr/bin/env python3
"""Fetch only identified historical/rights originals and an offline XLS reader wheel."""
import argparse, datetime as dt, hashlib, json, time, zipfile
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlsplit
JOBS=[
 ('historical','Serie_Storica_Veicoli_1921-2011.xls','https://www.aci.it/fileadmin/documenti/studi_e_ricerche/dati_statistiche/Serie_Storica_Veicoli_1921-2011.xls'),
 ('historical','Ulteriori_pubblicazioni_di_settore_2007.pdf','https://aci.gov.it/app/uploads/2025/02/Ulteriori_pubblicazioni_di_settore_2007.pdf'),
 ('license','autoritratto_metadata.pdf','https://trasparenza.aci.it/media/vco/file_archive/altri_contenuti/autoritratto.pdf'),
 ('tooling','xlrd-2.0.2-py2.py3-none-any.whl','https://files.pythonhosted.org/packages/1a/62/c8d562e7766786ba6587d09c5a8ba9f718ed3fa8af7f4553e8f91c36f302/xlrd-2.0.2-py2.py3-none-any.whl')]
HOSTS={'aci.it','www.aci.it','aci.gov.it','www.aci.gov.it','trasparenza.aci.it','files.pythonhosted.org'}
WHEEL_SHA='ea762c3d29f4cca48d82df517b6d89fbce4db3107f9d78713e48cd321d5c9aa9'
OLE=bytes.fromhex('D0CF11E0A1B11AE1')
def sha(b):return hashlib.sha256(b).hexdigest()
def validate(name,b):
 if name.endswith('.xls') and not b.startswith(OLE):raise ValueError('not OLE XLS')
 if name.endswith('.pdf') and (not b.startswith(b'%PDF-') or b'%%EOF' not in b[-4096:]):raise ValueError('not complete PDF')
 if name.endswith('.whl') and sha(b)!=WHEEL_SHA:raise ValueError('wheel hash mismatch')
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path);p.add_argument('--self-test',action='store_true');a=p.parse_args()
 validate('test.xls',OLE+b'fixture');validate('test.pdf',b'%PDF-1.4\n%%EOF')
 for n in ('test.xls','test.pdf','test.whl'):
  try:validate(n,b'<html>error</html>')
  except ValueError:pass
  else:raise AssertionError('invalid content accepted')
 print('SELF_TEST_PASS',flush=True)
 if a.self_test:return
 if not a.out:p.error('--out required')
 root=a.out.resolve();root.mkdir(parents=True,exist_ok=False);m={'source_scope':'historical ACI original candidates and rights evidence; wheel is tooling, not data','attachments':[],'failures':[]}
 for family,name,url in JOBS:
  rec={'family':family,'url':url,'name':name};last=None
  for i in range(3):
   try:
    time.sleep(.5)
    with urlopen(Request(url,headers={'User-Agent':'WDS academic source acquisition/1.0'}),timeout=60) as r:
     final=r.geturl();u=urlsplit(final)
     if u.scheme!='https' or u.hostname not in HOSTS:raise ValueError('unexpected redirect '+final)
     b=r.read();lm=r.headers.get('Last-Modified')
    validate(name,b);path=family+'/'+name;f=root/path;f.parent.mkdir(exist_ok=True);f.write_bytes(b)
    rec.update(path=path,final_url=final,bytes=len(b),sha256=sha(b),last_modified_http=lm,retrieved_utc=dt.datetime.now(dt.timezone.utc).isoformat());print('FILE',family,name,len(b),rec['sha256'],flush=True);break
   except Exception as e:last=str(e);time.sleep(i)
  if 'sha256' not in rec:rec['error']=last;m['failures'].append(rec.copy());print('FAILED',name,last,flush=True)
  m['attachments'].append(rec)
 m['summary']={'requested':len(JOBS),'downloaded':sum('sha256' in r for r in m['attachments']),'failures':len(m['failures'])}
 (root/'manifest.json').write_text(json.dumps(m,indent=2)+'\n',encoding='utf8');bundle=root.with_suffix('.zip')
 with zipfile.ZipFile(bundle,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
  for f in sorted(root.rglob('*')):
   if f.is_file():z.write(f,f.relative_to(root))
 with zipfile.ZipFile(bundle) as z:
  if z.testzip() is not None:raise ValueError('CRC failure')
 with bundle.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
 print('ACI_HISTORICAL_RECOVERY',json.dumps(m['summary']),flush=True);print('ZIP',bundle,flush=True);print('SHA256',digest,flush=True)
if __name__=='__main__':main()
