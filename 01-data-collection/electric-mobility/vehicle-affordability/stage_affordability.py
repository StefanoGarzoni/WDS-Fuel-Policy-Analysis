#!/usr/bin/env python3
"""Stage exactly the frozen affordability artifacts, verifying index byte readback."""
import argparse, hashlib, json, subprocess
from pathlib import Path
PREFIX='01-data-collection/electric-mobility/vehicle-affordability/'
DDL='01-data-collection/database/schema/045_iea_affordability.sql'
MANIFEST=PREFIX+'processed/s06_artifact_manifest.json'

def git(repo,*args):
 return subprocess.check_output(['git','-C',str(repo),*args])
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--worktree',type=Path,required=True);p.add_argument('--paths',type=Path,required=True);a=p.parse_args();paths=json.loads(a.paths.read_text(encoding='utf8'));assert isinstance(paths,list) and len(paths)==len(set(paths));assert all(x.startswith(PREFIX) or x==DDL for x in paths);assert all('..' not in Path(x).parts for x in paths);assert not git(a.worktree,'diff','--cached','--name-only').strip(),'Unexpected previously staged changes'
 items=[]
 for path in paths:
  b=(a.worktree/path).read_bytes();git(a.worktree,'add','-f','--',path);actual=git(a.worktree,'show',':'+path)
  # Canonical DDL may have LF attributes; this candidate is authored LF.
  assert actual==b, 'Index byte mismatch: '+path
  items.append(dict(path=path,bytes=len(b),sha256=sha(b),git_blob=hashlib.sha1(('blob %d\0'%len(b)).encode()+b).hexdigest()))
 manifest={'scope':'S06/S07 candidate assets; original archive manifest unchanged, SQL evidence pending independent review','items':items}
 b=(json.dumps(manifest,indent=2,sort_keys=True)+'\n').encode();(a.worktree/MANIFEST).write_bytes(b);git(a.worktree,'add','-f','--',MANIFEST);assert git(a.worktree,'show',':'+MANIFEST)==b,'manifest index byte mismatch'
 staged=git(a.worktree,'diff','--cached','--name-only','-z').decode().split('\0');assert set(x for x in staged if x)<=set(paths+[MANIFEST]),'Unexpected staged path';print('AFFORDABILITY_INDEX_PASS',len(items),flush=True)
if __name__=='__main__':main()
