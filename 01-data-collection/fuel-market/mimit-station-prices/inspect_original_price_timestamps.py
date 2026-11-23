#!/usr/bin/env python3
"""Source-only exact MIMIT date-format and conflicting-key investigation."""
import argparse,collections,hashlib,json,re,sys
from datetime import datetime
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"mimit-station-registry"))
from profile_joint_2019q1 import csv_members,PRICE_HEADER
def inspect(path,pin):
    with path.open("rb") as f:sha=hashlib.file_digest(f,"sha256").hexdigest()
    if sha!=pin:raise ValueError("Original MIMIT source hash mismatch")
    bad=collections.Counter();good=collections.Counter();samples={};collisions=[];counts=collections.Counter()
    for day,member,rows,meta,entry in csv_members(path,PRICE_HEADER):
        if rows is None:continue
        known={}
        for row in rows:
            if len(row)!=5:continue
            counts["source_5field_records"]+=1
            station,label,price,mode,dt=row
            if dt:
                try:
                    datetime.strptime(dt,"%d/%m/%Y %H:%M:%S")
                    good["strict_date"]+=1
                except ValueError:
                    counts["rejected_original_timestamps"]+=1
                    shape=re.sub(r"[0-9]","D",dt)
                    shape=re.sub(r"[a-zA-Z]","a",shape)
                    if len(shape)>90:shape=shape[:90]+"..."
                    bad[shape]+=1
                    if len(samples.setdefault(shape,[]))<4:
                        candidates={}
                        for fmt in ("%d/%m/%Y %H:%M","%Y-%m-%d %H:%M:%S","%d/%m/%Y %H.%M.%S"):
                            try:datetime.strptime(dt.strip(),fmt);candidates[fmt]=True
                            except ValueError:pass
                        try:datetime.strptime(dt.strip(),"%d/%m/%Y %H:%M:%S");candidates["trimmed_standard"]=True
                        except ValueError:pass
                        samples[shape].append({"day":day.isoformat(),"line":rows.line_num,
                            "station":station,"value":dt[:250],"price":price,"alternate_valid_formats":candidates})
            key=(station,label,mode)
            prev=known.get(key)
            if prev and prev[0]!=tuple(row):
                counts["conflicting_price_key_extra_occurrences"]+=1
                if len(collisions)<16:
                    collisions.append({"day":day.isoformat(),"key":key,"first_line":prev[1],
                        "first_row":list(prev[0]),"second_line":rows.line_num,"second_row":row})
            if prev is None:known[key]=(tuple(row),rows.line_num)
    return {"status":"S05 SOURCE FORENSICS ONLY, NO REPAIRS","archive":path.name,
       "original_source_sha256":sha,"counts":dict(counts),"strict_date":dict(good),
       "nonstandard_timestamp_shapes":dict(bad.most_common(40)),
       "bounded_original_date_examples":samples,"bounded_conflicting_key_examples":collisions}
if __name__=="__main__":
    a=argparse.ArgumentParser()
    a.add_argument("--archive",type=Path,required=True)
    a.add_argument("--sha",required=True)
    a.add_argument("--output",type=Path,required=True)
    args=a.parse_args()
    report=inspect(args.archive,args.sha)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    small={"archive":report["archive"],"counts":report["counts"],
       "shapes":report["nonstandard_timestamp_shapes"],
       "date_examples":{k:v[:2] for k,v in list(report["bounded_original_date_examples"].items())[:18]},
       "conflicts":report["bounded_conflicting_key_examples"][:6]}
    print("MIMIT_ORIGINAL_DATE_FORENSICS",json.dumps(small,ensure_ascii=False)[:20000])
