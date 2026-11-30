#!/usr/bin/env python3
"""Frozen R7 handoff. Fresh private GitHub-only inputs; isolated SQL and candidate branch."""
import argparse, datetime as dt, hashlib, json, shutil, subprocess, sys, uuid, zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
REPO='StefanoGarzoni/WDS-Fuel-Policy-Analysis'
REL=Path('01-data-collection/electric-mobility/italy-registrations')
SCRIPTS=('normalize_unrae_r7.py','run_unrae_r7_sql.py','run_unrae_r7_handoff.py')
BASE_TAG='electric-mobility-italy-registrations-archive-20261129'
BASE_NAME='d20d4cb0ffca45762469-WDS_UNRAE_20261126_153548.zip'
BASE_HASH='d20d4cb0ffca45762469e94d1a59987786a86c9c564138273e0ae1e2b44ed21f'
R3_TAG='electric-mobility-unrae-r3-20261130'
R3_NAME='WDS_UNRAE_GAP_R3_20261130-120903.zip'
R3_HASH='2bd443b0180fc80096513ed924c90604b1523b4fdf68ce94b1b37b03fa568f3b'
def req(ok,msg):
 if not ok:raise RuntimeError(msg)
def h(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def run(*args):subprocess.run(list(map(str,args)),check=True)
def output(*args):return subprocess.check_output(list(map(str,args)),text=True).strip()
def writej(path,obj):path.write_bytes((json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode())
def release(tag,name,nbytes,pin,out):
 run('gh','release','download',tag,'--repo',REPO,'--pattern',name,'--dir',out);p=out/name;req(p.is_file() and p.stat().st_size==nbytes and h(p)==pin,'release pin '+name)
 with zipfile.ZipFile(p) as z:req(z.testzip() is None,'release CRC '+name)
 return p
def main():
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--base',required=True);p.add_argument('--handoff',type=Path,required=True);p.add_argument('--out',type=Path,required=True);q=p.parse_args();repo=q.repo.resolve();out=q.out.resolve();package=q.handoff.resolve();out.mkdir(parents=True,exist_ok=False)
 with zipfile.ZipFile(package) as z:
  req(z.testzip() is None and set(z.namelist())==set(SCRIPTS),'handoff inventory')
  for f in SCRIPTS:req(z.read(f)==(HERE/f).read_bytes(),'handoff member '+f)
 req(output('gh','repo','view',REPO,'--json','visibility','--jq','.visibility')=='PRIVATE','private repo required');req(output('docker','info','--format','{{.OSType}}')=='linux','Linux Docker required');run('git','-C',repo,'fetch','origin','main');req(output('git','-C',repo,'rev-parse','origin/main')==q.base,'main changed; contact reviewer')
 suffix=dt.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8];branch='work/unrae-r7-s09-'+suffix;work=out/'worktree';run('git','-C',repo,'worktree','add','-b',branch,work,q.base);root=work/REL;gap=root/'gap-recovery';cp=gap/'recovery_20261130/r7_contract.json';contract=json.loads(cp.read_text(encoding='utf8'))
 req(contract['source_archive_sha256']==BASE_HASH and contract['handoff_sha256']==h(package) and all(contract['scripts'][f]==h(HERE/f) for f in SCRIPTS),'frozen R7 contract')
 req(h(gap/'run_unrae_r6_sql.py')=='9420e8b89fc3fec7fc5a4133f2bc00dda483af87c084dd1a431c69bfea9caf72','prior runner pin')
 cache=out/'inputs';cache.mkdir();archive=release(BASE_TAG,BASE_NAME,196110552,BASE_HASH,cache);print('R7_BASE_RELEASE_RETRIEVAL_PASS',flush=True)
 for f in SCRIPTS[:2]:shutil.copyfile(HERE/f,gap/f)
 data=out/'normalized';run(sys.executable,gap/'normalize_unrae_r7.py','--archive',archive,'--out',data);req(all(h(data/n)==v for n,v in contract['exports'].items()),'R7 export mismatch');run(sys.executable,gap/'run_unrae_r7_sql.py','--data',data)
 ev=json.loads((data/'sql_integration_evidence.json').read_text(encoding='utf8'));req(ev['view_full_regression'] and ev['negative_count_rollback'] and ev['lineage_rows']==60311 and ev['r7_sql_aggregates']==211 and ev['r7_numeric']==1616 and ev['r6_sql_aggregates']==51 and ev['mit_sql_aggregates']==40 and ev['mit_grand_total']==131921 and ev['ember_pairs']==40 and ev['mase_pairs']==80 and ev['extension']['wds.unrae_registration_observations']['first_load']==1617,'R7 SQL evidence');req(all(ev[k][t]['second_load']==0 and ev[k][t]['exact_readback_twice'] for k in ('baseline','r3','r4','r5','r6','extension') for t in ('wds.source_snapshots','wds.unrae_report_snapshots','wds.unrae_registration_observations')),'repeat loads')
 target=gap/'recovery_20261130/r7';target.mkdir(parents=True,exist_ok=False);hist=gap/'replay/history';staged=[]
 for f in sorted(data.iterdir()):
  if f.is_file():shutil.copyfile(f,target/f.name);staged.append(target/f.name)
 shutil.copyfile(HERE/SCRIPTS[2],hist/SCRIPTS[2]);staged.append(hist/SCRIPTS[2]);hp=hist/'WDS_UNRAE_R7_SQL_HANDOFF.zip';shutil.copyfile(package,hp);staged.append(hp);staged.extend([gap/SCRIPTS[0],gap/SCRIPTS[1]])
 arc=target/'fresh_release_retrieval.json';writej(arc,{'asset_id':811775968,'name':BASE_NAME,'bytes':196110552,'sha256':BASE_HASH,'fresh_download_pass':True,'base_commit':q.base});staged.append(arc)
 attrs=root/'.gitattributes';attrs.write_bytes(attrs.read_bytes().replace(b'\r\n',b'\n').rstrip(b'\n')+b'\n\n# R7 frozen bytes\n/gap-recovery/recovery_20261130/r7/* -text -filter -working-tree-encoding\n/gap-recovery/recovery_20261130/r7_contract.json -text -filter -working-tree-encoding\n/gap-recovery/normalize_unrae_r7.py -text -filter -working-tree-encoding\n/gap-recovery/run_unrae_r7_sql.py -text -filter -working-tree-encoding\n/gap-recovery/replay/history/run_unrae_r7_handoff.py -text -filter -working-tree-encoding\n/gap-recovery/replay/history/WDS_UNRAE_R7_SQL_HANDOFF.zip -text -filter -working-tree-encoding\n');staged.append(attrs);cp.write_bytes(cp.read_bytes().replace(b'\r\n',b'\n'));staged.append(cp)
 items=[]
 for f in staged:
  b=f.read_bytes();path=f.relative_to(work).as_posix();blob=hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest();items.append({'path':path,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':blob})
 am=target/'artifact_manifest.json';writej(am,{'base_commit':q.base,'scope':'owner real SQL candidate; independent S09 review pending','items':items});staged.append(am);run('git','-C',work,'-c','core.autocrlf=false','add','--',*[f.relative_to(work).as_posix() for f in staged])
 for x in items:req(output('git','-C',work,'rev-parse',':'+x['path'])==x['git_blob'],'index pin '+x['path'])
 run('git','-C',work,'commit','-m','test(unrae): retain R7 regional CO2 and emissions-band data with SQL proof');run('git','-C',work,'push','-u','origin',branch);head=output('git','-C',work,'rev-parse','HEAD');req(output('git','-C',work,'ls-remote','origin','refs/heads/'+branch).split()[0]==head,'remote candidate SHA');print('CANDIDATE_BRANCH='+branch);print('CANDIDATE_COMMIT='+head);print('ALL_STEPS_PASS',flush=True)
 # R3 review originals are already in GitHub; obtain a reviewer transport only.
 try:
  review=release(R3_TAG,R3_NAME,89050817,R3_HASH,out);print('R7_NEXT_REVIEW_BUNDLE_PASS',review,'SHA256='+h(review),flush=True)
 except Exception as exc:print('R7_NEXT_REVIEW_BUNDLE_PENDING='+str(exc),flush=True)
if __name__=='__main__':main()
