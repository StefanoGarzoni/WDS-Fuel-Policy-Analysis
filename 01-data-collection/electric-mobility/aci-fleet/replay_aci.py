#!/usr/bin/env python3
"""Reproduce the ACI frozen extraction on Linux with Python 3.11, xlrd==2.0.2 and libarchive.so.13."""
import argparse,subprocess,sys,json,hashlib,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent
def run(name,*args):
 path=HERE/name
 if not path.exists(): path=HERE/'gap-recovery'/name
 subprocess.run([sys.executable,str(path),*map(str,args)],check=True)
def main():
 p=argparse.ArgumentParser();p.add_argument('--archives',nargs=3,type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();base,rec,early=[x.resolve() for x in a.archives];out=a.out.resolve();out.mkdir(parents=True,exist_ok=False);v=out/'verified';t=out/'territorial';f=out/'full';e=out/'export'
 run('profile_recovered.py','--base',base,'--recovery',rec,'--out',v)
 run('profile_core_fuels.py','--base',base,'--out',v)
 run('profile_istat_tax.py','--archive',early,'--out',v)
 run('profile_territorial.py','--base',base,'--out',t)
 run('profile_legacy_copert.py','--base',base,'--out',t)
 run('prepare_aci_full.py','--base',base,'--recovery',rec,'--out',f)
 run('build_aci_sql_exports.py','--source',f,'--verified',v,'--territorial',t,'--out',e)
 run('finish_aci_exports.py','--base',base,'--early',early,'--source',f,'--exports',e)
 run('repair_aci_matrices.py','--base',base,'--source',f,'--exports',e)
 run('check_aci_ods.py','--base',base,'--out',e)
 run('verify_aci_exports.py','--source',f,'--exports',e)
 data=out/'data';data.mkdir()
 for src,dst in [(f/'aci_source_rows.csv.gz','aci_source_rows.csv.gz'),(f/'aci_sheets.csv','aci_sheets.csv'),(e/'aci_matrix_rows_final.csv.gz','aci_matrix_rows.csv.gz'),(e/'aci_vehicle_fleet_final.csv','aci_vehicle_fleet_final.csv'),(e/'aci_snapshots_final.csv','aci_snapshots_final.csv')]:shutil.copyfile(src,data/dst)
 manifest=json.loads((HERE/'processed/sql_candidate_manifest.json').read_text(encoding='utf8'))
 for n,h in manifest['exports'].items():
  with (data/n).open('rb') as stream: actual=hashlib.file_digest(stream,'sha256').hexdigest()
  if actual!=h:raise RuntimeError('Frozen export differs (check Python/zlib versions): '+n)
 (data/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf8');print('ACI_REPLAY_HASH_PASS',flush=True)
if __name__=='__main__':main()
