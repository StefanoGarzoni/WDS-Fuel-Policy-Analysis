#!/usr/bin/env python3
"""Publish exact reviewed P3-S04 artifacts from the fixed-PC evidence ZIP."""
import argparse,hashlib,json,zipfile
from pathlib import Path,PurePosixPath
PIN="8af2584f206e2d5b3d0d657aafa381a647df657c3a7563b1d3667eded3086fdf"
ROOT=Path(__file__).resolve().parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def req(ok,msg):
    if not ok:raise RuntimeError(msg)
def verify(path):
    req(sha(path.read_bytes())==PIN,"Accepted ZIP hash mismatch")
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        req(len(names)==len(set(names))==64 and z.testzip() is None,"ZIP inventory/CRC")
        summary=json.loads(z.read("summary.json"))
        req(summary["status"]=="RUN_PASS" and summary["commit"]=="360ff9f57f48b0166798b910c02dd1014dd90e9d","Summary pin")
        covered={"summary.json"}
        for n in names:
            p=PurePosixPath(n)
            req(not p.is_absolute() and ".." not in p.parts and "\\" not in n,"Unsafe path")
            if n.endswith("/run_manifest.json"):
                m=json.loads(z.read(n));prefix=n.rsplit("/outputs/",1)[0]
                req(m["status"]=="RUN_PASS","Manifest status")
                covered.add(n)
                for a in m["artifacts"]:
                    f=prefix+"/"+a["path"];b=z.read(f)
                    req(f not in covered and len(b)==a["bytes"] and sha(b)==a["sha256"],"Manifest pin "+f)
                    covered.add(f)
        req(covered==set(names),"Uncovered archive entries")
        return {n:z.read(n) for n in names}
def main():
    p=argparse.ArgumentParser();p.add_argument("--archive",required=True,type=Path);x=p.parse_args()
    data=verify(x.archive)
    paths={}
    for n,b in data.items():
        name="market-common/evidence/p3_s04_summary.json" if n=="summary.json" else n
        req(name.startswith(("market-common/","06-machine-learning/market/A06.")),"Unexpected destination "+name)
        target=ROOT/name;req(target.resolve().is_relative_to(ROOT),"Unsafe destination")
        req(not target.exists() or target.read_bytes()==b,"Existing different file "+name)
        paths[target]=b
    for target,b in paths.items():
        target.parent.mkdir(parents=True,exist_ok=True)
        if not target.exists():target.write_bytes(b)
    print("P3_S04_ARCHIVE_IMPORT_PASS",len(paths),flush=True)
if __name__=="__main__":main()
