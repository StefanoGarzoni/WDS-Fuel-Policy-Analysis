#!/usr/bin/env python3
"""Read only original EIA first-party official International bulk ZIP source.

Profile precisely EIA INTL.57-1-*-TBPD.{A,M} crude oil *including lease
condensate* production; do NOT label it as OPEC's own crude-only series.
"""
from __future__ import annotations
import argparse,collections,json,re,hashlib,zipfile
from pathlib import Path
R=re.compile(r"^INTL\.57-1-(.+)-TBPD\.([AM])$")
def audit(path):
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    counters=collections.Counter()
    year=collections.Counter()
    geography=collections.defaultdict(set)
    names=[]
    series=[]
    top=[]
    with zipfile.ZipFile(path) as z:
        assert z.namelist()==["INTL.txt"],z.namelist()
        with z.open("INTL.txt") as source:
            for line in source:
                counters["json_original_series"]+=1
                obj=json.loads(line)
                m=R.fullmatch(obj.get("series_id",""))
                if not m:continue
                geo,freq=m.groups()
                dates=[x[0] for x in obj["data"]]
                flags=collections.Counter(type(x[1]).__name__ for x in obj["data"])
                counters[f"selected_{freq}_series"]+=1
                counters[f"selected_{freq}_raw_cells"]+=len(dates)
                counters[f"selected_{freq}_numeric_cells"]+=sum(isinstance(x[1],(int,float)) and not isinstance(x[1],bool) for x in obj["data"])
                counters[f"selected_{freq}_null_cells"]+=sum(x[1] is None for x in obj["data"])
                counters[f"selected_{freq}_zero_cells"]+=sum(x[1]==0 for x in obj["data"] if x[1] is not None)
                geography[freq].add(geo)
                for d in dates:
                    year[f"{freq}:{d[:4]}"]+=1
                series.append({"id":obj["series_id"],"name":obj["name"],"geography":geo,"start":obj["start"],"end":obj["end"],"units":obj["units"],"count":len(dates),"flags":dict(flags),"last_updated":obj.get("last_updated")})
                if geo in ("WORL","OPEC","SAU","IRN","USA","ITA") and len(top)<20:top.append({"id":obj["series_id"],"geography":geo,"start":obj["start"],"end":obj["end"],"name":obj["name"],"samples":obj["data"][:3]})
    q={"sha256":digest,"zip_size_bytes":path.stat().st_size,"counters":dict(counters),"geography_codes":{f:sorted(v) for f,v in geography.items()},"series":series,"first_examples":top,"year_counts":dict(sorted(year.items()))}
    return q
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("file",type=Path)
    p.add_argument("--out",type=Path)
    args=p.parse_args()
    a=audit(args.file)
    print("EIA_OFFICIAL_BULK_CENSUS",json.dumps({k:a[k] for k in ("sha256","zip_size_bytes","counters","first_examples")},ensure_ascii=False))
    print("GEOGRAPHY_CENSUS",[(k,len(v),v[:20],v[-20:]) for k,v in a["geography_codes"].items()])
    print("FIRST_TEN_SOURCE_SERIES",json.dumps(a["series"][:10]))
    if args.out:args.out.write_text(json.dumps(a,indent=2)+"\n")
