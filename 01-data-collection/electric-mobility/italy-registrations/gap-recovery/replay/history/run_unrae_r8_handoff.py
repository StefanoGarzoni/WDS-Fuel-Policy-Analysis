#!/usr/bin/env python3
"""Frozen R8 handoff. Fresh GitHub-only inputs; isolated SQL; candidate publication."""
import argparse, datetime as dt, hashlib, json, shutil, subprocess, sys, uuid, zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
REPO='StefanoGarzoni/WDS-Fuel-Policy-Analysis'
REL=Path('01-data-collection/electric-mobility/italy-registrations')
SCHEMA=Path('01-data-collection/database/schema')
SCRIPTS=('normalize_unrae_r8.py','run_unrae_r8_sql.py','profile_unrae_r8_residual.py','test_unrae_r8_offline.py','run_unrae_r8_handoff.py')
DDL='047_unrae_european_market_observations.sql'
R3_TAG='electric-mobility-unrae-r3-20261130'
R3_NAME='WDS_UNRAE_GAP_R3_20261130-120903.zip'
R3_HASH='2bd443b0180fc80096513ed924c90604b1523b4fdf68ce94b1b37b03fa568f3b'
R7_HASH='6b119e7a606ea917fa2389d5fe1e983b9459de34cbf1ecdc12b9782bb5fc7550'
def req(ok,msg):
 if not ok:raise RuntimeError(msg)
def h(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def run(*args):subprocess.run(list(map(str,args)),check=True)
def output(*args):return subprocess.check_output(list(map(str,args)),text=True).strip()
def writej(path,obj):path.write_bytes((json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode())
def main():
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--base',required=True);p.add_argument('--handoff',type=Path,required=True);p.add_argument('--out',type=Path,required=True);q=p.parse_args();repo=q.repo.resolve();out=q.out.resolve();package=q.handoff.resolve();out.mkdir(parents=True,exist_ok=False)
 members=SCRIPTS+(DDL,)
 with zipfile.ZipFile(package) as z:
  req(z.testzip() is None and set(z.namelist())==set(members),'handoff inventory')
  for f in members:req(z.read(f)==(HERE/f).read_bytes(),'handoff member '+f)
 req(output('gh','repo','view',REPO,'--json','visibility','--jq','.visibility')=='PRIVATE','private repo required');req(output('docker','info','--format','{{.OSType}}')=='linux','Linux Docker required');run('git','-C',repo,'fetch','origin','main');req(output('git','-C',repo,'rev-parse','origin/main')==q.base,'main changed; contact reviewer')
 suffix=dt.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8];branch='work/unrae-r8-s09-'+suffix;work=out/'worktree';run('git','-C',repo,'worktree','add','-b',branch,work,q.base);root=work/REL;gap=root/'gap-recovery';cp=gap/'recovery_20261130/r8_contract.json';contract=json.loads(cp.read_text(encoding='utf8'))
 req(contract['source_archive_sha256']==R3_HASH and contract['handoff_sha256']==h(package) and all(contract['scripts'][f]==h(HERE/f) for f in SCRIPTS) and contract['migration_sha256']==h(HERE/DDL),'frozen R8 contract');req(h(gap/'run_unrae_r7_sql.py')==R7_HASH,'R7 runner pin')
 migration=work/SCHEMA/DDL;req(not migration.exists() and not list((work/SCHEMA).glob('047_*')),'migration 047 already exists');req(len(list((work/SCHEMA).glob('[0-9][0-9][0-9]_*.sql')))==46,'canonical migration census')
 cache=out/'inputs';cache.mkdir();run('gh','release','download',R3_TAG,'--repo',REPO,'--pattern',R3_NAME,'--dir',cache);archive=cache/R3_NAME;req(archive.is_file() and archive.stat().st_size==89050817 and h(archive)==R3_HASH,'R3 release pin');print('R8_RELEASE_RETRIEVAL_PASS',flush=True)
 for f in SCRIPTS[:-1]:shutil.copyfile(HERE/f,gap/f)
 shutil.copyfile(HERE/DDL,migration)
 data=out/'normalized';run(sys.executable,gap/'normalize_unrae_r8.py','--archive',archive,'--out',data);run(sys.executable,gap/'profile_unrae_r8_residual.py','--archive',archive,'--out',data/'unrae_r8_residual_review.json');req(all(h(data/n)==v for n,v in contract['exports'].items()),'R8 export mismatch');run(sys.executable,gap/'test_unrae_r8_offline.py','--data',data);run(sys.executable,gap/'run_unrae_r8_sql.py','--data',data)
 ev=json.loads((data/'sql_integration_evidence.json').read_text(encoding='utf8'));eu=ev['european'];req(ev['view_full_regression'] and ev['negative_count_rollback'] and ev['lineage_rows']==60311 and ev['r7_sql_aggregates']==211 and ev['r7_numeric']==1616 and ev['r6_sql_aggregates']==51 and ev['mit_sql_aggregates']==40 and ev['mit_grand_total']==131921 and ev['ember_pairs']==40 and ev['mase_pairs']==80 and ev['combined_positions']==60566 and ev['additive_migration']=='047' and ev['migration_sha256']==contract['migration_sha256'],'domestic regression and migration');req(eu=={'first_load':255,'second_load':0,'exact_readback_twice':True,'lineage':255,'area_aggregates':48,'aggregate_rows':15,'country_rows':240,'negative_checks':5,'migration_runs':2,'trusted_fk_and_checks':True},'R8 SQL evidence');req(all(ev[k][t]['second_load']==0 and ev[k][t]['exact_readback_twice'] for k in ('baseline','r3','r4','r5','r6','extension') for t in ('wds.source_snapshots','wds.unrae_report_snapshots','wds.unrae_registration_observations')),'repeat loads')
 target=gap/'recovery_20261130/r8';target.mkdir(parents=True,exist_ok=False);hist=gap/'replay/history';staged=[]
 for f in sorted(data.iterdir()):
  if f.is_file():shutil.copyfile(f,target/f.name);staged.append(target/f.name)
 shutil.copyfile(HERE/SCRIPTS[-1],hist/SCRIPTS[-1]);staged.append(hist/SCRIPTS[-1]);hp=hist/'WDS_UNRAE_R8_SQL_HANDOFF.zip';shutil.copyfile(package,hp);staged.append(hp);staged.extend([gap/f for f in SCRIPTS[:-1]]);staged.append(migration)
 arc=target/'fresh_release_retrieval.json';writej(arc,{'asset_id':812472192,'name':R3_NAME,'bytes':89050817,'sha256':R3_HASH,'fresh_download_pass':True,'base_commit':q.base});staged.append(arc)
 attrs=root/'.gitattributes';lines=['/gap-recovery/recovery_20261130/r8/*','/gap-recovery/recovery_20261130/r8_contract.json']+['/gap-recovery/'+f for f in SCRIPTS[:-1]]+['/gap-recovery/replay/history/'+SCRIPTS[-1],'/gap-recovery/replay/history/WDS_UNRAE_R8_SQL_HANDOFF.zip'];attrs.write_bytes(attrs.read_bytes().replace(b'\r\n',b'\n').rstrip(b'\n')+b'\n\n# R8 frozen bytes\n'+''.join(x+' -text -filter -working-tree-encoding\n' for x in lines).encode());staged.append(attrs);cp.write_bytes(cp.read_bytes().replace(b'\r\n',b'\n'));staged.append(cp)
 items=[]
 for f in staged:
  b=f.read_bytes();path=f.relative_to(work).as_posix();blob=hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest();items.append({'path':path,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':blob})
 am=target/'artifact_manifest.json';writej(am,{'base_commit':q.base,'scope':'owner real SQL candidate; independent S09 review pending','items':items});staged.append(am);run('git','-C',work,'-c','core.autocrlf=false','add','--',*[f.relative_to(work).as_posix() for f in staged])
 for x in items:req(output('git','-C',work,'rev-parse',':'+x['path'])==x['git_blob'],'index pin '+x['path'])
 run('git','-C',work,'commit','-m','test(unrae): retain R8 European companion observations and real SQL proof');run('git','-C',work,'push','-u','origin',branch);head=output('git','-C',work,'rev-parse','HEAD');req(output('git','-C',work,'ls-remote','origin','refs/heads/'+branch).split()[0]==head,'remote candidate SHA');print('CANDIDATE_BRANCH='+branch);print('CANDIDATE_COMMIT='+head);print('ALL_STEPS_PASS',flush=True)
if __name__=='__main__':main()
