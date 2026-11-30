#!/usr/bin/env python3
"""Run selected R3 normalizer, real SQL and publish exact private candidate."""
import argparse,datetime as dt,hashlib,json,shutil,subprocess,sys,uuid,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
REPO='StefanoGarzoni/WDS-Fuel-Policy-Analysis';REL=Path('01-data-collection/electric-mobility/italy-registrations');PIN='2bd443b0180fc80096513ed924c90604b1523b4fdf68ce94b1b37b03fa568f3b';NAME='WDS_UNRAE_GAP_R3_20261130-120903.zip';TAG='electric-mobility-unrae-r3-20261130';ASSET=NAME

def req(x,m):
 if not x:raise ValueError(m)
def h(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def run(*args):subprocess.run([str(x) for x in args],check=True)
def output(*args):return subprocess.check_output([str(x) for x in args],text=True,encoding='utf8').strip()
def writej(p,x):p.write_bytes((json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode('utf8'))
def main():
 a=argparse.ArgumentParser();a.add_argument('--repo',type=Path,required=True);a.add_argument('--base',required=True);a.add_argument('--archive',type=Path,required=True);a.add_argument('--handoff',type=Path,required=True);a.add_argument('--out',type=Path,required=True);q=a.parse_args();repo=q.repo.resolve();archive=q.archive.resolve();out=q.out.resolve();handoff=q.handoff.resolve();req(archive.name==NAME and h(archive)==PIN,'review archive identity');out.mkdir(parents=True,exist_ok=False)
 with zipfile.ZipFile(handoff) as z:
  req(z.testzip() is None,'handoff CRC')
  for f in ('normalize_unrae_r3.py','run_unrae_r3_sql.py','run_unrae_r3_handoff.py'):req(z.read(f)==(HERE/f).read_bytes(),'handoff member '+f)
 req(output('gh','repo','view',REPO,'--json','visibility','--jq','.visibility')=='PRIVATE','private repository required')
 run('git','-C',repo,'fetch','origin','main');req(output('git','-C',repo,'rev-parse','origin/main')==q.base,'main advanced; contact reviewer')
 suffix=dt.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8];branch='work/unrae-r3-s09-'+suffix;work=out/'worktree';run('git','-C',repo,'worktree','add','-b',branch,work,q.base);root=work/REL;gap=root/'gap-recovery';contract=json.loads((gap/'recovery_20261130/r3_contract.json').read_text(encoding='utf8'));req(contract['archive_sha256']==PIN and contract['normalizer_sha256']==h(HERE/'normalize_unrae_r3.py') and contract['runner_sha256']==h(HERE/'run_unrae_r3_sql.py'),'frozen contract')
 for f in ('normalize_unrae_r3.py','run_unrae_r3_sql.py'):shutil.copyfile(HERE/f,gap/f)
 data=out/'normalized';run(sys.executable,gap/'normalize_unrae_r3.py','--archive',archive,'--out',data);req(all(h(data/n)==sha for n,sha in contract['exports'].items()),'exports differ');run(sys.executable,gap/'run_unrae_r3_sql.py','--data',data)
 ev=json.loads((data/'sql_integration_evidence.json').read_text(encoding='utf8'));req(ev['view_full_regression'] and ev['negative_count_rollback'] and ev['lineage_rows']==51685,'SQL evidence')
 # Preserve entire original review ZIP once, without putting 89 MB in Git history.
 endpoint=f'repos/{REPO}/releases/tags/{TAG}';p=subprocess.run(['gh','api',endpoint],capture_output=True,text=True,encoding='utf8')
 if p.returncode:
  req('404' in p.stderr,'release lookup failed: '+p.stderr);run('gh','release','create',TAG,'--repo',REPO,'--target',q.base,'--title','UNRAE R3 frozen review archive','--notes','Private academic research: exact owner review ZIP including two new original Pocket PDFs. See dataset R3 manifest for SHA-256 and scope.')
 release=json.loads(output('gh','api',endpoint));req(not release['draft'],'release is draft');assets=[x for x in release['assets'] if x['name']==ASSET]
 if not assets:run('gh','release','upload',TAG,archive,'--repo',REPO);release=json.loads(output('gh','api',endpoint));assets=[x for x in release['assets'] if x['name']==ASSET]
 req(len(assets)==1,'asset count');asset=assets[0];req(asset['size']==archive.stat().st_size and asset.get('digest')=='sha256:'+PIN,'GitHub asset digest mismatch; no candidate push')
 target=gap/'recovery_20261130/r3';target.mkdir(parents=True,exist_ok=False);hist=gap/'replay/history';hist.mkdir(parents=True,exist_ok=True)
 staged=[]
 for f in data.iterdir():
  if f.is_file():shutil.copyfile(f,target/f.name);staged.append(target/f.name)
 for f in ('run_unrae_r3_handoff.py',):shutil.copyfile(HERE/f,hist/f);staged.append(hist/f)
 hp=hist/handoff.name;shutil.copyfile(handoff,hp);staged.append(hp)
 contract_path=gap/'recovery_20261130/r3_contract.json';contract_path.write_bytes(contract_path.read_bytes().replace(b'\r\n',b'\n'));staged.extend([gap/'normalize_unrae_r3.py',gap/'run_unrae_r3_sql.py',contract_path])
 arc=target/'github_review_archive_manifest.json';writej(arc,{'scope':'original review bundle including both new original Pocket PDFs; five selected Book PDFs are already in prior frozen base archive','name':NAME,'bytes':asset['size'],'sha256':PIN,'asset_id':asset['id'],'tag':TAG,'url':asset['browser_download_url'],'verification':'github_sha256_digest','base_commit':q.base});staged.append(arc)
 attrs=root/'.gitattributes';content=attrs.read_bytes().replace(b'\r\n',b'\n');attrs.write_bytes(content.rstrip(b'\n')+b'\n\n# R3 frozen bytes\n/gap-recovery/recovery_20261130/r3/* -text -filter -working-tree-encoding\n/gap-recovery/recovery_20261130/r3_contract.json -text -filter -working-tree-encoding\n/gap-recovery/normalize_unrae_r3.py -text -filter -working-tree-encoding\n/gap-recovery/run_unrae_r3_sql.py -text -filter -working-tree-encoding\n/gap-recovery/replay/history/run_unrae_r3_handoff.py -text -filter -working-tree-encoding\n/gap-recovery/replay/history/WDS_UNRAE_R3_SQL_HANDOFF.zip -text -filter -working-tree-encoding\n');staged.append(attrs)
 items=[]
 for f in staged:
  path=f.relative_to(work).as_posix();b=f.read_bytes();blob=hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest();items.append({'path':path,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':blob})
 am=target/'artifact_manifest.json';writej(am,{'base_commit':q.base,'scope':'owner real SQL candidate; independent S09 review pending','items':items});staged.append(am)
 run('git','-C',work,'-c','core.autocrlf=false','add','--',*[f.relative_to(work).as_posix() for f in staged])
 for a in items:req(output('git','-C',work,'rev-parse',':'+a['path'])==a['git_blob'],'index mismatch '+a['path'])
 run('git','-C',work,'commit','-m','test(unrae): preserve R3 originals, selected tables and real SQL proof');run('git','-C',work,'push','-u','origin',branch)
 print('REVIEW_ASSET_ID='+str(asset['id']));print('CANDIDATE_BRANCH='+branch);print('CANDIDATE_COMMIT='+output('git','-C',work,'rev-parse','HEAD'));print('ALL_STEPS_PASS')
if __name__=='__main__':main()
