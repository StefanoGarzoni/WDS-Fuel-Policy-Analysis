#!/usr/bin/env python3
"""Read-only, SHA-pinned S05 audit of ALL original MIMIT historical price labels.
Every anomalous source row remains in an exact source-member-backed evidence ledger.
Never invent missing records or modify any original TAR archive.
"""
import argparse,collections,gzip,hashlib,io,json,sys
from datetime import datetime
from decimal import Decimal,InvalidOperation
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"mimit-station-registry"))
from profile_joint_2019q1 import csv_members,PRICE_HEADER

def digest(path):
    with path.open("rb") as fd:return hashlib.file_digest(fd,"sha256").hexdigest()

def parse_original_communication(value):
    """Recognize actual published precisions; never invent midnight for date-only values."""
    if not value:return "missing",""
    for fmt,kind in (("%d/%m/%Y %H:%M:%S","second"),
                     ("%Y-%m-%d %H:%M:%S","second_iso"),
                     ("%d/%m/%Y","date_only")):
        try:
            dt=datetime.strptime(value.strip(),fmt)
            return kind,(dt.date().isoformat() if kind=="date_only" else dt.isoformat(sep=" "))
        except ValueError:continue
    return "invalid",""

def classify(row):
    if len(row)!=5:return "malformed_source_field_count",None
    station,label,price,mode,communicated=row
    if not station.isdigit() or int(station)<=0:return "invalid_original_station_id",None
    if not label:return "empty_original_fuel_label",None
    if mode not in ("0","1"):return "invalid_original_self_mode",None
    try:
        amount=Decimal(price)
        if not amount.is_finite() or not 0<=amount<=100:return "out_of_range_original_price",None
        if amount.as_tuple().exponent < -3:return "unrepresentable_original_price_precision",None
    except (ValueError,InvalidOperation):
        return "invalid_original_price",None
    if parse_original_communication(communicated)[0]=="invalid":
        return "invalid_original_communication_timestamp",None
    return "valid_source_price",((str(int(station)),label,mode),amount)

def audit(archive,expected_sha,qa_path,ledger):
    if digest(archive)!=expected_sha.lower():raise ValueError("Original price TAR SHA-256 mismatch")
    if qa_path.resolve()==ledger.resolve():raise ValueError("Output paths collide")
    qa_path.parent.mkdir(parents=True,exist_ok=True)
    ledger.parent.mkdir(parents=True,exist_ok=True)
    counts=collections.Counter();kinds=collections.Counter();labels=collections.Counter()
    bad_days=[];examples={};seen={}
    tmp=ledger.with_suffix(ledger.suffix+".partial")
    try:
      with tmp.open("wb") as raw:
       with gzip.GzipFile(fileobj=raw,mode="wb",filename="",mtime=0) as zipped:
        with io.TextIOWrapper(zipped,encoding="utf-8",newline="\n") as output:
         for day,member,rows,metadata,entry in csv_members(archive,PRICE_HEADER):
            d=day.isoformat();counts["original_daily_members"]+=1
            if rows is None:
                counts["source_members_without_usable_data"]+=1
                bad_days.append({"day":d,"archive_member":member,
                                "status":entry["data_status"],"sha256":entry["csv_sha256"]})
                continue
            if d in seen:
                if seen[d]!=entry["csv_sha256"]:raise ValueError("Conflicting original daily CSV "+d)
                counts["identical_duplicate_daily_members"]+=1
                continue
            seen[d]=entry["csv_sha256"]
            counts["usable_daily_members"]+=1
            keys={}
            quarantining_corrupt_tail=False
            for row in rows:
                if not row:continue
                counts["source_rows"]+=1
                if d=="2022-12-27" and not quarantining_corrupt_tail and (len(row)!=5 or any("\x00" in v for v in row)):
                    quarantining_corrupt_tail=True
                    counts["corrupted_daily_tail_members"]+=1
                    bad_days.append({"day":d,"archive_member":member,"status":"observed_corruption_tail_quarantined",
                        "first_corrupt_csv_line":rows.line_num,"member_sha256":entry["csv_sha256"]})
                if quarantining_corrupt_tail:
                    classification,parsed="quarantine_untrustworthy_source_tail",None
                else:
                    classification,parsed=classify(row)
                if parsed is None:
                    counts["quarantined_original_rows"]+=1
                    kinds[classification]+=1
                else:
                    key,amount=parsed
                    if key in keys:
                        if keys[key][0]!=tuple(row):
                            classification="conflicting_original_station_fuel_mode"
                            counts["conflicting_duplicate_price_rows"]+=1
                        else:
                            classification="identical_station_fuel_mode_duplicate"
                            counts["identical_duplicate_price_rows"]+=1
                    else:
                        keys[key]=(tuple(row),rows.line_num)
                        counts["canonical_source_rows"]+=1
                        labels[row[1]]+=1
                        counts["low_price_rows"]+=int(amount<=Decimal("0.010"))
                if classification!="valid_source_price":
                    record={"archive_sha256":expected_sha,"daily_member_sha256":entry["csv_sha256"],
                            "archive_member":member,"tar_entry_index":entry["tar_entry_index"],
                            "day":d,"source_csv_line":rows.line_num,"original_fields":row,
                            "classification":classification}
                    if classification=="conflicting_original_station_fuel_mode":
                        record["first_original_fields"]=list(keys[key][0])
                        record["first_physical_csv_line"]=keys[key][1]
                        record["requires_manual_source_resolution"]=True
                    output.write(json.dumps(record,ensure_ascii=False)+"\n")
                    if len(examples.setdefault(classification,[]))<2:
                        examples[classification].append({k:v for k,v in record.items() if k!="original_fields"})
      tmp.replace(ledger)
    finally:tmp.unlink(missing_ok=True)
    if counts["source_rows"]!=counts["canonical_source_rows"]+counts["quarantined_original_rows"]+counts["identical_duplicate_price_rows"]+counts["conflicting_duplicate_price_rows"]:
        raise ValueError("Original price source rows not conserved")
    result={"stage":"S05 forensic source classification; historical station prices NOT S09",
      "source_archive":archive.name,"source_archive_sha256":expected_sha,"counts":dict(sorted(counts.items())),
      "quarantine_classes":dict(sorted(kinds.items())),"source_conflicts_require_review":bool(counts["conflicting_duplicate_price_rows"]),"distinct_fuel_labels":len(labels),
      "original_fuel_labels":dict(sorted(labels.items())),"source_missing_or_empty_days":bad_days,
      "bounded_examples":examples,"source_exception_ledger_sha256":digest(ledger),"original_archive_mutated":False}
    qa_path.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("MIMIT_PRICE_S05_SOURCE_QA",json.dumps({k:result[k] for k in ("source_archive","counts","quarantine_classes","distinct_fuel_labels","source_exception_ledger_sha256")},ensure_ascii=False))
    if result["source_conflicts_require_review"]:
        print("MIMIT_ORIGINAL_PRICE_CONFLICT_EXAMPLES",
              json.dumps([{"source_day":p["day"],"source_csv_line":p["source_csv_line"],
                           "first_csv_line":p.get("first_physical_csv_line"),
                           "first_fields":p.get("first_original_fields")}
                          for p in result["bounded_examples"].get("conflicting_original_station_fuel_mode",[])],
                         ensure_ascii=False))
    return result
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for name in ("archive","qa","quarantine"):p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--expected-sha256",required=True)
    a=p.parse_args();audit(a.archive,a.expected_sha256,a.qa,a.quarantine)
