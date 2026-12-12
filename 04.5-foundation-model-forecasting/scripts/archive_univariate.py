#!/usr/bin/env python3
"""Import six reviewed archives exactly; never import model weights."""
import argparse,hashlib,json,zipfile,subprocess
from pathlib import Path,PurePosixPath
ROOT=Path(__file__).resolve().parents[1]
PINS=[["S01","timesfm25","WDS_P45_S01_timesfm25_20261212-133334_EVIDENCE.zip","ce040bf63c23bbefe0a7d935e9787f663c2c94bd6b30cd775aa32957ded2ada5",5],["S01","timesfm30","WDS_P45_S01_timesfm30_20261212-133831_EVIDENCE.zip","72eb9bb7273cf59fe04ca77d636076efd7934b0b28bf098efbba6629667134a2",5],["S01","chronos2","WDS_P45_S01_chronos2_20261212-134456_EVIDENCE.zip","326f7855eecea6640b291df71ce835dd7213c113e00f7a178bbea5ea467496c7",5],["S02","timesfm25","WDS_P45_S02_timesfm25_20261212-133539_EVIDENCE.zip","5033068655430434925bed7a6781e7135223b232eb8019b370bb0571d425ed10",10],["S02","timesfm30","WDS_P45_S02_timesfm30_20261212-134130_EVIDENCE.zip","f2e7000caeb41d44a70d50ce19d4918ad31bedc833968ba9bbe8449ceb5c652b",10],["S02","chronos2","WDS_P45_S02_chronos2_20261212-134614_EVIDENCE.zip","41867ea6dd4f41eb45ad4c112161f325024188778176b83e7f7cc1254d41c25b",10]]
def require(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def verify(downloads):
    files={}
    for stage,model,name,pin,count in PINS:
        p=downloads/name
        require(sha(p.read_bytes())==pin,"Archive SHA mismatch "+name)
        with zipfile.ZipFile(p) as z:
            names=z.namelist()
            require(len(names)==len(set(names))==count and z.testzip() is None,"Inventory/CRC "+name)
            manifest=json.loads(z.read("manifest.json"))
            summary=json.loads(z.read("summary.json"))
            require(summary["status"]=="RUN_PASS" and summary["model"]==model and summary["stage"]==("prepare" if stage=="S01" else "benchmark") and summary["code_commit"]=="04e863adfeeac94b472adda3a961cb17d6af7d23","Summary pin "+name)
            require(set(names)=={a["path"] for a in manifest["artifacts"]}|{"manifest.json"},"Manifest inventory "+name)
            for a in manifest["artifacts"]:
                b=z.read(a["path"]);require(len(b)==a["bytes"] and sha(b)==a["sha256"],"Manifest bytes "+a["path"])
            prefix=("01-local-model-setup" if stage=="S01" else "02-univariate-zero-shot")+"/outputs/"+model+"/"
            for n in names:
                rel=PurePosixPath(n)
                require(not rel.is_absolute() and ".." not in rel.parts and "\\" not in n and rel.suffix in [".json",".csv",".txt"],"Unsafe path "+n)
                files[prefix+n]=z.read(n)
    require(len(files)==45,"Evidence file count")
    return files
def main():
    a=argparse.ArgumentParser();a.add_argument("--downloads",type=Path,required=True);a.add_argument("--verify-ref");x=a.parse_args();files=verify(x.downloads)
    if x.verify_ref:
        tree={}
        for line in subprocess.check_output(["git","-C",str(ROOT.parent),"ls-tree","-r","-z",x.verify_ref,"--",ROOT.name]).split(b"\0"):
            if not line:continue
            h,p=line.split(b"\t",1);mode,kind,oid=h.decode().split()
            if kind=="blob":tree[p.decode()]=oid
        for n,b in files.items():
            require((ROOT/n).read_bytes()==b,"Working artifact mismatch "+n)
            oid=hashlib.sha1(("blob "+str(len(b))+"\0").encode()+b).hexdigest()
            require(tree.get(ROOT.name+"/"+n)==oid,"Committed byte mismatch "+n)
        print("P45_S01_S02_COMMITTED_PASS",len(files),flush=True)
    else:
        for n,b in files.items():
            p=ROOT/n;require(p.resolve().is_relative_to(ROOT) and (not p.exists() or p.read_bytes()==b),"Existing different file "+n)
        for n,b in files.items():
            p=ROOT/n;p.parent.mkdir(parents=True,exist_ok=True)
            if not p.exists():p.write_bytes(b)
        print("P45_S01_S02_IMPORT_PASS",len(files),flush=True)
if __name__=="__main__":main()
