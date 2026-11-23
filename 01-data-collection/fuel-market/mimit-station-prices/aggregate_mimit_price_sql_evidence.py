#!/usr/bin/env python3
"""Fail-closed S07–S08 genuine original MIMIT price full-history SQL evidence.

Requires separate SHA-pinned 47 source-S06 QA and 47 authentic SQL Server 2022
per-quarter proof artifacts. Checks every original price-row conservation
equation. Synthetic tests never issue a data S09 certificate.
"""
import argparse,json,re,hashlib
from pathlib import Path
from collections import Counter

ROOT=Path(__file__).resolve().parent
REG=ROOT.parent/"mimit-station-registry/processed"
NAME=re.compile(r"mimit_prezzi_(\d{4})_Q([1-4])\.tar\.gz")
def verify(s06_root,sql_root):
    assets=json.loads((ROOT/"manifest/github_release_assets.json").read_text())["assets"]
    wanted={(x["year"],x["quarter"]):x for x in assets if x["kind"]=="prezzi"}
    if len(wanted)!=47:raise ValueError("Missing immutable first-party price archive manifest")
    full=json.loads((REG/"2015_2026_full_source_s04_qa.json").read_text())
    nonstudy={(x["year"],x["quarter"]):x["original_price_rows"] for x in full["extra_19_quarterly_profiles"]}
    s06_files=list(s06_root.glob("**/*_s06.json"))
    sql_files=list(sql_root.glob("**/sql_full_original_quarter.json"))
    if len(s06_files)!=47 or len(sql_files)!=47:
        raise ValueError(f"Require exactly 47 S06 + 47 actual original SQL quarter proof artifacts; got {len(s06_files)} and {len(sql_files)}")
    s06={};sql={};counter=Counter();proof=[]
    for p in s06_files:
        v=json.loads(p.read_text(encoding="utf-8"))
        m=NAME.fullmatch(v.get("original_archive",""))
        if not m:raise ValueError("Unknown original S06 price archive")
        k=tuple(map(int,m.groups()))
        if k in s06:raise ValueError("Repeated S06 original price quarter")
        s06[k]=v
    for p in sql_files:
        v=json.loads(p.read_text(encoding="utf-8"))
        m=NAME.fullmatch(v.get("original_archive",""))
        if not m:raise ValueError("Unknown SQL original price archive")
        k=tuple(map(int,m.groups()))
        if k in sql:raise ValueError("Duplicate original quarter SQL proof")
        sql[k]=v
    if set(s06)!=set(wanted) or set(sql)!=set(wanted):
        raise ValueError("Not all 47 original source quarters have full SQL evidence")
    for k,asset in sorted(wanted.items()):
        qa=s06[k];s=sql[k];year,quarter=k
        if qa["original_archive_sha256"]!=asset["sha256"] or s["original_archive_sha256"]!=asset["sha256"]:
            raise ValueError("Original immutable price TAR SHA does not match "+str(k))
        if s["original_source_url"]!=asset["github_url"]:
            raise ValueError("Original first-party asset URL mismatches "+str(k))
        if s["source_exception_ledger_sha256"]!=qa["source_exceptions_jsonl_gz_sha256"]:
            raise ValueError("Original anomaly classification differs between source and SQL "+str(k))
        if s["normalized_original_csv_sha256"]!=qa["normalized_full_fuel_csv_sha256"]:
            raise ValueError("SQL used a different normalized original-price data stream "+str(k))
        count=qa["counts"]
        raw=count["original_source_rows"];accepted=count["normalized_source_rows"]
        missing=count.get("source_rows_quarantined",0);duplicate=count.get("identical_duplicate_source_price_rows",0)
        if raw!=accepted+missing+duplicate:
            raise ValueError("Original price source row conservation violated "+str(k))
        if year>=2019 and year<=2025:
            audit=json.loads((REG/f"{year}_Q{quarter}_price_registry_join.json").read_text())
            expected=audit["counts"]["price_rows"]
        else:expected=nonstudy[k]
        if raw!=expected:raise ValueError("Original source count mismatch against independently profiled real TAR "+str(k))
        checks={
            "original_raw_price_rows":raw,
            "normalized_canonical_all_label_rows":accepted,
            "source_exception_rows_kept_outside_SQL":missing,
            "identical_duplicate_source_rows":duplicate,
            "SQL_first_load_rows_exactly_verified":accepted,
            "SQL_second_load_rows_exactly_verified":accepted,
            "SQL_second_load_inserts":0,
            "all_fuel_labels_source_preserved":qa["source_fuel_label_count"]
        }
        for key,expected_value in checks.items():
            if s.get(key)!=expected_value:raise ValueError("Original SQL proof "+key+" differs "+str(k))
        for b in ("real_SQL_every_original_record_field_compared",
                  "SQL_source_corruption_detected_and_rolled_back",
                  "SQL_server_2022_ephemeral_not_permanent_WDS"):
            if s.get(b) is not True:raise ValueError("Missing trustworthy original SQL validation "+b+" "+str(k))
        if s.get("historical_full_dataset_S09_claimed") is not False:
            raise ValueError("A SQL quarter may not unilaterally claim dataset S09")
        if int(s["real_original_source_days_SQL_verified"])<=0:raise ValueError("Original source day SQL coverage missing")
        if sum(s["mapped_and_unmapped_label_row_counts"].values())!=accepted:
            raise ValueError("SQL product family coverage does not reconcile "+str(k))
        expected_quarantine={(2022,1):8,(2022,4):182,(2026,1):6}.get(k,0)
        expected_duplicate={(2015,2):1,(2019,4):2}.get(k,0)
        if missing!=expected_quarantine or duplicate!=expected_duplicate:
            raise ValueError("Genuine original quarter anomalies/duplicates disagree with independent S06 forensics "+str(k))
        expected_reason="quarantine_untrustworthy_source_tail" if k==(2022,4) else "out_of_range_original_price"
        if missing and qa.get("quarantine_classifications")!={expected_reason:missing}:
            raise ValueError("Original source nonphysical-price or corrupt suffix reason differs "+str(k))
        counter.update({
            "all_original_price_rows":raw,"verified_canonical_sql_price_rows":accepted,
            "source_quarantined_price_rows":missing,"source_identical_duplicate_price_rows":duplicate,
            "original_source_days_verified_in_sql":s["real_original_source_days_SQL_verified"],
            "source_fuel_label_unclassified_rows":count.get("unknown_type_unclassified_original_rows",0)
        })
        proof.append({"year":year,"quarter":quarter,"original_source_name":asset["name"],
                      "original_source_sha256":asset["sha256"],"source_original_rows":raw,
                      "SQL_verified_canonical_rows":accepted,"source_quarantined_rows":missing,
                      "identical_original_source_duplicate_rows":duplicate,
                      "source_csv_sha256":qa["normalized_full_fuel_csv_sha256"],
                      "source_exception_ledger_sha256":qa["source_exceptions_jsonl_gz_sha256"],
                      "days_fully_SQL_verified":s["real_original_source_days_SQL_verified"],
                      "all_original_fuel_labels":qa["source_fuel_label_count"],
                      "binary_label_SHA256_SQL_pk_applied":s.get("original_fuel_label_binary_SHA256_SQL_primary_key_verified",False)})
    if counter["all_original_price_rows"]!=full["full_source_totals"]["original_price_source_rows"]:
        raise ValueError("All-quarter original price count differs from S04 audited full original TARs")
    if counter["verified_canonical_sql_price_rows"]+counter["source_quarantined_price_rows"]+counter["source_identical_duplicate_price_rows"]!=counter["all_original_price_rows"]:
        raise ValueError("Whole-history original price rows not accounted for")
    return {"status":"S08 original-price complete 47-quarter SQL evidence checked; S09 decision separate",
        "dataset":"FUEL_MARKET__MIMIT_STATION_PRICES",
        "source_first_party_original_archive_count":47,"original_source_quarter_period":"2015Q1–2026Q3",
        "actual_original_SQL_server_2022_quarters":47,
        "source_immutable_dual_feed_assets":94,
        "source_totals":dict(counter),
        "source_gap_policy":"Original missing days and 182 quarantined corrupt original suffix rows are never imputed",
        "source_fuel_policy":"All original commercial labels retained, unknown families and units NULL",
        "SQL_2022_test_databases_ephemeral":True,"historical_price_S09_certified":False,
        "complete_original_price_SQL_evidence":proof}

if __name__=="__main__":
    a=argparse.ArgumentParser()
    a.add_argument("--s06-artifacts",type=Path,required=True)
    a.add_argument("--sql-artifacts",type=Path,required=True)
    a.add_argument("--output",type=Path,required=True)
    args=a.parse_args()
    result=verify(args.s06_artifacts,args.sql_artifacts)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print("MIMIT_PRICES_REAL_ORIGINAL_47_QUARTER_SQL_EVIDENCE",json.dumps(result["source_totals"]))
