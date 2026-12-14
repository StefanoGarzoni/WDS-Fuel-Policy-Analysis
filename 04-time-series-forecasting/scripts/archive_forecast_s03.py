#!/usr/bin/env python3
"""Publish exact reviewed P4-S03 archive without changing its bytes."""
import argparse,hashlib,json,zipfile
from pathlib import Path,PurePosixPath
PIN="5c02a18295bdfae040c3dac8e2e4e18edb54fc0ceb765771ad6b2403c13a53c7"
ROOT=Path(__file__).resolve().parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def req(ok,msg):
    if not ok:raise RuntimeError(msg)
def verify(path):
    req(sha(path.read_bytes())==PIN,"Accepted P4-S03 ZIP SHA mismatch")
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        req(len(names)==len(set(names))==52 and z.testzip() is None,"ZIP inventory/CRC")
        summary=json.loads(z.read("summary.json"))
        req(summary["status"]=="RUN_PASS" and summary["commit"]=="f7d051a84721986149083b356c29006df1029a6c","Summary pin")
        covered={"summary.json"}
        for n in names:
            p=PurePosixPath(n)
            req(not p.is_absolute() and ".." not in p.parts and "\\" not in n,"Unsafe path")
            if n.endswith("/run_manifest.json"):
                m=json.loads(z.read(n));prefix=n.rsplit("/outputs/",1)[0]
                req(m["status"]=="RUN_PASS","Manifest status");covered.add(n)
                for a in m["artifacts"]:
                    f=prefix+"/"+a["path"];b=z.read(f)
                    req(f not in covered and len(b)==a["bytes"] and sha(b)==a["sha256"],"Manifest pin "+f)
                    covered.add(f)
        req(covered==set(names),"Uncovered archive entries")
        return {n:z.read(n) for n in names}
def main():
    p=argparse.ArgumentParser();p.add_argument("--archive",required=True,type=Path);x=p.parse_args()
    data=verify(x.archive);paths={}
    for n,b in data.items():
        name="evidence/p4_s03_summary.json" if n=="summary.json" else n
        req(name.startswith(("evidence/","03-forecast-robustness/","04-dynamic-scenarios/")),"Unexpected destination "+name)
        target=ROOT/name;req(target.resolve().is_relative_to(ROOT),"Unsafe destination")
        req(not target.exists() or target.read_bytes()==b,"Existing different file "+name);paths[target]=b
    for target,b in paths.items():
        target.parent.mkdir(parents=True,exist_ok=True)
        if not target.exists():target.write_bytes(b)
    print("P4_S03_ARCHIVE_IMPORT_PASS",len(paths),flush=True)
if __name__=="__main__":main()
