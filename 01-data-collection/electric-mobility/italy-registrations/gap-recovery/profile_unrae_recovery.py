#!/usr/bin/env python3
"""UNRAE recovery R3: GitHub-only frozen inputs; page census and review bundle.
No normalization, inferred monthly values, DDL or automatic publication.
"""
import argparse, collections, csv, datetime as dt, hashlib, io, json, re, shutil, subprocess, sys, time, zipfile
from pathlib import Path
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.parse import urlsplit
from urllib.error import HTTPError
import fitz
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from prepare_unrae import source_inventory
REPO='StefanoGarzoni/WDS-Fuel-Policy-Analysis'
REL=Path('01-data-collection/electric-mobility/italy-registrations')
NAMES=['WDS_UNRAE_20261126_153548.zip','WDS_UNRAE_RECOVERY_20261126_160507.zip','WDS_UNRAE_FINAL_RECOVERY_20261126_160957.zip','WDS_UNRAE_LEGACY_20261126_162522.zip']
PINS=['d20d4cb0ffca45762469e94d1a59987786a86c9c564138273e0ae1e2b44ed21f','bfd40abe2be8b8118d98fb11f902680a731cd67e55b4c7791ccb67eacae7820a','3ea06cb934a6eb51250063d4c3fe5643e369c9840611022548388f5d51f57b27','0d4387846b6626b156b13946c4c2a2015ddd6f6e479c2a00bc2e9d47f1c33ca1']
EXPORTS={'unrae_cells.csv':'d2fecd4fa8e7f860606a7c176780b1a3ff061fa1aec2588f3efb7f117c3a90a8','unrae_snapshots.csv':'87448c5a87fea620af12b9d03698f2d42bc39d6dd3c4434e3e76072f7a03355f'}
GAPS={'2010-01','2010-02','2010-06','2010-08','2010-09','2011-01','2011-07','2011-09','2011-11'}
LEADS=[('pocket_q1_2011','https://unrae.it/files/pocket_3mesi_11.pdf'),('pocket_2012','https://www.unrae.it/files/POCKET12MESI2012.pdf')]
PATTERNS={
 'powertrain':r'alimentazion|motorizzazion|elettric|ibrid|plug.in|\bbev\b|\bphev\b',
 'geography':r'provinci|region[ei]|geografic|territorial',
 'vehicle_class':r'autocarr|veicoli commerciali|industriali|autobus|segment|carrozzer',
 'channel':r'noleggio|utilizzator|canal[ei] di vendita|privati|societ[aà]',
 'models':r'modell[io]|top\s*\d+|marche|per marca',
 'emissions':r'emission|co[₂2]|euro\s*[0-6]',
 'stock':r'parco circolante',
 'prices_policy':r'prezz|incentiv|ecobonus|contribut|costo',
 'time':r'per mese|mensil|trimestr|semest|gennaio|febbraio|giugno|luglio|agosto|settembre|novembre'
}
def req(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def fsha(path):
 with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def jbytes(x):return (json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode('utf8')
def stamp():return dt.datetime.now(dt.timezone.utc).isoformat()
def tags(t):return sorted(k for k,v in PATTERNS.items() if re.search(v,t,re.I))
def check_page(page):
 t=page.get_text(sort=True)
 return {'page':page.number+1,'text_chars':len(t),'words':len(page.get_text('words')),'rotation':page.rotation,'width':round(page.rect.width,3),'height':round(page.rect.height,3),'tags':tags(t),'text_state':'native_text_present' if t.strip() else 'no_native_text','text':t}
def selftest():
 req(tags('Immatricolazioni per alimentazione - gennaio 2010')==['powertrain','time'],'tag fixture')
 doc=fitz.open();page=doc.new_page();page.insert_text((72,72),'Autovetture per alimentazione - gennaio 2010')
 b=doc.tobytes();doc.close()
 with fitz.open(stream=b,filetype='pdf') as q:
  result=check_page(q[0]);req(result['page']==1 and 'powertrain' in result['tags'] and result['words']>0,'PDF fixture')
  q.new_page();req(check_page(q[1])['text_state']=='no_native_text','empty page')
 buf=io.BytesIO()
 with zipfile.ZipFile(buf,'w') as z:z.writestr('pdf/'+sha(b)+'.pdf',b)
 with zipfile.ZipFile(buf) as z:req(z.testzip() is None and sha(z.read('pdf/'+sha(b)+'.pdf'))==sha(b),'zip fixture')
 print('UNRAE_R3_SELF_TEST_PASS',flush=True)
def archive_inputs(repo,cache):
 root=repo/REL
 m=json.loads((root/'processed/github_archive_manifest.json').read_text(encoding='utf8'))
 idx={a['name']:a for a in m['artifacts']}
 req(all(idx[n]['sha256']==h for n,h in zip(NAMES,PINS)),'manifest pins')
 req(all(idx[n]['sha256']==h for n,h in EXPORTS.items()),'export pins')
 cache.mkdir(parents=True,exist_ok=False)
 archives=[]
 for n,h in zip(NAMES,PINS):
  a=idx[n];dest=cache/n
  if a['status']=='GIT_STAGED':
   src=repo/a['git_path'];req(src.is_file(),'Git source missing '+n);shutil.copyfile(src,dest)
  elif a['status']=='RELEASE_VERIFIED':
   req(len(a['assets'])==1,'unexpected split release');e=a['assets'][0]
   req(e['sha256']==h and e['bytes']==a['bytes'],'release identity')
   subprocess.run(['gh','release','download',e['tag'],'--repo',REPO,'--pattern',e['name'],'--dir',str(cache)],check=True)
   src=cache/e['name'];req(src.is_file(),'missing downloaded release');src.rename(dest)
  else:raise ValueError('unexpected archive status '+str(a['status']))
  req(dest.stat().st_size==a['bytes'] and fsha(dest)==h,'archive mismatch '+n)
  print('FROZEN_INPUT_PASS',n,dest.stat().st_size,flush=True);archives.append(dest)
 for n,h in EXPORTS.items():
  q=root/'processed'/n
  req(q.stat().st_size==idx[n]['bytes'] and fsha(q)==h,'frozen export mismatch '+n)
 return archives
class Redirect(HTTPRedirectHandler):
 def redirect_request(self,req_,fp,code,msg,headers,newurl):
  req(urlsplit(newurl).scheme=='https' and urlsplit(newurl).hostname in ('unrae.it','www.unrae.it'),'nonofficial redirect')
  return super().redirect_request(req_,fp,code,msg,headers,newurl)
def capture_leads(out,known):
 results=[];opener=build_opener(Redirect());stop=False
 for key,url in LEADS:
  rec={'key':key,'url':url}
  if stop:rec['status']='UNATTEMPTED_AFTER_STOP';results.append(rec);continue
  if url in known:
   rec.update(status='PRIOR_EXACT_URL_PRESENT',prior_sha256=sorted(known[url]));results.append(rec);continue
  time.sleep(5)
  try:
   with opener.open(Request(url,headers={'User-Agent':'WDS academic research/1.0','Accept':'application/pdf'}),timeout=40) as resp:
    final=resp.geturl();req(urlsplit(final).scheme=='https' and urlsplit(final).hostname in ('unrae.it','www.unrae.it'),'nonofficial final')
    b=resp.read(40*1024*1024+1);req(0<len(b)<=40*1024*1024 and b.startswith(b'%PDF-'),'invalid/oversize PDF')
    with fitz.open(stream=b,filetype='pdf') as pdf:pages=len(pdf);req(pages>0 and not pdf.needs_pass,'unreadable PDF')
    h=sha(b);member='new_originals/'+h+'.pdf';(out/member).write_bytes(b)
    rec.update(status='ACQUIRED',final_url=final,retrieved_utc=stamp(),sha256=h,bytes=len(b),pages=pages,path=member,headers=dict(resp.headers.items()))
  except HTTPError as ex:
   rec.update(status='HTTP_ERROR',http_status=ex.code,error=str(ex),retrieved_utc=stamp());stop=ex.code in (403,429)
   if stop:rec['retry_after']=ex.headers.get('Retry-After')
  except Exception as ex:rec.update(status='FAILED',error=str(ex),retrieved_utc=stamp())
  results.append(rec);print('LEAD',key,rec['status'],flush=True)
 return results
def main():
 a=argparse.ArgumentParser();a.add_argument('--repo',type=Path);a.add_argument('--out',type=Path);a.add_argument('--capture-public',action='store_true');a.add_argument('--self-test',action='store_true');q=a.parse_args()
 selftest()
 if q.self_test:return
 req(q.repo is not None and q.out is not None,'repo/out required')
 req(fitz.VersionBind=='1.26.7','PyMuPDF version must be 1.26.7')
 repo=q.repo.resolve();root=repo/REL;out=q.out.resolve();bundle=out.with_suffix('.zip');req(not bundle.exists(),'bundle exists')
 out.mkdir(parents=True,exist_ok=False);(out/'supplementary_pdfs').mkdir();(out/'new_originals').mkdir()
 # Cache is outside review directory, never duplicated into the review ZIP.
 cache=out.with_name(out.name+'_frozen_inputs')
 archives=archive_inputs(repo,cache);pdfs,zs=source_inventory(archives)
 try:
  req(len(pdfs)==221,'frozen PDF census')
  with (root/'processed/unrae_cells.csv').open(encoding='utf8',newline='') as f:rows=list(csv.DictReader(f))
  with (root/'processed/unrae_snapshots.csv').open(encoding='utf8',newline='') as f:meta=list(csv.DictReader(f))
  req(len(rows)==50755 and len(meta)==199,'frozen table census')
  used={r['source_snapshot_sha256'] for r in rows};req(used=={r['snapshot_sha256'] for r in meta},'snapshot coverage')
  selected=collections.Counter((r['source_snapshot_sha256'],int(r['page'])) for r in rows);req(len(selected)==326,'selected pages')
  expected=json.loads((HERE/'supplementary_inventory.json').read_text(encoding='utf8'));prefixes={v:k for k,vs in expected['groups'].items() for v in vs}
  unused=set(pdfs)-used;req(len(unused)==22 and {h[:12] for h in unused}==set(prefixes),'unused inventory mismatch')
  unknown=[r for r in meta if not r['published_date']];req(len(unknown)==22,'unknown dates')
  (out/'unknown_publication_dates.json').write_bytes(jbytes(unknown))
  early=[r for r in rows if r['family'] in ('legacy','indexed') and '2009-01-01'<=r['period_start']<='2012-12-31']
  fields=list(rows[0])
  with (out/'early_original_cells.csv').open('w',encoding='utf8',newline='') as f:
   w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(early)
  exact_gap_rows=[r for r in early if r['period_start'][:7] in GAPS and r['metric']=='monthly_count' and r['cell_state']=='numeric']
  # Do not assume a row is a compatible fuel count merely because it matches a month.
  known=collections.defaultdict(set);docs=[];page_total=unused_pages=0;tag_counts=collections.Counter();textless=0
  with (out/'page_inventory.jsonl').open('w',encoding='utf8',newline='\n') as pf:
   for i,(h,item) in enumerate(sorted(pdfs.items()),1):
    b=item['z'].read(item['member_path']);req(sha(b)==h,'PDF byte identity')
    for ref in item['refs']:
     for u in (ref.get('url'),ref.get('final_url'),ref.get('original_url')):
      if u:known[u].add(h)
    with fitz.open(stream=b,filetype='pdf') as pdf:
     page_total+=len(pdf);is_unused=h in unused
     if is_unused:
      unused_pages+=len(pdf);(out/'supplementary_pdfs'/f'{h}.pdf').write_bytes(b)
     doc=dict(sha256=h,bytes=len(b),pages=len(pdf),archive_name=item['archive_name'],archive_sha256=item['archive_sha256'],member_path=item['member_path'],url=item['url'],published_date=item['published_date'],publication_date_status=item['publication_date_status'],retrieved_at=item['retrieved_at'],used_in_s09=not is_unused,supplementary_group=prefixes.get(h[:12]),refs=item['refs'])
     docs.append(doc)
     for page in pdf:
      v=check_page(page);v.update(pdf_sha256=h,selected_s09_cells=selected.get((h,page.number+1),0),used_pdf=not is_unused)
      if v['text_state']=='no_native_text':textless+=1
      tag_counts.update(v['tags'])
      pf.write(json.dumps(v,ensure_ascii=False,sort_keys=True)+'\n')
    if i%25==0:print('PROFILE_DOCUMENTS',i,flush=True)
  req(page_total==3715 and unused_pages==1178,'page census')
  (out/'document_inventory.json').write_bytes(jbytes(docs))
  # The exact 83 historical probe attempts remain in the immutable archive.
  legacy_manifest=json.loads(zs[-1].read('manifest.json'));attempts=legacy_manifest['attempts']
  req(len(attempts)==83 and len(legacy_manifest['attachments'])==14,'legacy census')
  found={v['month_hint'] for v in legacy_manifest['attachments']}
  hints={v['month_hint'] for v in attempts}
  req(len(hints-found)==21,'unresolved hints')
  (out/'legacy_attempts.json').write_bytes(jbytes({'attempts':attempts,'unresolved_publication_hints':sorted(hints-found),'remaining_observation_months':sorted(GAPS),'matching_baseline_monthly_numeric_rows':exact_gap_rows}))
  leads=capture_leads(out,known) if q.capture_public else [{'key':k,'url':u,'status':'NOT_REQUESTED'} for k,u in LEADS]
  (out/'new_source_attempts.json').write_bytes(jbytes(leads))
  summary={'stage':'inventory and acquisition only; no new normalized facts','source_commit':subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip(),'pdfs':len(pdfs),'pages':page_total,'used_pdfs':len(used),'selected_pages':len(selected),'unused_pdfs':len(unused),'unused_pages':unused_pages,'unknown_publication_dates':len(unknown),'native_textless_pages':textless,'page_tag_counts':dict(tag_counts),'early_source_rows':len(early),'unresolved_publication_hints':sorted(hints-found),'remaining_observation_months':sorted(GAPS),'lead_statuses':dict(collections.Counter(x['status'] for x in leads)),'frozen_archive_sha256':dict(zip(NAMES,PINS)),'frozen_exports':EXPORTS,'scope':'all page text indexed; selected 22 original PDFs copied byte-for-byte for reviewer; no inferred data or new S09'}
  (out/'summary.json').write_bytes(jbytes(summary))
  manifest=[{'path':x.relative_to(out).as_posix(),'bytes':x.stat().st_size,'sha256':fsha(x)} for x in sorted(out.rglob('*')) if x.is_file()]
  (out/'review_manifest.json').write_bytes(jbytes(manifest))
  with zipfile.ZipFile(bundle,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
   for x in sorted(out.rglob('*')):
    if x.is_file():z.write(x,x.relative_to(out).as_posix())
  with zipfile.ZipFile(bundle) as z:
   req(z.testzip() is None,'review CRC')
   for x in manifest:
    b=z.read(x['path']);req(len(b)==x['bytes'] and sha(b)==x['sha256'],'review member '+x['path'])
  print('UNRAE_R3_PROFILE_PASS',json.dumps(summary,ensure_ascii=False),flush=True);print('ZIP='+str(bundle),flush=True);print('SHA256='+fsha(bundle),flush=True)
 finally:
  for z in zs:z.close()
if __name__=='__main__':main()
