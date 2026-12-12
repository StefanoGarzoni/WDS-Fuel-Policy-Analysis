#!/usr/bin/env python3
"""P4-S04 mechanical delivery: verify all accepted bytes against fetched Git tree."""
import argparse,hashlib,json,subprocess
from pathlib import Path
import archive_forecast_s01 as s01
import archive_forecast_s02 as s02
import archive_forecast_s03 as s03
ROOT=Path(__file__).resolve().parents[1]
ARCHIVES=[
 (s01,"WDS_P4_S01_R2_20261212-112830_EVIDENCE.zip","p4_s01_summary"),
 (s02,"WDS_P4_S02_20261212-115529_EVIDENCE.zip","p4_s02_summary"),
 (s03,"WDS_P4_S03_20261212-124205_EVIDENCE.zip","p4_s03_summary")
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
    req(commit==git("rev-parse","HEAD").decode().strip(),"Checkout is not fetched commit")
    tree={}
    for item in git("ls-tree","-r","-z",commit,"--",ROOT.name).split(b"\0"):
        if not item:continue
        header,name=item.split(b"\t",1);mode,kind,oid=header.decode().split()
        if kind=="blob":tree[name.decode()]=oid
    checked=set();counts={"files":0,"manifests":0,"manifest_artifacts":0,"png":0,"svg":0,"chart_csv":0}
    for mod,filename,summary in ARCHIVES:
        data=mod.verify(a.downloads/filename)
        for n,b in data.items():
            dest="evidence/"+summary+".json" if n=="summary.json" else n
            req(dest not in checked,"Duplicate destination "+dest);checked.add(dest)
            req((ROOT/dest).read_bytes()==b,"Working artifact mismatch "+dest)
            req(tree.get(ROOT.name+"/"+dest)==blob(b),"Committed blob mismatch "+dest)
            counts["files"]+=1
            if n.endswith("/run_manifest.json"):
                counts["manifests"]+=1;counts["manifest_artifacts"]+=len(json.loads(b)["artifacts"])
            counts["png"]+=n.endswith(".png");counts["svg"]+=n.endswith(".svg")
            counts["chart_csv"]+="/chart_data/" in n and n.endswith(".csv")
        print("P4_ARCHIVE_COMMITTED_PASS",filename,len(data),flush=True)
    req(counts=={"files":124,"manifests":4,"manifest_artifacts":117,"png":28,"svg":28,"chart_csv":28},"Evidence census")
    print(json.dumps({"status":"P4_FORECAST_HANDOFF_PASS","commit":commit,**counts,"sql_access":False,"models_refitted":False,"scope":"retrospective archived-vintage forecasting, conditional scenarios and uncertainty; not live forecast"},indent=2))
if __name__=="__main__":main()
