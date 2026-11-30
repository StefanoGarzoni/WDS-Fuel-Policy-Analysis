#!/usr/bin/env python3
"""Run and preserve real EAFO extension proof on an isolated candidate branch."""
import argparse,datetime as dt,hashlib,json,os,shutil,subprocess,sys,tempfile,uuid
from pathlib import Path
HERE=Path(__file__).resolve().parent
D='01-data-collection/electric-mobility/charging-infrastructure';G=D+'/gap-recovery';E=G+'/recovery_20261130';DDL='01-data-collection/database/schema/046_eafo_companion_precision.sql'
def sha(b):return hashlib.sha256(b).hexdigest()
def req(ok,msg):
 if not ok:raise ValueError(msg)
def run(*args):subprocess.run([str(x) for x in args],check=True)
def git(repo,*args):return subprocess.check_output(['git','-C',str(repo),*args])
def main():
 a=argparse.ArgumentParser();a.add_argument('--repo',type=Path,required=True);a.add_argument('--base',required=True);a.add_argument('--handoff',type=Path,required=True);a.add_argument('--out',type=Path,required=True);q=a.parse_args();repo=q.repo.resolve();out=q.out.resolve();req(not out.exists(),'output exists');req(q.handoff.is_file(),'handoff missing')
 run('git','-C',repo,'fetch','origin','main');req(git(repo,'rev-parse','origin/main').decode().strip()==q.base,'remote main changed; review before running')
 stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8];branch='work/eafo-extension-s09-'+stamp;work=Path(tempfile.gettempdir())/('WDS_EAFO_EXT_'+stamp);run('git','-C',repo,'worktree','add','-b',branch,work,q.base)
 contract=json.loads((work/E/'extension_contract.json').read_text(encoding='utf8'));req(contract==json.loads((HERE/'extension_contract.json').read_text(encoding='utf8')),'remote contract differs');req(sha((HERE/'run_eafo_extension_sql.py').read_bytes())==contract['runner_sha256'],'runner hash');req(sha((HERE/'046_eafo_companion_precision.sql').read_bytes())==contract['ddl_sha256'],'DDL hash')
 run(sys.executable,HERE/'run_eafo_extension_sql.py','--repo',work,'--out',out,'--ddl',HERE/'046_eafo_companion_precision.sql');proof=json.loads((out/'sql_integration_evidence.json').read_text(encoding='utf8'));req(proof['quarterly_view_full_regression'] and proof['share_mutation_rollback'] and proof['precision']==[38,20],'SQL evidence missing')
 files={G+'/normalize_eafo_extension.py':HERE/'normalize_eafo_extension.py',G+'/run_eafo_extension_sql.py':HERE/'run_eafo_extension_sql.py',G+'/replay/history/run_extension_handoff.py':Path(__file__),G+'/replay/history/WDS_EAFO_R3_EXTENSION_SQL_HANDOFF.zip':q.handoff,DDL:HERE/'046_eafo_companion_precision.sql',E+'/extension/comparison.json':out/'comparison.json',E+'/extension/sql_integration_evidence.json':out/'sql_integration_evidence.json'}
 files.update({E+'/extension/'+n:out/'extension'/n for n in contract['exports']})
 for path,src in files.items():
  dst=work/path;req(not dst.exists(),'refusing overwrite '+path);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst)
 attrs=work/D/'.gitattributes';raw=attrs.read_bytes().replace(b'\r\n',b'\n');extra='\n# R3 extension immutable artifacts\n'+''.join('"/'+path[len(D)+1:]+'" -text -filter -working-tree-encoding\n' for path in files if path.endswith(('.csv','.zip')));attrs.write_bytes(raw+extra.encode());paths=list(files)+[D+'/.gitattributes'];run('git','-C',work,'add','--',*paths)
 items=[]
 for path in paths+[E+'/extension_contract.json']:
  raw=git(work,'show',':'+path);local=(work/path).read_bytes();req(raw==local,'index byte mismatch '+path);blob=git(work,'rev-parse',':'+path).decode().strip();req(blob==hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest(),'index blob mismatch');items.append(dict(path=path,bytes=len(raw),sha256=sha(raw),git_blob=blob))
 manifest=E+'/extension/artifact_manifest.json';(work/manifest).write_bytes((json.dumps({'scope':'owner extension SQL candidate; independent S09 review pending','base_commit':q.base,'items':items},indent=2,sort_keys=True)+'\n').encode());run('git','-C',work,'add','--',manifest);expected=set(paths+[manifest]);staged=set(git(work,'diff','--cached','--name-only','-z').decode().strip('\0').split('\0'));req(staged==expected,'unexpected staged changes');print('EAFO_EXTENSION_INDEX_PASS',len(items),flush=True)
 run('git','-C',work,'commit','-m','test(eafo): preserve native R3 extension and joint SQL regression evidence');run('git','-C',work,'push','-u','origin',branch);head=git(work,'rev-parse','HEAD').decode().strip();print('CANDIDATE_BRANCH='+branch);print('CANDIDATE_COMMIT='+head);print('LOCAL_EVIDENCE='+str(out));print('ALL_STEPS_PASS',flush=True)
if __name__=='__main__':main()
