#!/usr/bin/env python3
"""Owner handoff: archive verified originals, replay prior certified data and append R14."""
import argparse,datetime as dt,hashlib,json,shutil,subprocess,sys,uuid,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
REPO='StefanoGarzoni/WDS-Fuel-Policy-Analysis';REL=Path('01-data-collection/electric-mobility/italy-registrations');SCHEMA=Path('01-data-collection/database/schema')
SCRIPTS=('normalize_unrae_r14.py','validate_unrae_r14.py','run_unrae_r14_sql.py','run_unrae_r14_handoff.py')
R3=('electric-mobility-unrae-r3-20261130','WDS_UNRAE_GAP_R3_20261130-120903.zip',89050817,'2bd443b0180fc80096513ed924c90604b1523b4fdf68ce94b1b37b03fa568f3b',812472192)
FEB=('electric-mobility-unrae-credit-mobility-20260219','WDS_UNRAE_CREDIT_MOBILITY_FULL_REVIEW.zip',1651904,'944735d0645be224908345097c4990e5ea16457382045c7c3a722ea2422585c8',817433862)
RETRY=('electric-mobility-unrae-credit-mobility-2023-2025','WDS_UNRAE_CREDIT_OTHER_EDITIONS_RETRY.zip',8346414,'7669404b4100ef726eba1e6b869f763c1716dc6b97651bc5ffaf7b48f8011760',None)
SEPT=('electric-mobility-unrae-credit-mobility-20260903','WDS_UNRAE_CREDIT_OTHER_EDITIONS_REVIEW.zip',2010059,'07b35511d6d23248d8a2d411085aec4c291e936379c2ee1c89a1e94e6e867f39',None)
DDL='047_unrae_european_market_observations.sql';DDL_HASH='74e682f5d430a139947fcff6255a8b39c5ccc4b24db04fe2eccebf3d3a919cf3'
R13_HASH='6afb456d080263cd6186ae681578abd0f440d43f78c6e1d94c4bc9985f37b7a9'
def req(ok,msg):
 if not ok:raise RuntimeError(msg)
def h(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def run(*args):subprocess.run(list(map(str,args)),check=True)
def output(*args):return subprocess.check_output(list(map(str,args)),text=True).strip()
def writej(path,obj):path.write_bytes((json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode())
def pin(p,size,hash):req(p.is_file() and p.stat().st_size==size and h(p)==hash,'file pin '+p.name)
def release_archive(spec,cache,base,source=None):
 """Never overwrite immutable assets. Require remote digest and independent fresh download."""
 tag,name,size,hash,asset_id=spec
 if source is not None:pin(source,size,hash)
 endpoint='repos/'+REPO+'/releases/tags/'+tag
 def lookup():return subprocess.run(['gh','api',endpoint],capture_output=True,text=True)
 result=lookup()
 if result.returncode:
  req(source is not None and ('404' in result.stderr or 'Not Found' in result.stderr),'release lookup failure '+tag+': '+result.stderr[:300]);upload=cache/('upload-'+tag);upload.mkdir();p=upload/name;shutil.copyfile(source,p);pin(p,size,hash);run('gh','release','create',tag,p,'--repo',REPO,'--target',base,'--title','UNRAE Credit & Mobility — verified research archive','--notes','Private academic research archive; no public redistribution license established. SHA-256 '+hash);result=lookup()
 req(result.returncode==0,'release metadata '+tag);release=json.loads(result.stdout);assets=[x for x in release.get('assets',[]) if x.get('name')==name];req(len(assets)==1 and (source is None or len(release['assets'])==1) and not release.get('draft') and release['tag_name']==tag,'release asset inventory '+tag);asset=assets[0];req(asset['size']==size and asset.get('digest')=='sha256:'+hash and (asset_id is None or asset['id']==asset_id),'remote archive pin '+tag)
 downloaded=cache/('fresh-'+tag);downloaded.mkdir();run('gh','release','download',tag,'--repo',REPO,'--pattern',name,'--dir',downloaded);raw=downloaded/name;pin(raw,size,hash)
 return raw,dict(release_tag=tag,release_id=release['id'],asset_id=asset['id'],name=name,bytes=size,sha256=hash,fresh_download_pass=True,private_research_only=True,public_redistribution_license_established=False,base_commit=base)
def main():
 p=argparse.ArgumentParser();p.add_argument('--retry',type=Path,required=True);p.add_argument('--september',type=Path,required=True);p.add_argument('--repo',type=Path,required=True);p.add_argument('--base',required=True);p.add_argument('--handoff',type=Path,required=True);p.add_argument('--out',type=Path,required=True);q=p.parse_args();repo=q.repo.resolve();out=q.out.resolve();package=q.handoff.resolve();retry=q.retry.resolve();sept=q.september.resolve();pin(retry,RETRY[2],RETRY[3]);pin(sept,SEPT[2],SEPT[3]);out.mkdir(parents=True,exist_ok=False)
 with zipfile.ZipFile(package) as z:
  req(z.testzip() is None and set(z.namelist())==set(SCRIPTS) and len(z.namelist())==len(SCRIPTS),'handoff inventory')
  for f in SCRIPTS:req(z.read(f)==(HERE/f).read_bytes(),'handoff member '+f)
 req(output('gh','repo','view',REPO,'--json','visibility','--jq','.visibility')=='PRIVATE','private repo required');req(output('docker','info','--format','{{.OSType}}')=='linux','Linux Docker required');run('git','-C',repo,'fetch','origin','main');req(output('git','-C',repo,'rev-parse','origin/main')==q.base,'main changed; contact reviewer')
 suffix=dt.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8];branch='work/unrae-r14-s09-'+suffix;work=out/'worktree';run('git','-C',repo,'worktree','add','-b',branch,work,q.base);root=work/REL;gap=root/'gap-recovery';cp=gap/'recovery_20261130/r14_contract.json';contract=json.loads(cp.read_text(encoding='utf8'))
 req(contract['handoff_sha256']==h(package) and all(contract['scripts'][f]==h(HERE/f) for f in SCRIPTS),'frozen R14 contract');req(contract['source_archives']=={x[1]:x[3] for x in (FEB,RETRY,SEPT)},'source contract');req(h(gap/'run_unrae_r13_sql.py')==R13_HASH and h(work/SCHEMA/DDL)==DDL_HASH and len(list((work/SCHEMA).glob('[0-9][0-9][0-9]_*.sql')))==47,'prior runner and canonical migration pins')
 cache=out/'inputs';cache.mkdir();_,prior=release_archive(R3,cache,q.base);print('R14_R3_RELEASE_RETRIEVAL_PASS',flush=True)
 for f in SCRIPTS[:-1]:req(not (gap/f).exists(),'R14 script already exists '+f);shutil.copyfile(HERE/f,gap/f)
 # Verify all local inputs before publishing two new archives; no existing source overwritten.
 feb,febmeta=release_archive(FEB,cache,q.base);local=out/'prearchive';local.mkdir();a=local/RETRY[1];b=local/SEPT[1];shutil.copyfile(retry,a);shutil.copyfile(sept,b)
 pre=out/'prearchive_normalized';run(sys.executable,gap/'normalize_unrae_r14.py','--archives',feb,a,b,'--out',pre);req(all(h(pre/n)==v for n,v in contract['exports'].items()),'prearchive export mismatch');run(sys.executable,gap/'validate_unrae_r14.py','--data',pre)
 raw1,m1=release_archive(RETRY,cache,q.base,a);raw2,m2=release_archive(SEPT,cache,q.base,b);print('R14_CREDIT_RELEASE_RETRIEVAL_PASS',json.dumps([febmeta,m1,m2]),flush=True)
 data=out/'normalized';run(sys.executable,gap/'normalize_unrae_r14.py','--archives',feb,raw1,raw2,'--out',data);req(all(h(data/n)==v for n,v in contract['exports'].items()),'R14 export mismatch');run(sys.executable,gap/'validate_unrae_r14.py','--data',data);run(sys.executable,gap/'run_unrae_r14_sql.py','--data',data)
 ev=json.loads((data/'sql_integration_evidence.json').read_text(encoding='utf8'));old=json.loads((gap/'recovery_20261130/r13/sql_integration_evidence.json').read_text(encoding='utf8'))
 for k,v in old.items():
  if k not in ('runner_sha256','combined_positions','domestic_positions','lineage_rows','combined_snapshots'):req(ev[k]==v,'prior proof regression '+k)
 req(ev['domestic_positions']==62390 and ev['combined_positions']==62645 and ev['combined_snapshots']==229 and ev['lineage_rows']==62390 and ev['r14_positions']==668 and ev['r14_new_snapshots']==5 and ev['r14_sql_aggregates']==60 and ev['r14_flags']==contract['expected_flags'] and ev['r14_scopes']==contract['scope_counts'] and ev['r14_negative_checks']==3 and ev['r14_full_post_load_regression'] and not ev['r14_schema_change'] and ev['r14_exports']==contract['exports'] and ev['runner_sha256']==contract['scripts']['run_unrae_r14_sql.py'] and ev['r13_runner_sha256']==R13_HASH,'R14 SQL proof')
 for t,n,total in [('wds.source_snapshots',5,229),('wds.unrae_report_snapshots',5,229),('wds.unrae_registration_observations',668,62390)]:req(ev['r14'][t]==dict(first_load=n,second_load=0,combined=total,exact_readback_twice=True),'R14 load '+t)
 target=gap/'recovery_20261130/r14';target.mkdir(parents=True,exist_ok=False);hist=gap/'replay/history';staged=[]
 for f in sorted(data.iterdir()):
  if f.is_file():shutil.copyfile(f,target/f.name);staged.append(target/f.name)
 shutil.copyfile(HERE/SCRIPTS[-1],hist/SCRIPTS[-1]);staged.append(hist/SCRIPTS[-1]);hp=hist/'WDS_UNRAE_R14_SQL_HANDOFF.zip';shutil.copyfile(package,hp);staged.append(hp);staged.extend([gap/f for f in SCRIPTS[:-1]])
 arc=target/'fresh_release_retrieval.json';writej(arc,{'prior_r3':prior,'credit_archives':[febmeta,m1,m2],'base_commit':q.base});staged.append(arc)
 attrs=root/'.gitattributes';lines=['/gap-recovery/recovery_20261130/r14/*','/gap-recovery/recovery_20261130/r14_contract.json']+['/gap-recovery/'+f for f in SCRIPTS[:-1]]+['/gap-recovery/replay/history/'+SCRIPTS[-1],'/gap-recovery/replay/history/WDS_UNRAE_R14_SQL_HANDOFF.zip'];attrs.write_bytes(attrs.read_bytes().replace(b'\r\n',b'\n').rstrip(b'\n')+b'\n\n# R14 frozen bytes\n'+''.join(x+' -text -filter -working-tree-encoding\n' for x in lines).encode());staged.append(attrs);cp.write_bytes(cp.read_bytes().replace(b'\r\n',b'\n'));staged.append(cp)
 items=[]
 for f in staged:
  b=f.read_bytes();path=f.relative_to(work).as_posix();blob=hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest();items.append({'path':path,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':blob})
 am=target/'artifact_manifest.json';writej(am,{'base_commit':q.base,'scope':'owner real SQL candidate; independent S09 review pending','items':items});staged.append(am);run('git','-C',work,'-c','core.autocrlf=false','add','--',*[f.relative_to(work).as_posix() for f in staged])
 for x in items:req(output('git','-C',work,'rev-parse',':'+x['path'])==x['git_blob'],'index pin '+x['path'])
 run('git','-C',work,'commit','-m','test(unrae): retain R14 comparative vintages and regional credit data with SQL proof');run('git','-C',work,'push','-u','origin',branch);head=output('git','-C',work,'rev-parse','HEAD');req(output('git','-C',work,'ls-remote','origin','refs/heads/'+branch).split()[0]==head,'remote candidate SHA');print('CANDIDATE_BRANCH='+branch);print('CANDIDATE_COMMIT='+head);print('ALL_STEPS_PASS',flush=True)
if __name__=='__main__':main()
