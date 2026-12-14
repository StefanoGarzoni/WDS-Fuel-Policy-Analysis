#!/usr/bin/env python3
"""Verify every accepted archive against local files and the committed Git tree."""
import argparse,hashlib,json,subprocess
from pathlib import Path
import archive_s01 as s01
import archive_s02 as s02
import archive_s02b as s02b
import archive_s03 as s03
import archive_s04 as s04
import archive_s05 as s05
ROOT=Path(__file__).resolve().parents[1]
ARCHIVES=[
 (s01,"WDS_P3_S01_R2_20261211-192549_EVIDENCE.zip","p3_s01_r2_summary"),
 (s02,"WDS_P3_S02_20261211-201420_EVIDENCE.zip","p3_s02_summary"),
 (s02b,"WDS_P3_S02B_R3_20261211-204346_EVIDENCE.zip","p3_s02b_r3_summary"),
 (s03,"WDS_P3_S03_20261211-210248_EVIDENCE.zip","p3_s03_summary"),
 (s04,"WDS_P3_S04_20261211-212730_EVIDENCE.zip","p3_s04_summary"),
 (s05,"WDS_P3_S05_20261211-214454_EVIDENCE.zip","p3_s05_summary")
]
def req(ok,msg):
    if not ok:raise RuntimeError(msg)
def git(*args):
    return subprocess.check_output(["git","-C",str(ROOT.parent),*args])
def blob(b):
    return hashlib.sha1(("blob "+str(len(b))+"\0").encode()+b).hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument("--downloads",type=Path,required=True);p.add_argument("--ref",default="HEAD");a=p.parse_args()
    req(git("rev-parse","--show-object-format").strip()==b"sha1","Git object format")
    req(not git("status","--porcelain"),"Working tree not clean")
    commit=git("rev-parse",a.ref).decode().strip()
    tree={}
    for item in git("ls-tree","-r","-z",commit,"--",ROOT.name).split(b"\0"):
        if not item:continue
        header,name=item.split(b"\t",1);mode,kind,oid=header.decode().split()
        if kind=="blob":tree[name.decode()]=oid
    checked=set();counts={"files":0,"manifests":0,"manifest_artifacts":0,"png":0,"svg":0,"chart_csv":0}
    for mod,filename,summary in ARCHIVES:
        data=mod.verify(a.downloads/filename)
        for n,b in data.items():
            dest="market-common/evidence/"+summary+".json" if n=="summary.json" else n
            req(dest not in checked,"Duplicate destination "+dest);checked.add(dest)
            req((ROOT/dest).read_bytes()==b,"Working artifact mismatch "+dest)
            req(tree.get(ROOT.name+"/"+dest)==blob(b),"Committed blob mismatch "+dest)
            counts["files"]+=1
            if n.endswith("/run_manifest.json"):
                counts["manifests"]+=1;counts["manifest_artifacts"]+=len(json.loads(b)["artifacts"])
            counts["png"]+=n.endswith(".png");counts["svg"]+=n.endswith(".svg")
            counts["chart_csv"]+="/chart_data/" in n and n.endswith(".csv")
        print("ARCHIVE_COMMITTED_PASS",filename,len(data),flush=True)
    req(counts=={"files":610,"manifests":28,"manifest_artifacts":576,"png":125,"svg":125,"chart_csv":125},"Aggregate evidence census")
    print(json.dumps({"status":"MARKET_ARTIFACT_HANDOFF_PASS","commit":commit,**counts,"sql_access":False,"scientific_scope":"reviewed scoped baseline/extension; joint synthesis and semantic validation pending"},indent=2))
if __name__=="__main__":main()
