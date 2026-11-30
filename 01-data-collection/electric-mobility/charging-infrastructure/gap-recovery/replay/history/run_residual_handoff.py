#!/usr/bin/env python3
"""Publish exact selected residual extraction and real SQL evidence to candidate only."""
import argparse,datetime as dt,hashlib,json,shutil,subprocess,sys,tempfile,uuid
from pathlib import Path
HERE=Path(__file__).resolve().parent
D='01-data-collection/electric-mobility/charging-infrastructure';G=D+'/gap-recovery';E=G+'/recovery_20261130';R=E+'/residual';DDL='01-data-collection/database/schema/046_eafo_companion_precision.sql'
def sha(b):return hashlib.sha256(b).hexdigest()
def req(x,m):
 if not x:raise ValueError(m)
def run(*args):subprocess.run([str(x) for x in args],check=True)
def git(repo,*args):return subprocess.check_output(['git','-C',str(repo),*args])
def main():
 a=argparse.ArgumentParser();a.add_argument('--repo',type=Path,required=True);a.add_argument('--base',required=True);a.add_argument('--handoff',type=Path,required=True);a.add_argument('--out',type=Path,required=True);q=a.parse_args();repo=q.repo.resolve();out=q.out.resolve();req(not out.exists(),'output exists');req(q.handoff.is_file(),'handoff missing')
 import fitz
 req(fitz.VersionBind=='1.26.7','install PyMuPDF 1.26.7 in executing Python')
 req(subprocess.check_output(['docker','info','--format','{{.OSType}}'],text=True).strip()=='linux','Docker Linux required')
 run('git','-C',repo,'fetch','origin','main');req(git(repo,'rev-parse','origin/main').decode().strip()==q.base,'main changed; review before running');stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8];branch='work/eafo-residual-s09-'+stamp;work=Path(tempfile.gettempdir())/('WDS_EAFO_RESIDUAL_'+stamp);run('git','-C',repo,'worktree','add','-b',branch,work,q.base)
 contract=json.loads((HERE/'residual_contract.json').read_text(encoding='utf8'));req(contract==json.loads((work/E/'residual_contract.json').read_text(encoding='utf8')),'contract mismatch')
 files={G+'/normalize_eafo_residual.py':HERE/'normalize_eafo_residual.py',G+'/run_eafo_residual_sql.py':HERE/'run_eafo_residual_sql.py',G+'/replay/history/run_residual_handoff.py':Path(__file__),G+'/replay/history/WDS_EAFO_RESIDUAL_SQL_HANDOFF.zip':q.handoff}
 for path,src in files.items():
  dst=work/path;req(not dst.exists(),'refuse overwrite '+path);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst)
 req(sha((work/G/'normalize_eafo_residual.py').read_bytes())==contract['normalizer_sha256'],'normalizer hash');req(sha((work/G/'run_eafo_residual_sql.py').read_bytes())==contract['runner_sha256'],'runner hash')
 run(sys.executable,work/G/'run_eafo_residual_sql.py','--repo',work,'--out',out,'--ddl',work/DDL)
 proof=json.loads((out/'sql_integration_evidence.json').read_text());req(proof['residual_mutation_rollback'] and proof['quarterly_view_full_regression'] and proof['residual_comparison']['pdf_2025_equal_workbook']==27,'proof missing')
 for n,h in contract['exports'].items():req(sha((out/'residual'/n).read_bytes())==h,'export hash '+n)
 extras={R+'/'+n:out/'residual'/n for n in contract['exports']};extras.update({R+'/comparison.json':out/'residual_comparison.json',R+'/sql_integration_evidence.json':out/'sql_integration_evidence.json'})
 for path,src in extras.items():
  dst=work/path;req(not dst.exists(),'refuse overwrite '+path);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst)
 files.update(extras);attrs=work/D/'.gitattributes';attrs.write_bytes(attrs.read_bytes().replace(b'\r\n',b'\n')+('\n# Residual immutable artifacts\n'+''.join('"/'+path[len(D)+1:]+'" -text -filter -working-tree-encoding\n' for path in files if path.endswith(('.csv','.zip')))).encode());paths=list(files)+[D+'/.gitattributes'];run('git','-C',work,'add','--',*paths);items=[]
 for path in paths+[E+'/residual_contract.json']:
  b=git(work,'show',':'+path);local=(work/path).read_bytes();req(b==local,'index mismatch '+path);blob=git(work,'rev-parse',':'+path).decode().strip();req(blob==hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest(),'blob mismatch');items.append(dict(path=path,bytes=len(b),sha256=sha(b),git_blob=blob))
 manifest=R+'/artifact_manifest.json';(work/manifest).write_bytes((json.dumps({'base_commit':q.base,'scope':'selected residual SQL candidate; review pending','items':items},sort_keys=True,indent=2)+'\n').encode());run('git','-C',work,'add','--',manifest);req(set(git(work,'diff','--cached','--name-only','-z').decode().strip('\0').split('\0'))==set(paths+[manifest]),'unexpected staged files');print('RESIDUAL_INDEX_PASS',len(items),flush=True);run('git','-C',work,'commit','-m','test(eafo): preserve selected residual extraction and joint SQL proof');run('git','-C',work,'push','-u','origin',branch);print('CANDIDATE_BRANCH='+branch);print('CANDIDATE_COMMIT='+git(work,'rev-parse','HEAD').decode().strip());print('ALL_STEPS_PASS',flush=True)
if __name__=='__main__':main()
