#!/usr/bin/env python3
"""Frozen R13 handoff: GitHub-only inputs, isolated joint SQL, candidate publication."""
import argparse, datetime as dt, hashlib, json, shutil, subprocess, sys, uuid, zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
REPO='StefanoGarzoni/WDS-Fuel-Policy-Analysis'
REL=Path('01-data-collection/electric-mobility/italy-registrations')
SCHEMA=Path('01-data-collection/database/schema')
SCRIPTS=('normalize_unrae_r13.py','validate_unrae_r13.py','run_unrae_r13_sql.py','run_unrae_r13_handoff.py')
R3_TAG='electric-mobility-unrae-r3-20261130'
R3_NAME='WDS_UNRAE_GAP_R3_20261130-120903.zip'
R3_HASH='2bd443b0180fc80096513ed924c90604b1523b4fdf68ce94b1b37b03fa568f3b'
R12_HASH='226baef71b98375de84b18b79c7ee9104c4f758a8434b94aabfef1a138ce9368'
R11_HASH='7631d072fb0fc9339cc11350aaef52b4c7ff51cc805c536447cd958b88c5ea3d'
R10_HASH='59a241eb05279a8b780771bbd8423af8ed16a2612799239876b43a664601adac'
R9_HASH='8149a9a34324673ad2a5745176807b1850d23e559da7c18d5f14e6a3756cf9bf'
R8_HASH='3e0c981865ff9876074f748e40026c89884c4dd03bf1e5275f3bcc4c52796a0f'
DDL='047_unrae_european_market_observations.sql'
DDL_HASH='74e682f5d430a139947fcff6255a8b39c5ccc4b24db04fe2eccebf3d3a919cf3'
def req(ok,msg):
 if not ok:raise RuntimeError(msg)
def h(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def run(*args):subprocess.run(list(map(str,args)),check=True)
def output(*args):return subprocess.check_output(list(map(str,args)),text=True).strip()
def writej(path,obj):path.write_bytes((json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode())
CREDIT_HASH='944735d0645be224908345097c4990e5ea16457382045c7c3a722ea2422585c8'
CREDIT_PDF_HASH='5b4667d17ace8791779a008c84f53515650f61c03645795d86bc9b60a0f175bc'
CREDIT_TAG='electric-mobility-unrae-credit-mobility-20260219'
CREDIT_NAME='WDS_UNRAE_CREDIT_MOBILITY_FULL_REVIEW.zip'
# Read-only acquisition of other vintages after the main candidate has been safely published.
CREDIT_ARTICLES={6483:'2023-11-09',6758:'2024-06-17',6956:'2024-12-03',7253:'2025-07-21',7771:'2026-09'}

def archive_credit(source,cache,base):
 """Owner-authorized private research archive, no public redistribution right inferred.
 Immutable tag/asset; existing mismatches fail closed. Fresh download required."""
 req(h(source)==CREDIT_HASH,'credit archive SHA256');size=source.stat().st_size
 with zipfile.ZipFile(source) as z:
  req(z.testzip() is None and len(z.namelist())==3 and hashlib.sha256(z.read('pdf/'+CREDIT_PDF_HASH+'.pdf')).hexdigest()==CREDIT_PDF_HASH,'credit archive/PDF integrity')
 endpoint='repos/'+REPO+'/releases/tags/'+CREDIT_TAG
 def read_release():return subprocess.run(['gh','api',endpoint],capture_output=True,text=True)
 result=read_release()
 if result.returncode:
  req('404' in result.stderr or 'Not Found' in result.stderr,'release lookup failed: '+result.stderr[:300]);upload=cache/'upload';upload.mkdir();original=upload/CREDIT_NAME;shutil.copyfile(source,original);req(h(original)==CREDIT_HASH,'upload copy pin');run('gh','release','create',CREDIT_TAG,original,'--repo',REPO,'--target',base,'--title','UNRAE Credit & Mobility — original research archive (February 2026)','--notes','Private academic research copy of official report; no public redistribution license established. SHA-256 '+CREDIT_HASH);result=read_release()
 req(result.returncode==0,'release metadata retrieval');release=json.loads(result.stdout);assets=[x for x in release.get('assets',[]) if x.get('name')==CREDIT_NAME];req(len(assets)==1 and len(release['assets'])==1 and not release.get('draft') and release['tag_name']==CREDIT_TAG,'credit release asset inventory');asset=assets[0];req(asset['size']==size and asset.get('digest')=='sha256:'+CREDIT_HASH,'credit asset remote pin')
 downloaded=cache/'credit';downloaded.mkdir();run('gh','release','download',CREDIT_TAG,'--repo',REPO,'--pattern',CREDIT_NAME,'--dir',downloaded);raw=downloaded/CREDIT_NAME;req(raw.stat().st_size==size and h(raw)==CREDIT_HASH,'fresh credit archive readback')
 return raw,{'release_tag':CREDIT_TAG,'release_id':release['id'],'asset_id':asset['id'],'name':CREDIT_NAME,'bytes':size,'sha256':CREDIT_HASH,'pdf_sha256':CREDIT_PDF_HASH,'fresh_download_pass':True,'private_research_only':True,'public_redistribution_license_established':False,'base_commit':base}

def recover_other_editions(out):
 """Quarantine public official report candidates, do not load or publish them."""
 import urllib.request,urllib.parse,html.parser,fitz
 hosts={'unrae.it','www.unrae.it','gw173.unrae.it'}
 def official(url):
  p=urllib.parse.urlsplit(url);return p.scheme=='https' and p.hostname in hosts
 def fetch(url,referer,limit):
  req(official(url),'unexpected initial URL');request=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0','Accept':'*/*','Referer':referer})
  with urllib.request.urlopen(request,timeout=30) as response:
   final=response.geturl();req(official(final),'unexpected redirect');body=response.read(limit+1);req(0<len(body)<=limit,'response size bound');return body,final,response.headers.get('Content-Type','')
 class Parser(html.parser.HTMLParser):
  def __init__(self):super().__init__(convert_charrefs=True);self.links=[]
  def handle_starttag(self,tag,attrs):
   if tag=='a':
    href=dict(attrs).get('href');
    if href:self.links.append(href)
 records=[];errors=[];payload={}
 for ident,date in CREDIT_ARTICLES.items():
  article='https://unrae.it/pubblicazioni/osservatorio-credit-mobility/'+str(ident)+'/osservatorio-credit-mobility';links=set()
  for host in ('unrae.it','www.unrae.it','gw173.unrae.it'):
   try:
    page,final,_=fetch(article.replace('https://unrae.it/','https://'+host+'/'),article,8*1024*1024);parser=Parser();parser.feed(page.decode('utf-8','replace'))
    for link in parser.links:
     url=urllib.parse.urljoin(final,link);name=urllib.parse.unquote(urllib.parse.urlsplit(url).path).lower()
     if official(url) and name.endswith('.pdf') and 'credit' in name and 'mobility' in name:links.add(url)
    if links:break
   except Exception as exc:errors.append({'article_id':ident,'host':host,'error':str(exc)[:240]})
  if ident==7771:
   # Two different filenames exposed by official indexed results; preserve actual byte identities.
   links.update(['https://gw173.unrae.it/files/Osservatorio%20Credit%20%20Mobility%20-%20Settembre%202026%20-%20Sesta%20Edizione_6a991eb7b1414.pdf','https://gw173.unrae.it/files/Osservatorio%20Credit%20%20Mobility%20-%20Settembre%202026%20-%20Sesta%20Edizione_6a992b6115591.pdf'])
  if not links:errors.append({'article_id':ident,'error':'no official PDF link'});continue
  for url in sorted(links):
   try:
    body,final,mime=fetch(url,article,40*1024*1024);req(body.startswith(b'%PDF-'),'not PDF');sh=hashlib.sha256(body).hexdigest()
    with fitz.open(stream=body,filetype='pdf') as d:
     req(not d.needs_pass and 0<len(d)<=300,'unreadable/page bound');pages=len(d);title=' '.join(d[i].get_text().strip() for i in range(min(3,pages)))[:800];preview=d[0].get_pixmap(matrix=fitz.Matrix(.7,.7),alpha=False).tobytes('png')
    if 'pdf/'+sh+'.pdf' not in payload:req(sum(map(len,payload.values()))+len(body)+len(preview)<=150*1024*1024,'bundle bound');payload['pdf/'+sh+'.pdf']=body;payload['cover/'+sh+'.png']=preview
    records.append({'article_id':ident,'article_url':article,'listed_publication_date_hint':date,'requested_url':url,'final_url':final,'retrieved_at':dt.datetime.now(dt.timezone.utc).isoformat(),'mime':mime,'bytes':len(body),'sha256':sh,'pages':pages,'title_excerpt':title,'member_path':'pdf/'+sh+'.pdf','cover_path':'cover/'+sh+'.png','cover_sha256':hashlib.sha256(preview).hexdigest()})
   except Exception as exc:errors.append({'article_id':ident,'url':url,'error':str(exc)[:240]})
 manifest={'scope':'QUARANTINE_UNREVIEWED_ORIGINALS; not loaded or published','article_ids':list(CREDIT_ARTICLES),'records':records,'errors':errors};writej(out/'other_credit_editions_acquisition.json',manifest)
 if not records:print('R13_OTHER_EDITIONS_PENDING',json.dumps(errors),flush=True);return
 path=out/'WDS_UNRAE_CREDIT_OTHER_EDITIONS_REVIEW.zip'
 with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_DEFLATED) as z:
  for name,body in sorted(payload.items()):z.writestr(name,body)
  z.write(out/'other_credit_editions_acquisition.json','acquisition_manifest.json')
 with zipfile.ZipFile(path) as z:
  req(z.testzip() is None,'other editions archive CRC');req(all(hashlib.sha256(z.read(x['member_path'])).hexdigest()==x['sha256'] and hashlib.sha256(z.read(x['cover_path'])).hexdigest()==x['cover_sha256'] for x in records),'other editions member hashes')
 print('R13_OTHER_EDITIONS_QUARANTINE_READY',str(path),'SHA256='+h(path),'PDF_IDENTITIES='+str(len({x['sha256'] for x in records})),'ARTICLES='+str(len({x['article_id'] for x in records})),'FAILED_ATTEMPTS='+str(len(errors)),flush=True)

def main():
 p=argparse.ArgumentParser();p.add_argument('--credit',type=Path,required=True);p.add_argument('--repo',type=Path,required=True);p.add_argument('--base',required=True);p.add_argument('--handoff',type=Path,required=True);p.add_argument('--out',type=Path,required=True);q=p.parse_args();repo=q.repo.resolve();out=q.out.resolve();package=q.handoff.resolve();credit=q.credit.resolve();req(credit.is_file() and h(credit)==CREDIT_HASH,'credit review ZIP pin');out.mkdir(parents=True,exist_ok=False)
 with zipfile.ZipFile(package) as z:
  req(z.testzip() is None and set(z.namelist())==set(SCRIPTS) and len(z.namelist())==len(SCRIPTS),'handoff inventory')
  for f in SCRIPTS:req(z.read(f)==(HERE/f).read_bytes(),'handoff member '+f)
 req(output('gh','repo','view',REPO,'--json','visibility','--jq','.visibility')=='PRIVATE','private repo required');req(output('docker','info','--format','{{.OSType}}')=='linux','Linux Docker required');run('git','-C',repo,'fetch','origin','main');req(output('git','-C',repo,'rev-parse','origin/main')==q.base,'main changed; contact reviewer')
 suffix=dt.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8];branch='work/unrae-r13-s09-'+suffix;work=out/'worktree';run('git','-C',repo,'worktree','add','-b',branch,work,q.base);root=work/REL;gap=root/'gap-recovery';cp=gap/'recovery_20261130/r13_contract.json';contract=json.loads(cp.read_text(encoding='utf8'))
 req(contract['source_archive_sha256']==CREDIT_HASH and contract['prior_archive_sha256']==R3_HASH and contract['handoff_sha256']==h(package) and all(contract['scripts'][f]==h(HERE/f) for f in SCRIPTS),'frozen R13 contract');req(h(gap/'run_unrae_r8_sql.py')==R8_HASH and h(gap/'run_unrae_r9_sql.py')==R9_HASH and h(gap/'run_unrae_r10_sql.py')==R10_HASH and h(gap/'run_unrae_r11_sql.py')==R11_HASH and h(gap/'run_unrae_r12_sql.py')==R12_HASH,'prior runner pins');req(h(work/SCHEMA/DDL)==DDL_HASH and len(list((work/SCHEMA).glob('[0-9][0-9][0-9]_*.sql')))==47,'canonical migration pin/census')
 cache=out/'inputs';cache.mkdir();run('gh','release','download',R3_TAG,'--repo',REPO,'--pattern',R3_NAME,'--dir',cache);archive=cache/R3_NAME;req(archive.is_file() and archive.stat().st_size==89050817 and h(archive)==R3_HASH,'R3 release pin');print('R13_RELEASE_RETRIEVAL_PASS',flush=True)
 for f in SCRIPTS[:-1]:req(not (gap/f).exists(),'R13 script already exists '+f);shutil.copyfile(HERE/f,gap/f)
 credit_archive,credit_meta=archive_credit(credit,cache,q.base);print('R13_CREDIT_RELEASE_RETRIEVAL_PASS',json.dumps(credit_meta),flush=True)
 data=out/'normalized';run(sys.executable,gap/'normalize_unrae_r13.py','--archive',credit_archive,'--out',data);req(all(h(data/n)==v for n,v in contract['exports'].items()),'R13 export mismatch');run(sys.executable,gap/'validate_unrae_r13.py','--data',data);run(sys.executable,gap/'run_unrae_r13_sql.py','--data',data)
 ev=json.loads((data/'sql_integration_evidence.json').read_text(encoding='utf8'));eu=ev['european']
 req(ev['view_full_regression'] and ev['view_rows']==464 and ev['negative_count_rollback'] and not ev['persistent_database'] and ev['lineage_rows']==61722 and ev['r7_sql_aggregates']==211 and ev['r7_numeric']==1616 and ev['r6_sql_aggregates']==51 and ev['mit_sql_aggregates']==40 and ev['mit_grand_total']==131921 and ev['ember_pairs']==40 and ev['mase_pairs']==80 and ev['domestic_positions']==61722 and ev['european_positions']==255 and ev['combined_positions']==61977 and ev['combined_snapshots']==224 and ev['migration_sha256']==DDL_HASH,'joint prior SQL proof')
 req(ev['r9_positions']==484 and ev['r9_new_snapshots']==4 and ev['r9_sql_aggregates']==27 and ev['r9_revision_flags']==43 and ev['r9_negative_checks']==2 and ev['r9_full_post_load_regression'] and not ev['r9_schema_change'] and ev['r8_runner_sha256']==R8_HASH and ev['r9_runner_sha256']==R9_HASH,'R9 regression')
 req(ev['r10_positions']==278 and ev['r10_new_snapshots']==7 and ev['r10_sql_aggregates']==51 and ev['r10_visual_flags']==278 and ev['r10_variant_flags']==38 and ev['r10_discrepancy_flags']==1 and ev['r10_negative_checks']==2 and ev['r10_full_post_load_regression'] and not ev['r10_schema_change'] and ev['r10_runner_sha256']==R10_HASH,'R10 regression')
 req(ev['r11_positions']==26 and ev['r11_new_snapshots']==1 and ev['r11_sql_aggregates']==13 and ev['r11_native_claim_flags']==26 and ev['r11_negative_sign_flags']==2 and ev['r11_unspecified_denominator_flags']==2 and ev['r11_jan_nov_flags']==3 and ev['r11_negative_checks']==2 and ev['r11_full_post_load_regression'] and not ev['r11_schema_change'] and ev['r11_exports']==json.loads((gap/'recovery_20261130/r11_contract.json').read_text(encoding='utf8'))['exports'],'R11 SQL proof')
 req(eu=={'first_load':255,'second_load':0,'exact_readback_twice':True,'lineage':255,'area_aggregates':48,'aggregate_rows':15,'country_rows':240,'negative_checks':5,'migration_runs':2,'trusted_fk_and_checks':True},'R8 SQL evidence')
 req(all(ev[k][t]['second_load']==0 and ev[k][t]['exact_readback_twice'] for k in ('baseline','r3','r4','r5','r6','extension','r9','r10','r11','r12','r13') for t in ('wds.source_snapshots','wds.unrae_report_snapshots','wds.unrae_registration_observations')),'repeat loads');req(ev['r11']['wds.unrae_registration_observations']['first_load']==26 and ev['r11']['wds.source_snapshots']['first_load']==ev['r11']['wds.unrae_report_snapshots']['first_load']==1,'R11 first loads')
 req(ev['r12_positions']==334 and ev['r12_new_snapshots']==0 and ev['r12_sql_aggregates']==28 and ev['r12_visual_flags']==334 and ev['r12_variant_flags']==334 and ev['r12_jan_sep_flags']==50 and ev['r12_provisional_flags']==16 and ev['r12_negative_checks']==2 and ev['r12_full_post_load_regression'] and not ev['r12_schema_change'] and ev['r12_exports']==json.loads((gap/'recovery_20261130/r12_contract.json').read_text(encoding='utf8'))['exports'] and ev['r11_runner_sha256']==R11_HASH and ev['r12_runner_sha256']==R12_HASH,'R12 SQL proof')
 req(ev['r12']['wds.unrae_registration_observations']['first_load']==334 and ev['r12']['wds.source_snapshots']['first_load']==ev['r12']['wds.unrae_report_snapshots']['first_load']==0,'R12 first loads')
 req(ev['r13_positions']==289 and ev['r13_new_snapshots']==1 and ev['r13_sql_aggregates']==38 and ev['r13_flags']==contract['expected_flags'] and ev['r13_scopes']==contract['scope_counts'] and ev['r13_negative_checks']==3 and ev['r13_full_post_load_regression'] and not ev['r13_schema_change'] and ev['r13_exports']==contract['exports'] and ev['runner_sha256']==contract['scripts']['run_unrae_r13_sql.py'],'R13 SQL proof')
 req(ev['r13']['wds.unrae_registration_observations']['first_load']==289 and ev['r13']['wds.source_snapshots']['first_load']==ev['r13']['wds.unrae_report_snapshots']['first_load']==1,'R13 first loads')
 target=gap/'recovery_20261130/r13';target.mkdir(parents=True,exist_ok=False);hist=gap/'replay/history';staged=[]
 for f in sorted(data.iterdir()):
  if f.is_file():shutil.copyfile(f,target/f.name);staged.append(target/f.name)
 shutil.copyfile(HERE/SCRIPTS[-1],hist/SCRIPTS[-1]);staged.append(hist/SCRIPTS[-1]);hp=hist/'WDS_UNRAE_R13_SQL_HANDOFF.zip';shutil.copyfile(package,hp);staged.append(hp);staged.extend([gap/f for f in SCRIPTS[:-1]])
 arc=target/'fresh_release_retrieval.json';writej(arc,{'asset_id':812472192,'name':R3_NAME,'bytes':89050817,'sha256':R3_HASH,'fresh_download_pass':True,'base_commit':q.base});staged.append(arc)
 credit_manifest=target/'credit_release_manifest.json';writej(credit_manifest,credit_meta);staged.append(credit_manifest)
 attrs=root/'.gitattributes';lines=['/gap-recovery/recovery_20261130/r13/*','/gap-recovery/recovery_20261130/r13_contract.json']+['/gap-recovery/'+f for f in SCRIPTS[:-1]]+['/gap-recovery/replay/history/'+SCRIPTS[-1],'/gap-recovery/replay/history/WDS_UNRAE_R13_SQL_HANDOFF.zip'];attrs.write_bytes(attrs.read_bytes().replace(b'\r\n',b'\n').rstrip(b'\n')+b'\n\n# R13 frozen bytes\n'+''.join(x+' -text -filter -working-tree-encoding\n' for x in lines).encode());staged.append(attrs);cp.write_bytes(cp.read_bytes().replace(b'\r\n',b'\n'));staged.append(cp)
 items=[]
 for f in staged:
  b=f.read_bytes();path=f.relative_to(work).as_posix();blob=hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest();items.append({'path':path,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':blob})
 am=target/'artifact_manifest.json';writej(am,{'base_commit':q.base,'scope':'owner real SQL candidate; independent S09 review pending','items':items});staged.append(am);run('git','-C',work,'-c','core.autocrlf=false','add','--',*[f.relative_to(work).as_posix() for f in staged])
 for x in items:req(output('git','-C',work,'rev-parse',':'+x['path'])==x['git_blob'],'index pin '+x['path'])
 run('git','-C',work,'commit','-m','test(unrae): retain R13 Credit Mobility full report chart labels and real SQL proof');run('git','-C',work,'push','-u','origin',branch);head=output('git','-C',work,'rev-parse','HEAD');req(output('git','-C',work,'ls-remote','origin','refs/heads/'+branch).split()[0]==head,'remote candidate SHA');print('CANDIDATE_BRANCH='+branch);print('CANDIDATE_COMMIT='+head);print('ALL_STEPS_PASS',flush=True)
 try:recover_other_editions(out)
 except Exception as exc:print('R13_OTHER_EDITIONS_PENDING',str(exc),flush=True)
if __name__=='__main__':main()
