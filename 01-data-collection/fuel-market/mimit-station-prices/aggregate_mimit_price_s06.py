#!/usr/bin/env python3
"""Fail-closed ledger for 47 genuine historical MIMIT all-fuel S06 original quarters.

Consumes only original SHA-gated CI output artifacts and independently compares
quarterly source counts to the immutable research/full-history S04 QA. This
reports source engineering S06, never grants a historical price SQL/S09 status.
"""
import argparse,json,re
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parent
REG=ROOT.parent/"mimit-station-registry/processed"
HEADER=re.compile(r"^mimit_prezzi_(\d{4})_Q([1-4])\.tar\.gz$")
def reconcile(artifacts):
    manifest=json.loads((ROOT/"manifest/github_release_assets.json").read_text())
    originals={(a["year"],a["quarter"]):a for a in manifest["assets"] if a["kind"]=="prezzi"}
    if len(originals)!=47:raise ValueError("Original source price archive manifest missing one of 47 quarters")
    full=json.loads((REG/"2015_2026_full_source_s04_qa.json").read_text())
    extra={(a["year"],a["quarter"]):a["original_price_rows"] for a in full["extra_19_quarterly_profiles"]}
    files=list(artifacts.glob("**/*_s06.json"))
    if len(files)!=47:raise ValueError("Expected 47 real-original normalized quarter reports; got "+str(len(files)))
    found=set();totals=Counter();summaries=[]
    for path in files:
        qa=json.loads(path.read_text())
        m=HEADER.fullmatch(qa["original_archive"])
        if not m:raise ValueError("Unknown original source price archive "+str(path))
        y,q=map(int,m.groups());key=(y,q)
        if key in found:raise ValueError("Duplicate original price quarter "+str(key))
        found.add(key)
        a=originals.get(key)
        if a is None or a["name"]!=qa["original_archive"] or a["sha256"]!=qa["original_archive_sha256"]:
            raise ValueError("Full original historical price archive SHA-256 mismatch "+str(key))
        if qa["original_source_files_mutated"] is not False:
            raise ValueError("Source originals must remain immutable")
        if not qa["normalized_full_fuel_csv_sha256"] or not qa["source_exceptions_jsonl_gz_sha256"]:
            raise ValueError("Missing deterministic original source/exception digests")
        if 2019<=y<=2025:
            original=json.loads((REG/f"{y}_Q{q}_price_registry_join.json").read_text())
            expected=original["counts"]["price_rows"]
        else:expected=extra[key]
        n=qa["counts"]
        raw=n["original_source_rows"]
        good=n["normalized_source_rows"]
        bad=n.get("source_rows_quarantined",0)
        duplicate=n.get("identical_duplicate_source_price_rows",0)
        if raw!=expected or raw!=good+bad+duplicate:
            raise ValueError("Original price source row count mismatch "+str(key))
        if n.get("source_communication_precision_second_iso",0)>0 and qa["source_fuel_label_count"]<1:
            raise ValueError("Missing original source labels after timestamp normalization")
        expected_bad={(2022,1):8,(2022,4):182,(2026,1):6}.get(key,0)
        expected_duplicates={(2015,2):1,(2019,4):2}.get(key,0)
        if bad!=expected_bad or duplicate!=expected_duplicates:
            raise ValueError("Unreviewed original-source price exception/deduplication "+str(key))
        expected_reason="quarantine_untrustworthy_source_tail" if key==(2022,4) else "out_of_range_original_price"
        if bad and qa.get("quarantine_classifications")!={expected_reason:expected_bad}:
            raise ValueError("Original source quarantine reason differs from genuine forensics "+str(key))
        if key==(2022,4) and n.get("corrupt_original_daily_tail_members")!=1:
            raise ValueError("Original 2022-Q4 corruption boundary differs from audited source")
        totals.update(original_source_price_rows=raw,normalized_canonical_price_rows=good,
            original_source_quarantine_rows=bad,identical_original_price_duplicates=duplicate,
            unclassified_source_fuel_label_rows=n.get("unknown_type_unclassified_original_rows",0),
            low_original_price_anomaly_rows=n.get("original_low_price_anomalies",0))
        summaries.append({"year":y,"quarter":q,"source_original_archive":a["name"],
            "source_original_sha256":a["sha256"],"original_source_rows":raw,
            "S06_normalized_rows":good,"source_quarantined_rows":bad,
            "source_exact_duplicate_rows":duplicate,"observed_original_fuel_labels":qa["source_fuel_label_count"],
            "source_derived_full_csv_sha256":qa["normalized_full_fuel_csv_sha256"],
            "original_exception_ledger_sha256":qa["source_exceptions_jsonl_gz_sha256"],
            "original_timestamp_precision_days":n.get("source_communication_precision_date_only",0),
            "original_timestamp_precision_iso":n.get("source_communication_precision_second_iso",0)})
    if found!=set(originals):
        raise ValueError("One or more immutable source quarters unverified")
    if totals["original_source_price_rows"]!=full["full_source_totals"]["original_price_source_rows"]:
        raise ValueError("Full original source price history total does not reconcile")
    if totals["original_source_quarantine_rows"]!=196 or totals["identical_original_price_duplicates"]!=3:
        raise ValueError("Original 47-quarter forensics totals do not reconcile with actual anomalies")
    return {"status":"S06 original historical prices full 47-quarter normalized source verified; S07-S09 pending",
        "original_source_quarters":47,"original_price_archive_assets":47,
        "original_dual_feed_archive_assets":94,
        "source_period":"2015-Q1–2026-Q3 available original history; no invented pre-2015 source values",
        "source_row_totals":dict(totals),
        "genuine_quarantined_source_rows":196,
        "source_corrupted_suffix_rows":182,
        "source_nonphysical_price_outlier_rows":14,
        "corruption_policy":"The corrupted 2022-12-27 suffix (182 rows) and original nonphysical 2022-Q1 (8), 2026-Q1 (6) prices are retained as 196 source-anchored exception rows. Original TARs unchanged; no inferred decimal scaling, no first-wins.",
        "fuel_policy":"All original source fuel labels retained; only explicit exact Benzina/Gasolio mapping assigned; unknown products keep NULL unit/type.",
        "communication_precision_policy":"Original date-only values never given invented time; original ISO and day-second formats retained with source precision.",
        "historical_price_S09":False,
        "full_original_source_quarter_evidence":sorted(summaries,key=lambda v:(v["year"],v["quarter"]))}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--artifact-dir",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    v=reconcile(a.artifact_dir)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(v,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print("MIMIT_PRICE_ALL_47_S06_ORIGINAL_SOURCE",json.dumps({k:v[k] for k in v if k!="full_original_source_quarter_evidence"},ensure_ascii=False))
