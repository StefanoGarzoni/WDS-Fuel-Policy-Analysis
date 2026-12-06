#!/usr/bin/env python3
"""Cat4 local-only integration transfer and compact residual document review."""
import argparse, datetime as dt, hashlib, io, json, os, re, shutil, subprocess, tempfile, zipfile
from pathlib import Path, PurePosixPath

DOC_ZIP='WDS_CAT4_DOC_OIL_20261206-204049-167990_EVIDENCE.zip'
DOC_SHA='74424933079e308d61e48d1ba63fee017aaa68d97e1544d86a534b7ee75f3c67'
EVIDENCE={
 'WDS_CAT4_S05_20261206-104802_EVIDENCE.zip':'87396f19c25b0e3ede50aaa06e0fb483adc7b96c4656e7e1ef95be1862ca8cda',
 'WDS_CAT4_NATIVE_BATCHED_20261206-152137-684660_EVIDENCE.zip':'08792e9aaebbaaf597777f2566f3e44ce69694cfc1ebe55ee8b4b29f5519a41d',
 'WDS_CAT4_REMAINING_20261206-184204-115168_EVIDENCE.zip':'ab62f1397716f1766fc41e8e89506cdf63224dbd8b21f07bfa12481d09511ddc',
 DOC_ZIP:DOC_SHA,
}
GIB=1024**3
BRANCH='work/cat4-mase-consumption-20261203'
EVIDENCE_PREFIX='01-data-collection/socioeconomic-demand/evidence/'
PUBLISH={k:v for k,v in EVIDENCE.items() if not k.startswith('WDS_CAT4_S05_')}

def require(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def encoded(x):return (json.dumps(x,ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode()
def valid_name(n):
 p=PurePosixPath(n);return bool(n) and not p.is_absolute() and '..' not in p.parts and '\\' not in n and ':' not in n and str(p)==n and n!='manifest.json'

class Bundle:
 def __init__(self,path):self.path=path;self.items={}
 def __enter__(self):self.z=zipfile.ZipFile(self.path,'x',zipfile.ZIP_DEFLATED,compresslevel=3);return self
 def add(self,name,data,pin=None):
  require(valid_name(name) and name not in self.items,'duplicate/unsafe member '+name)
  if isinstance(data,Path):
   h=digest(data);size=data.stat().st_size;require(pin is None or h==pin,'input SHA '+name);self.z.write(data,name)
  else:
   h=sha(data);size=len(data);require(pin is None or h==pin,'input SHA '+name);self.z.writestr(name,data)
  self.items[name]={'sha256':h,'bytes':size}
 def __exit__(self,typ,value,tb):
  try:
   if typ is None:self.z.writestr('manifest.json',encoded({'purpose':'LOCAL_REVIEW_OR_TRANSFER_NOT_PUBLICATION','members':self.items}))
  finally:self.z.close()
  if typ is None:self.verified_members=verify_bundle(self.path)

def verify_bundle(path):
 with zipfile.ZipFile(path) as z:
  m=json.loads(z.read('manifest.json'));names=z.namelist();require(len(names)==len(set(names)) and set(names)==set(m['members'])|{'manifest.json'},'ZIP inventory')
  require(z.testzip() is None,'ZIP CRC')
  for n,r in m['members'].items():
   require(valid_name(n) and z.getinfo(n).file_size==r['bytes'],'member size/path')
   with z.open(n) as f:require(hashlib.file_digest(f,'sha256').hexdigest()==r['sha256'],'member SHA '+n)
 return len(m['members'])

def selftest():
 with tempfile.TemporaryDirectory() as d:
  p=Path(d)/'fixture.zip'
  with Bundle(p) as b:
   b.add('raw/a',b'abc',sha(b'abc'))
   for name in ('raw/a','../x','/x','manifest.json'):
    try:b.add(name,b'x')
    except ValueError:pass
    else:raise AssertionError('unsafe member accepted')
   try:b.add('raw/b',b'bad','0'*64)
   except ValueError:pass
   else:raise AssertionError('bad pin accepted')
  require(verify_bundle(p)==1,'fixture readback')
 print('HANDOFF_FIXTURE_PASS',flush=True)

def publish_evidence(repo,downloads,expected,files=PUBLISH,branch=BRANCH):
 def git(*args,env=None):
  return subprocess.check_output(['git','-C',str(repo),*args],stderr=subprocess.STDOUT,env=env).decode().strip()
 ref='refs/heads/'+branch
 require(re.fullmatch(r'[0-9a-f]{40}',expected),'publication parent pin')
 require(git('ls-remote','origin',ref).split()==[expected,ref],'remote branch moved')
 with tempfile.TemporaryDirectory(prefix='cat4-evidence-index-') as tmp:
  env=os.environ.copy();env['GIT_INDEX_FILE']=str(Path(tmp)/'index')
  git('read-tree',expected,env=env);assets={};changes=0
  for n,pin in sorted(files.items()):
   p=downloads/n;require(digest(p)==pin,'publication evidence SHA '+n)
   path=EVIDENCE_PREFIX+n;oid=git('hash-object','--no-filters','-w','--',str(p))
   existing=git('ls-tree',expected,'--',path)
   if existing:require(existing.split()[2]==oid,'publication conflict '+n)
   else:git('update-index','--add','--cacheinfo','100644,'+oid+','+path,env=env);changes+=1
   assets[n]={'sha256':pin,'git_blob':oid,'path':path}
  if changes:
   tree=git('write-tree',env=env);commit=git('commit-tree',tree,'-p',expected,'-m','Cat4: archive verified owner SQL evidence',env=env)
   git('push','origin',commit+':'+ref)
  else:commit=expected
  require(git('ls-remote','origin',ref).split()==[commit,ref],'publication remote verification')
  for n,r in assets.items():require(git('rev-parse',commit+':'+r['path'])==r['git_blob'],'published blob pin '+n)
 return {'status':'PASS','commit':commit,'assets':assets,'new_files':changes}

def review_documents(orig,inventory):
 import fitz
 result=[];seen=set();terms=re.compile(r'\b(traffico|veicol[io]|veicol[io][- ]?km|trasporto stradale|autostrad[ae]|strad[ae]li|percorrenz[ae]|tonnellate[- ]?km|TGM|IMR)\b',re.I)
 for x in inventory:
  if x['status']!='OK' or x['sha256'] in seen or x['disposition']=='QUARANTINE_ANAS_RIGHTS_REVIEW':continue
  if x['kind']!='pdf' and not (x['kind']=='zip' and x['family'].startswith('cnit')):continue
  h=x['sha256'];seen.add(h);record={'sha256':h,'family':x['family'],'selected_before':x['verified_selected'],'kind':x['kind'],'status':'PASS'}
  try:
   b,path=orig.raw(h,'review_only');record['path']=path
   if x['kind']=='zip':
    with zipfile.ZipFile(io.BytesIO(b)) as z:record['members']=[{'name':i.filename,'bytes':i.file_size} for i in z.infolist() if not i.is_dir()]
   else:
    with fitz.open(stream=b,filetype='pdf') as pdf:
     record['pages']=len(pdf);record['candidate_pages']=[];record['rights_markers']=[];record['textless_pages']=0
     for i,page in enumerate(pdf,1):
      text=page.get_text();lines=[' '.join(l.split()) for l in text.splitlines() if l.strip()]
      if not lines:record['textless_pages']+=1
      markers=[l[:200] for l in lines if re.search(r'uso interno|tutti i diritti riservati|riproduzione vietata|copyright|creative commons|licenza',l,re.I)]
      if markers:record['rights_markers'].append({'page':i,'lines':markers[:8]})
      hits=[l[:180] for l in lines if terms.search(l)]
      if hits:record['candidate_pages'].append({'page':i,'matches':len(hits),'headings':hits[:8],'numeric_tokens':len(re.findall(r'\d+(?:[.,]\d+)?',text))})
     if any(re.search(r'uso interno|tutti i diritti riservati|riproduzione vietata',l,re.I) for m in record['rights_markers'] for l in m['lines']):
      record['status']='RIGHTS_REVIEW_ONLY'
      for p in record['candidate_pages']:p.pop('headings',None)
  except Exception as exc:record['status']='ERROR';record['error']=str(exc)
  result.append(record)
 return result

def main(repo,downloads,remaining_cache,euro_cache,publish_head=None):
 import run_cat4_doc_oil_gate as g
 require(shutil.disk_usage(downloads).free>=12*GIB,'12 GiB free required');selftest()
 for n,h in EVIDENCE.items():require(digest(downloads/n)==h,'evidence pin '+n)
 with zipfile.ZipFile(downloads/DOC_ZIP) as z:
  inventory=json.loads(z.read('source_inventory.json'));report=json.loads(z.read('gate_report.json'));require(report['status']=='CAT4_DOC_OIL_OWNER_PASS_REVIEW_PENDING','prior gate');require(len(inventory)==165,'inventory census')
  for r in report['outputs']:require(sha(z.read(r['path']))==r['sha256'],'prior evidence member')
 orig=g.Originals(downloads)
 stamp=dt.datetime.now().strftime('%Y%m%d-%H%M%S-%f');transfer=downloads/('WDS_CAT4_LOCAL_TRANSFER_'+stamp+'.zip');review=downloads/('WDS_CAT4_CLOSURE_REVIEW_'+stamp+'_EVIDENCE.zip')
 try:
  g.native_inventory(repo,orig,remaining_cache,euro_cache)
  e=json.loads(g.blob(repo,g.EURO_QA_BLOB));i=json.loads(g.blob(repo,g.ISTAT_QA_BLOB));selected={x['sha256'] for x in inventory if x['verified_selected']};require(len(selected)==76,'selected raw census');quarantine={x['sha256'] for x in inventory if x['disposition']=='QUARANTINE_ANAS_RIGHTS_REVIEW'};require(len(quarantine)==9 and not selected&quarantine,'quarantine separation')
  for code in g.OIL_PINS:
   r=orig.receipts['macro'][code+':structure'];require(r['status']=='OK','oil structure');selected.add(r['sha256'])
  require(not selected&quarantine,'quarantine separation')
  receipts=[]
  with Bundle(transfer) as b:
   for h in sorted(selected):
    raw,path=orig.raw(h,'local_transfer');b.add('raw/'+h,raw,h);receipts.extend({'archive':label,'receipt_id':rid,'receipt':r,'bundle_member':'raw/'+h} for label,rid,r in orig.by_sha[h])
   for code,(gitpin,old,new,*_) in sorted(g.OIL_PINS.items()):
    raw=g.blob(repo,gitpin);b.add('raw/'+old,raw,old);receipts.append({'archive':'frozen Git','receipt_id':gitpin,'receipt':{'sha256':old,'path':g.OLD_PREFIX+'eurostat_'+code+'_2026-11-22.tsv.gz'},'bundle_member':'raw/'+old})
   b.add('provenance/receipts.json',encoded(receipts));b.add('provenance/quarantine.json',encoded(sorted(quarantine)))
   b.add('qa/eurostat_native_matrix_qa.json',g.blob(repo,g.EURO_QA_BLOB));b.add('qa/istat_native_normalization_qa.json',g.blob(repo,g.ISTAT_QA_BLOB))
   for q in e['flows']:
    n=q['code']+'.jsonl.gz';b.add('native/eurostat/'+n,euro_cache/'eurostat-native-3ff2a8e779a3'/n,q['output_sha256'])
   for q in i['scope_outputs']:
    n=q['scope']+'.jsonl.gz';b.add('native/istat/'+n,remaining_cache/'istat-native-90b269b5695e'/n,q['sha256'])
   for k,(n,pin,count) in g.EXPORTS.items():
    p=next((x for x in sorted(remaining_cache.glob(k+'-*/'+n)) if x.is_file() and digest(x)==pin),None);require(p is not None,'cached export '+k);b.add('selected/'+n,p,pin)
   for n,h in EVIDENCE.items():b.add('evidence/'+n,downloads/n,h)
  transfer_summary={'name':transfer.name,'bytes':transfer.stat().st_size,'sha256':digest(transfer),'members':b.verified_members,'selected_raw_objects':len(selected),'frozen_oil_raw_objects':2,'native_exports':30,'selected_csv_exports':4,'excluded_anas':9,'publication':'NOT_AUTHORIZED_LOCAL_TRANSFER_ONLY'}
  print('LOCAL_TRANSFER_PASS',transfer_summary,flush=True)
  publication={'status':'NOT_REQUESTED'}
  if publish_head:
   try:publication=publish_evidence(repo,downloads,publish_head)
   except Exception as exc:publication={'status':'FAIL','error':str(exc)}
  print('EVIDENCE_PUBLICATION',publication,flush=True)
  docs=review_documents(orig,inventory)
  errors=sum(x['status']=='ERROR' for x in docs)
  status='CAT4_CLOSURE_REVIEW_PASS' if not errors and publication['status']!='FAIL' else 'CAT4_CLOSURE_REVIEW_PARTIAL'
  with Bundle(review) as b:
   b.add('transfer_summary.json',encoded(transfer_summary));b.add('source_inventory.json',encoded(inventory));b.add('document_review.json',encoded(docs));b.add('acquisition_receipts.json',encoded(orig.receipts));b.add('publication.json',encoded(publication));b.add('review_status.json',encoded({'status':status,'documents':len(docs),'errors':errors}))
   b.add('historical_and_oil_owner_evidence.zip',downloads/next(iter(EVIDENCE)),next(iter(EVIDENCE.values())))
  print(status,'\nTRANSFER:',transfer,'\nEVIDENCE:',review,'\nSHA256:',digest(review),flush=True);return 0 if status.endswith('_PASS') else 2
 finally:orig.close()

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--self-test',action='store_true');p.add_argument('--publish-head')
 for n in ('repo','downloads','remaining-cache','euro-cache'):p.add_argument('--'+n,type=Path)
 a=p.parse_args()
 if a.self_test:selftest()
 else:
  require(all(getattr(a,n) is not None for n in ('repo','downloads','remaining_cache','euro_cache')),'required arguments');raise SystemExit(main(a.repo,a.downloads,a.remaining_cache,a.euro_cache,a.publish_head))
