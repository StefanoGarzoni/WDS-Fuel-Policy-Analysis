#!/usr/bin/env python3
"""Owner-only R6 SQL handoff; preserve candidate evidence on a separate branch after PASS."""
import argparse, datetime as dt, hashlib, json, shutil, subprocess, sys, uuid, zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
REPO='StefanoGarzoni/WDS-Fuel-Policy-Analysis'
REL=Path('01-data-collection/electric-mobility/italy-registrations')
PIN='2bd443b0180fc80096513ed924c90604b1523b4fdf68ce94b1b37b03fa568f3b'
NAME='WDS_UNRAE_GAP_R3_20261130-120903.zip';TAG='electric-mobility-unrae-r3-20261130'
BASE_PIN='d20d4cb0ffca45762469e94d1a59987786a86c9c564138273e0ae1e2b44ed21f'
BASE_TAG='electric-mobility-italy-registrations-archive-20261129';BASE_NAME='d20d4cb0ffca45762469-WDS_UNRAE_20261126_153548.zip'
SCRIPTS=('normalize_unrae_r6.py','run_unrae_r6_sql.py','run_unrae_r6_handoff.py')

def req(x,msg):
 if not x:raise ValueError(msg)
def h(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def run(*a):subprocess.run([str(x) for x in a],check=True)
def output(*a):return subprocess.check_output([str(x) for x in a],text=True,encoding='utf8').strip()
def writej(p,x):p.write_bytes((json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode('utf8'))
def release_asset(asset_id,tag,name,size,pin,cache):
 asset=json.loads(output('gh','api',f'repos/{REPO}/releases/assets/{asset_id}'));req((asset['id'],asset['name'],asset['size'],asset['digest'],asset['state'])==(asset_id,name,size,'sha256:'+pin,'uploaded'),'release metadata '+name)
 run('gh','release','download',tag,'--repo',REPO,'--pattern',name,'--dir',cache);p=cache/name;req(p.stat().st_size==size and h(p)==pin,'release download SHA '+name);return p

def textless_bundle(archive,cache,out):
 # Reuse only an exact cached copy, otherwise retrieve pinned immutable source from the repository.
 cached=Path.home()/'Downloads'/'WDS_UNRAE_20261126_153548.zip'
 if cached.is_file() and cached.stat().st_size==196110552 and h(cached)==BASE_PIN:base=cached;origin='verified_cached_private_release_bytes'
 else:base=release_asset(811775968,BASE_TAG,BASE_NAME,196110552,BASE_PIN,cache);origin='fresh_private_release_download'
 with zipfile.ZipFile(archive) as review,zipfile.ZipFile(base) as originals:
  docs={x['sha256']:x for x in json.loads(review.read('document_inventory.json'))};pages={}
  for line in review.read('page_inventory.jsonl').splitlines():
   x=json.loads(line)
   if x['text_state']=='no_native_text' and x['used_pdf']:pages.setdefault(x['pdf_sha256'],[]).append(x['page'])
  req(len(pages)==7 and sum(map(len,pages.values()))==15,'baseline textless census');members=[];bundle=out/'WDS_UNRAE_BASE_TEXTLESS_REVIEW.zip'
  with zipfile.ZipFile(bundle,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
   for digest,pp in sorted(pages.items()):
    d=docs[digest];req(d['archive_sha256']==BASE_PIN,'original archive mapping');b=originals.read(d['member_path']);req(len(b)==d['bytes'] and hashlib.sha256(b).hexdigest()==digest,'PDF original bytes');path='pdf/'+digest+'.pdf';z.writestr(path,b);members.append({'path':path,'sha256':digest,'bytes':len(b),'pages':pp,'original_member_path':d['member_path'],'source_url':d['url']})
   z.writestr('manifest.json',json.dumps({'archive_sha256':BASE_PIN,'archive_asset_id':811775968,'retrieval':origin,'review_archive_sha256':PIN,'documents':members},ensure_ascii=False,sort_keys=True,indent=2)+'\n')
  with zipfile.ZipFile(bundle) as z:req(z.testzip() is None,'bundle CRC');req(len(z.namelist())==8,'bundle members')
  print('R6_TEXTLESS_REVIEW_BUNDLE_PASS',bundle,'SHA256='+h(bundle),flush=True)

def main():
 a=argparse.ArgumentParser();a.add_argument('--repo',type=Path,required=True);a.add_argument('--base',required=True);a.add_argument('--handoff',type=Path,required=True);a.add_argument('--out',type=Path,required=True);q=a.parse_args();repo=q.repo.resolve();out=q.out.resolve();handoff=q.handoff.resolve();out.mkdir(parents=True,exist_ok=False)
 with zipfile.ZipFile(handoff) as z:
  req(z.testzip() is None and set(z.namelist())==set(SCRIPTS),'handoff CRC/inventory')
  for f in SCRIPTS:req(z.read(f)==(HERE/f).read_bytes(),'handoff member '+f)
 req(output('gh','repo','view',REPO,'--json','visibility','--jq','.visibility')=='PRIVATE','private repo required');run('git','-C',repo,'fetch','origin','main');req(output('git','-C',repo,'rev-parse','origin/main')==q.base,'main advanced; contact reviewer')
 suffix=dt.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8];branch='work/unrae-r6-s09-'+suffix;work=out/'worktree';run('git','-C',repo,'worktree','add','-b',branch,work,q.base);root=work/REL;gap=root/'gap-recovery';cp=gap/'recovery_20261130/r6_contract.json';contract=json.loads(cp.read_text(encoding='utf8'))
 req(contract['archive_sha256']==PIN and contract['handoff_sha256']==h(handoff) and all(contract['scripts'][f]==h(HERE/f) for f in SCRIPTS),'frozen contract')
 cache=out/'inputs';cache.mkdir();archive=release_asset(812472192,TAG,NAME,89050817,PIN,cache);print('R6_RELEASE_RETRIEVAL_PASS',flush=True)
 for f in SCRIPTS[:2]:shutil.copyfile(HERE/f,gap/f)
 data=out/'normalized';run(sys.executable,gap/'normalize_unrae_r6.py','--archive',archive,'--out',data);req(all(h(data/n)==v for n,v in contract['exports'].items()),'exports differ');run(sys.executable,gap/'run_unrae_r6_sql.py','--data',data)
 ev=json.loads((data/'sql_integration_evidence.json').read_text(encoding='utf8'));req(ev['view_full_regression'] and ev['negative_count_rollback'] and ev['lineage_rows']==58694 and ev['r6_sql_aggregates']==51 and ev['mit_sql_aggregates']==40 and ev['mit_grand_total']==131921 and ev['extension']['wds.unrae_registration_observations']['first_load']==176,'SQL evidence')
 target=gap/'recovery_20261130/r6';target.mkdir(parents=True,exist_ok=False);hist=gap/'replay/history';staged=[]
 for f in sorted(data.iterdir()):
  if f.is_file():shutil.copyfile(f,target/f.name);staged.append(target/f.name)
 shutil.copyfile(HERE/SCRIPTS[2],hist/SCRIPTS[2]);staged.append(hist/SCRIPTS[2]);hp=hist/'WDS_UNRAE_R6_SQL_HANDOFF.zip';shutil.copyfile(handoff,hp);staged.append(hp);cp.write_bytes(cp.read_bytes().replace(b'\r\n',b'\n'));staged.extend([gap/SCRIPTS[0],gap/SCRIPTS[1],cp]);arc=target/'fresh_release_retrieval.json';writej(arc,{'asset_id':812472192,'name':NAME,'bytes':89050817,'sha256':PIN,'fresh_download_pass':True,'base_commit':q.base});staged.append(arc)
 attrs=root/'.gitattributes';attrs.write_bytes(attrs.read_bytes().replace(b'\r\n',b'\n').rstrip(b'\n')+b'\n\n# R6 frozen bytes\n/gap-recovery/recovery_20261130/r6/* -text -filter -working-tree-encoding\n/gap-recovery/recovery_20261130/r6_contract.json -text -filter -working-tree-encoding\n/gap-recovery/normalize_unrae_r6.py -text -filter -working-tree-encoding\n/gap-recovery/run_unrae_r6_sql.py -text -filter -working-tree-encoding\n/gap-recovery/replay/history/run_unrae_r6_handoff.py -text -filter -working-tree-encoding\n/gap-recovery/replay/history/WDS_UNRAE_R6_SQL_HANDOFF.zip -text -filter -working-tree-encoding\n');staged.append(attrs)
 items=[]
 for f in staged:
  path=f.relative_to(work).as_posix();b=f.read_bytes();blob=hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest();items.append({'path':path,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':blob})
 am=target/'artifact_manifest.json';writej(am,{'base_commit':q.base,'scope':'owner real SQL candidate; independent S09 review pending','items':items});staged.append(am);run('git','-C',work,'-c','core.autocrlf=false','add','--',*[f.relative_to(work).as_posix() for f in staged])
 for x in items:req(output('git','-C',work,'rev-parse',':'+x['path'])==x['git_blob'],'index mismatch '+x['path'])
 run('git','-C',work,'commit','-m','test(unrae): preserve R6 demand, mileage and CO2 data and real SQL proof');run('git','-C',work,'push','-u','origin',branch);head=output('git','-C',work,'rev-parse','HEAD');remote=output('git','-C',work,'ls-remote','origin','refs/heads/'+branch).split()[0];req(remote==head,'remote candidate SHA');print('CANDIDATE_BRANCH='+branch);print('CANDIDATE_COMMIT='+head);print('ALL_STEPS_PASS',flush=True)
 # The next recovery gate is independent of SQL; never obscure a successful SQL candidate if this transfer fails.
 try:textless_bundle(archive,cache,out)
 except Exception as exc:print('R6_TEXTLESS_REVIEW_BUNDLE_PENDING='+str(exc),flush=True)
if __name__=='__main__':main()
