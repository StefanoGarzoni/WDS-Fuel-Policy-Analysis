#!/usr/bin/env python3
"""S05 exact-source MIMIT registry forensic repair candidates and quarantine.
Never modifies raw archives. All unusual source fields and provenance are ledgered.
Not yet S06 or SQL/S09.
"""
from __future__ import annotations
import argparse,collections,gzip,hashlib,io,json
from decimal import Decimal,InvalidOperation
from pathlib import Path
from profile_joint_2019q1 import REGISTRY_HEADER,csv_members
VENDOR=" gestori.prezzibenzina.it"
MANAGER_VENDOR_TOKENS={VENDOR," BENZINA.IT"}
TYPES={"Stradale","Autostradale","Altro"}

def valid_repaired(row):
    if len(row)!=10 or not row[0].isdigit() or int(row[0])<=0:return False
    if row[3] not in TYPES or len(row[7].strip())!=2:return False
    try:
        lat,lon=Decimal(row[8]),Decimal(row[9])
        return lat.is_finite() and lon.is_finite() and Decimal(35)<=lat<=Decimal(49) and Decimal(5)<=lon<=Decimal(21)
    except (InvalidOperation,ValueError):return False

def recover(row,delimiter):
    """Return source-faithful candidate fields, classification, lossless splice flag.
    Unresolvable fields remain in original-source ledger, not in SQL rows.
    """
    if len(row)==10:
        if row[0].isdigit() and int(row[0])>0:
            return row,"source_complete",True
        return None,"quarantine_invalid_station_id",False
    if len(row)<10:
        return None,"quarantine_missing_fields",False
    old=delimiter.join(row)
    # Original 2026 source: unescaped '| gestori.prezzibenzina.it'
    # belongs to the station-name field. Only exact vendor literal is joined.
    if delimiter=="|":
        work=list(row)
        used_manager=False
        used_name=False
        while len(work)>10:
            if len(work)>2 and work[2] in MANAGER_VENDOR_TOKENS and not used_manager:
                work[1]=work[1]+"|"+work.pop(2)
                used_manager=True
                continue
            if len(work)>5 and work[5]==VENDOR and not used_name:
                work[4]=work[4]+"|"+work.pop(5)
                used_name=True
                continue
            break
        if valid_repaired(work) and delimiter.join(work)==old and (used_manager or used_name):
            rule=("exact_vendor_literal_pipe_manager_and_name" if used_manager and used_name
                  else "exact_vendor_literal_pipe_manager" if used_manager
                  else "exact_vendor_literal_pipe_name")
            return work,rule,True
        return None,"quarantine_ambiguous_pipe",False
    if delimiter==";":
        # An exact extra empty field between manager and brand (observed 2025).
        # Preserve its original position and fields in the JSONL audit ledger.
        if len(row)==11 and row[2]=="" and row[3] not in TYPES and row[4] in TYPES:
            out=row[:2]+row[3:]
            if valid_repaired(out):
                return out,"explicit_extra_empty_after_manager",False
        # Unquoted semicolons in the original Indirizzo including split HTML
        # entities such as '&#039;' (2015-2025 original source observations).
        if row[3] in TYPES and len(row)>10:
            out=row[:5]+[delimiter.join(row[5:-4])]+row[-4:]
            if valid_repaired(out) and delimiter.join(out)==old:
                return out,"exact_unquoted_address_semicolon",True
        return None,"quarantine_ambiguous_semicolon",False
    return None,"quarantine_unsupported_delimiter",False

def audit(archive,sha_pin,summary_path,ledger_path):
    with archive.open("rb") as f:sha=hashlib.file_digest(f,"sha256").hexdigest()
    if sha!=sha_pin.lower():raise ValueError("Official original quarterly SHA-256 does not match owner manifest")
    if summary_path.resolve()==ledger_path.resolve():raise ValueError("Output paths collide")
    counters=collections.Counter()
    days=collections.Counter()
    by_rule=collections.Counter()
    examples={}
    summary_path.parent.mkdir(parents=True,exist_ok=True)
    ledger_path.parent.mkdir(parents=True,exist_ok=True)
    tmp=ledger_path.with_name(ledger_path.name+".partial")
    seen_days={}
    try:
        with tmp.open("wb") as raw:
            with gzip.GzipFile(fileobj=raw,filename="",mtime=0,mode="wb",compresslevel=6) as zipped:
                with io.TextIOWrapper(zipped,encoding="utf-8",newline="\n") as out:
                    for date,member,rows,meta,entry in csv_members(archive,REGISTRY_HEADER):
                        day=date.isoformat()
                        counters["original_csv_members"]+=1
                        if rows is None:
                            counters["source_days_without_data"]+=1
                            days[day]+=1
                            continue
                        if day in seen_days:
                            if seen_days[day]!=entry["csv_sha256"]:
                                raise ValueError("Conflicting original valid TAR members on "+day)
                            counters["identical_duplicate_daily_members"]+=1
                            continue
                        seen_days[day]=entry["csv_sha256"]
                        unique={}
                        delimiter=entry["csv_delimiter"]
                        for fields in rows:
                            if not fields:continue
                            counters["original_source_rows"]+=1
                            row,rule,reversible=recover(fields,delimiter)
                            index=rows.line_num
                            if row is None:
                                counters["quarantined_unusable_rows"]+=1
                                days[day]+=1
                            else:
                                key=row[0]
                                prev=unique.get(key)
                                if prev is not None:
                                    if tuple(row)!=prev:
                                        raise ValueError("Conflicting same-day station ID "+key+" on "+day)
                                    counters["identical_duplicate_station_day_rows"]+=1
                                    rule="identical_station_day_duplicate_source_row"
                                else:
                                    unique[key]=tuple(row)
                                    counters["canonical_candidate_rows"]+=1
                                    if rule!="source_complete":
                                        counters["recovered_source_rows"]+=1
                            by_rule[rule]+=1
                            if rule!="source_complete":
                                ev={"archive_sha256":sha,"daily_sha256":entry["csv_sha256"],
                                    "date":day,"member":member,"source_line":index,
                                    "source_fields":fields,"recovered_fields":row,
                                    "classification":rule,"delimiter":delimiter,
                                    "delimiter_splice_reversible":reversible}
                                out.write(json.dumps(ev,ensure_ascii=False)+"\n")
                                examples.setdefault(rule,[])
                                if len(examples[rule])<2:examples[rule].append(ev)
                        counters["original_canonical_station_days"]+=len(unique)
        tmp.replace(ledger_path)
    finally:
        tmp.unlink(missing_ok=True)
    if counters["canonical_candidate_rows"]+counters["quarantined_unusable_rows"]+counters["identical_duplicate_station_day_rows"]!=counters["original_source_rows"]:
        raise ValueError("Unaccounted original source rows")
    if sum(by_rule.values())!=counters["original_source_rows"]:
        raise ValueError("Source classification ledger does not reconcile every row")
    summary={"stage":"S05 CLASSIFICATION ONLY — NO S06/S09","original_archive":archive.name,
        "original_archive_sha256":sha,"counts":dict(sorted(counters.items())),
        "source_row_classifications":dict(sorted(by_rule.items())),
        "dates_with_quarantined_source_rows_or_empty_members":dict(sorted(days.items())),
        "bounded_examples":examples,"ledger_sha256":hashlib.sha256(ledger_path.read_bytes()).hexdigest(),
        "ledger_path":ledger_path.name,"original_archives_mutated":False}
    summary_path.write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    return summary

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--archive",type=Path,required=True)
    ap.add_argument("--expected-sha256",required=True)
    ap.add_argument("--summary",type=Path,required=True)
    ap.add_argument("--ledger",type=Path,required=True)
    args=ap.parse_args()
    qa=audit(args.archive,args.expected_sha256,args.summary,args.ledger)
    print("S05_SOURCE_RECOVERY_CLASSIFIED",json.dumps({"archive":qa["original_archive"],
          "counts":qa["counts"],"rules":qa["source_row_classifications"],
          "source_sha":qa["original_archive_sha256"],"ledger_sha":qa["ledger_sha256"],
          "quarantine_examples":{k:v[:2] for k,v in qa["bounded_examples"].items() if k.startswith("quarantine")}},ensure_ascii=False))
if __name__=="__main__":main()
