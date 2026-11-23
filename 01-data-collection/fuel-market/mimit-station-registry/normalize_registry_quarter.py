#!/usr/bin/env python3
"""S06 MIMIT historical registry complete original-quarter normalization.

Source provenance: exact source TAR SHA-256 + original member SHA and physical row.
Full daily station snapshots, including all 10 source columns, unique by station/day.
No guessed repairs, imputed days, or replacements of immutable originals.
"""
from __future__ import annotations
import argparse,collections,csv,gzip,hashlib,io,json
from decimal import Decimal,ROUND_HALF_EVEN,InvalidOperation
from pathlib import Path
from profile_joint_2019q1 import csv_members,REGISTRY_HEADER
from s05_validate_recovery import recover

SOURCE_ID="FUEL_MARKET__MIMIT_STATION_REGISTRY"
COLS=("source_id","source_snapshot_sha256","archive_member","snapshot_date","station_id",
      "source_manager","source_brand","source_station_type","source_station_name",
      "source_address","source_municipality","source_province","source_latitude",
      "source_longitude","latitude","longitude","coordinate_anomaly",
      "original_csv_line","source_reconstruction_rule","source_member_sha256")
# Manager text is unrestricted in the original MIMIT source, so SQL migration 024
# stores this field NVARCHAR(MAX), not a truncating NVARCHAR(300).
MAX_LEN={"archive_member":260,"source_brand":160,"source_station_type":120,
         "source_station_name":350,"source_address":500,"source_municipality":180,
         "source_province":10,"source_latitude":64,"source_longitude":64}
FIELDS=("source_manager","source_brand","source_station_type","source_station_name",
        "source_address","source_municipality","source_province","source_latitude",
        "source_longitude")
UNIT=Decimal("0.000000000000001")
def geo(s,lo,hi):
    try:
        n=Decimal(s)
        if not n.is_finite() or not lo<=n<=hi:return "",True,False
        v=n.quantize(UNIT,rounding=ROUND_HALF_EVEN)
        if abs(v)>=Decimal(10000):return "",True,False
        return format(v,"f"),False,(v!=n)
    except (ValueError,InvalidOperation):return "",True,False

def emit(archive,pin,out_csv,qa_file,quarantine_file):
    if len({out_csv.resolve(),qa_file.resolve(),quarantine_file.resolve()})!=3:
        raise ValueError("Output paths must differ")
    with archive.open("rb") as fd:sha=hashlib.file_digest(fd,"sha256").hexdigest()
    if sha!=pin.lower():raise ValueError("Original MIMIT source SHA-256 mismatch")
    for p in (out_csv,qa_file,quarantine_file):p.parent.mkdir(parents=True,exist_ok=True)
    counts=collections.Counter()
    by_rule=collections.Counter()
    max_widths=collections.Counter()
    overflows=collections.Counter()
    nonempty_days=set()
    missing_days=[]
    duplicates={}
    last_days={}
    # Destinations are temporary until validation succeeds.
    temp_csv=out_csv.with_suffix(out_csv.suffix+".partial")
    temp_bad=quarantine_file.with_suffix(quarantine_file.suffix+".partial")
    try:
        with temp_csv.open("wb") as raw, temp_bad.open("wb") as evidence:
          with gzip.GzipFile(fileobj=raw,mode="wb",filename="",mtime=0) as compressed, gzip.GzipFile(fileobj=evidence,mode="wb",filename="",mtime=0) as qgz:
           with io.TextIOWrapper(compressed,encoding="utf-8",newline="") as dest, io.TextIOWrapper(qgz,encoding="utf-8",newline="\n") as rejected:
            writer=csv.writer(dest,lineterminator="\n");writer.writerow(COLS)
            for day,member,rows,pre,entry in csv_members(archive,REGISTRY_HEADER):
                date=day.isoformat()
                counts["original_members"]+=1
                if rows is None:
                    counts["original_members_without_data"]+=1
                    missing_days.append({"date":date,"member":member,"source_status":entry["data_status"],"member_sha256":entry["csv_sha256"]})
                    continue
                prev=last_days.get(date)
                if prev is not None:
                    if prev!=entry["csv_sha256"]:raise ValueError("Conflicting daily TAR entries "+date)
                    counts["identical_duplicate_tar_members"]+=1
                    continue
                last_days[date]=entry["csv_sha256"]
                nonempty_days.add(date)
                keys={}
                for fields in rows:
                    if not fields:continue
                    counts["source_rows"]+=1
                    line=rows.line_num
                    clean,rule,reversible=recover(fields,entry["csv_delimiter"])
                    by_rule[rule]+=1
                    if clean is None:
                        counts["quarantined_rows"]+=1
                    else:
                        key=clean[0]
                        if key in keys:
                            if tuple(clean)!=keys[key]:
                                raise ValueError("Conflicting original station-day rows at "+date+" ID "+key)
                            rule="identical_station_day_duplicate"
                            counts["duplicate_exact_rows"]+=1
                        else:
                            keys[key]=tuple(clean)
                            counts["normalized_rows"]+=1
                            if rule!="source_complete":counts["recovered_rows"]+=1
                            lat,badlat,roundlat=geo(clean[8],Decimal(35),Decimal("48.5"))
                            lon,badlon,roundlon=geo(clean[9],Decimal(6),Decimal(20))
                            anomaly=int(badlat or badlon)
                            counts["geo_flagged_rows"]+=anomaly
                            counts["geo_rounded_rows"]+=int(roundlat or roundlon)
                            out=(SOURCE_ID,sha,member,date,key,*clean[1:],lat,lon,anomaly,line,rule,entry["csv_sha256"])
                            if len(out)!=len(COLS):raise AssertionError("Bad canonical row mapping")
                            for col,value in zip(COLS,out):
                                max_widths[col]=max(max_widths[col],len(str(value)))
                                if col in MAX_LEN and len(str(value))>MAX_LEN[col]:overflows[col]+=1
                            writer.writerow(out)
                    if rule!="source_complete":
                        record={"original_archive_sha256":sha,"daily_member_sha256":entry["csv_sha256"],
                             "archive_member":member,"date":date,"csv_line":line,
                             "source_fields":fields,"normalized_fields":clean,
                             "disposition":rule,"delimiter_reconstruction_reversible":reversible}
                        rejected.write(json.dumps(record,ensure_ascii=False)+"\n")
            if counts["source_rows"]!=counts["normalized_rows"]+counts["duplicate_exact_rows"]+counts["quarantined_rows"]:
                raise ValueError("S06 original source row conservation invariant violated")
            if counts["normalized_rows"]==0:raise ValueError("No usable original observations")
        if sum(overflows.values())>0:
            raise ValueError("Original text exceeds SQL column limits; do not truncate: "+str(overflows))
        temp_csv.replace(out_csv)
        temp_bad.replace(quarantine_file)
    finally:
        temp_csv.unlink(missing_ok=True);temp_bad.unlink(missing_ok=True)
    result={"stage":"S06 source-normalized original MIMIT quarter; S07–S09 NOT VERIFIED",
            "source_archive_sha256":sha,"source_archive_name":archive.name,"source_id":SOURCE_ID,
            "counts":dict(sorted(counts.items())),"rules":dict(sorted(by_rule.items())),
            "max_source_field_length":dict(sorted(max_widths.items())),"sql_field_width_excess":dict(overflows),
            "days_without_usable_source_records":missing_days,
            "usable_source_days":len(nonempty_days),
            "normalized_csv_sha256":hashlib.sha256(out_csv.read_bytes()).hexdigest(),
            "source_anomaly_ledger_sha256":hashlib.sha256(quarantine_file.read_bytes()).hexdigest(),
            "source_original_mutated":False}
    qa_file.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("MIMIT_REGISTRY_S06_QA",json.dumps({"archive":archive.name,"counts":result["counts"],"rules":result["rules"],"max_field":result["max_source_field_length"],"csv_sha":result["normalized_csv_sha256"]},ensure_ascii=False))
    return result

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--archive",type=Path,required=True)
    ap.add_argument("--expected-sha256",required=True)
    ap.add_argument("--out-csv",type=Path,required=True)
    ap.add_argument("--qa",type=Path,required=True)
    ap.add_argument("--quarantine",type=Path,required=True)
    x=ap.parse_args()
    emit(x.archive,x.expected_sha256,x.out_csv,x.qa,x.quarantine)
