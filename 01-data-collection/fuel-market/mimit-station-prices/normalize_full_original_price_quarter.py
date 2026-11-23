#!/usr/bin/env python3
"""S06 MIMIT original historical prices, every official fuel label and source row.

Never rewrite original source TAR, infer unit for unknown fuel, round source prices,
drop an anomaly without a provenance ledger, or borrow station attributes from future.
"""
import argparse,collections,csv,gzip,hashlib,io,json,sys
from datetime import datetime
from decimal import Decimal
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"mimit-station-registry"))
from profile_joint_2019q1 import csv_members,PRICE_HEADER
from s05_audit_original_prices import classify,digest,parse_original_communication

SOURCE_ID="FUEL_MARKET__MIMIT_STATION_PRICES"
SQL_COLUMNS=("source_id","source_snapshot_sha256","archive_member","snapshot_date",
    "station_id","source_fuel_label","fuel_type","price_eur_per_unit","price_unit",
    "is_self","last_communicated_at","price_anomaly")
ORIGINAL_AUDIT_COLUMNS=("original_daily_member_sha256","original_tar_entry_index",
   "original_physical_csv_line","raw_original_price_text","raw_original_communication_text","original_communication_precision")
KNOWN_SOURCE_MAPPINGS={"benzina":("petrol","L"),"gasolio":("diesel","L")}
def create(archive,pin,csv_path,qa_path,exceptions_path):
    if digest(archive)!=pin.lower():raise ValueError("Official source SHA mismatch")
    if len({csv_path.resolve(),qa_path.resolve(),exceptions_path.resolve()})!=3:
        raise ValueError("Output paths overlap")
    for p in (csv_path,qa_path,exceptions_path):p.parent.mkdir(parents=True,exist_ok=True)
    counts=collections.Counter();labels=collections.Counter();missing=[];classes=collections.Counter()
    limits=collections.Counter();last_source_sha={}
    tmp_csv=csv_path.with_name(csv_path.name+".partial")
    tmp_ex=exceptions_path.with_name(exceptions_path.name+".partial")
    try:
      with tmp_csv.open("wb") as raw, tmp_ex.open("wb") as exc:
       with gzip.GzipFile(fileobj=raw,mode="wb",filename="",mtime=0) as archive_out, gzip.GzipFile(fileobj=exc,mode="wb",filename="",mtime=0) as gz_ex:
        with io.TextIOWrapper(archive_out,encoding="utf-8",newline="") as dest, io.TextIOWrapper(gz_ex,encoding="utf-8",newline="\n") as evidence:
         writer=csv.writer(dest,lineterminator="\n")
         writer.writerow(SQL_COLUMNS+ORIGINAL_AUDIT_COLUMNS)
         for day,member,rows,preamble,entry in csv_members(archive,PRICE_HEADER):
            d=day.isoformat()
            counts["daily_member_entries"]+=1
            if rows is None:
                counts["source_members_without_usable_records"]+=1
                missing.append({"source_day":d,"original_member":member,
                                "source_status":entry["data_status"],"member_sha256":entry["csv_sha256"]})
                continue
            previous=last_source_sha.get(d)
            if previous is not None:
                if previous!=entry["csv_sha256"]:
                    raise ValueError("Conflicting original source CSV for "+d)
                counts["identical_source_daily_member_copies"]+=1
                continue
            last_source_sha[d]=entry["csv_sha256"]
            counts["valid_source_members"]+=1
            keys={}
            quarantining_corrupt_tail=False
            for fields in rows:
                if not fields:continue
                counts["original_source_rows"]+=1
                line=rows.line_num
                if d=="2022-12-27" and not quarantining_corrupt_tail and (len(fields)!=5 or any("\x00" in value for value in fields)):
                    quarantining_corrupt_tail=True
                    counts["corrupt_original_daily_tail_members"]+=1
                    missing.append({"source_day":d,"original_member":member,
                                    "first_corrupted_csv_line":line,
                                    "source_status":"corrupt_original_tail_not_source_repair",
                                    "member_sha256":entry["csv_sha256"]})
                if quarantining_corrupt_tail:
                    reason,parsed="quarantine_untrustworthy_source_tail",None
                else:
                    reason,parsed=classify(fields)
                if parsed is None:
                    counts["source_rows_quarantined"]+=1
                    classes[reason]+=1
                else:
                    key,amount=parsed
                    if key in keys:
                        if keys[key]!=tuple(fields):
                            raise ValueError("Conflicting original source price key at "+d+" "+str(key))
                        counts["identical_duplicate_source_price_rows"]+=1
                        reason="identical_duplicate_source_key"
                    else:
                        keys[key]=tuple(fields)
                        station,label,price,self_mode,last=fields
                        fuel_type,unit=KNOWN_SOURCE_MAPPINGS.get(label.casefold(),("",""))
                        precision,source_dt=parse_original_communication(last)
                        if precision=="invalid":raise ValueError("Unexpected invalid source communication")
                        timestamp=source_dt if precision.startswith("second") else ""
                        counts["source_communication_precision_"+precision]+=1
                        price_canonical=format(amount,".3f")
                        sql=(SOURCE_ID,pin,member,d,int(station),label,fuel_type,price_canonical,
                             unit,int(self_mode),timestamp,int(amount<=Decimal("0.010")))
                        extra=(entry["csv_sha256"],entry["tar_entry_index"],line,price,last,precision)
                        writer.writerow(sql+extra)
                        counts["normalized_source_rows"]+=1
                        counts["original_low_price_anomalies"]+=int(amount<=Decimal("0.010"))
                        counts["unknown_type_unclassified_original_rows"]+=int(not fuel_type)
                        labels[label]+=1
                        for col,value in zip(SQL_COLUMNS+ORIGINAL_AUDIT_COLUMNS,sql+extra):
                            limits[col]=max(limits[col],len(str(value)))
                if reason!="valid_source_price":
                    record={"source_archive_sha256":pin,"source_member_sha256":entry["csv_sha256"],
                        "source_member":member,"source_date":d,"source_tar_entry_index":entry["tar_entry_index"],
                        "source_physical_csv_line":line,"original_fields":fields,"disposition":reason}
                    evidence.write(json.dumps(record,ensure_ascii=False)+"\n")
         if counts["original_source_rows"]!=counts["normalized_source_rows"]+counts["source_rows_quarantined"]+counts["identical_duplicate_source_price_rows"]:
            raise ValueError("Full original source conservation failed")
         if not counts["normalized_source_rows"]:raise ValueError("No source price observations")
      if limits["source_fuel_label"]>100:
          raise ValueError("Original commercial fuel labels exceed SQL NVARCHAR(100), widening migration required")
      if limits["archive_member"]>260:
          raise ValueError("Original member path exceeds current SQL schema")
      tmp_csv.replace(csv_path)
      tmp_ex.replace(exceptions_path)
    finally:
      tmp_csv.unlink(missing_ok=True)
      tmp_ex.unlink(missing_ok=True)
    result={"stage":"S06 full original-source fuel-label-preserving normalization; SQL S07-S09 pending",
       "original_archive":archive.name,"original_archive_sha256":pin,
       "counts":dict(sorted(counts.items())),"quarantine_classifications":dict(sorted(classes.items())),
       "source_fuel_label_count":len(labels),"all_source_fuel_labels":dict(sorted(labels.items())),
       "max_field_lengths":dict(sorted(limits.items())),
       "missing_or_unusable_original_members":missing,
       "normalized_full_fuel_csv_sha256":digest(csv_path),
       "source_exceptions_jsonl_gz_sha256":digest(exceptions_path),"original_source_files_mutated":False}
    qa_path.write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print("MIMIT_PRICES_S06_SOURCE_QA",json.dumps({k:result[k] for k in ("original_archive","counts","quarantine_classifications","source_fuel_label_count","max_field_lengths","normalized_full_fuel_csv_sha256")},ensure_ascii=False))
    return result

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--archive",type=Path,required=True)
    ap.add_argument("--expected-sha256",required=True)
    ap.add_argument("--out-csv",type=Path,required=True)
    ap.add_argument("--qa",type=Path,required=True)
    ap.add_argument("--exceptions",type=Path,required=True)
    a=ap.parse_args()
    create(a.archive,a.expected_sha256,a.out_csv,a.qa,a.exceptions)
