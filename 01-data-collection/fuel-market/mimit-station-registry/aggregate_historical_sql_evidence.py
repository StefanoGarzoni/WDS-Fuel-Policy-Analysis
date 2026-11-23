#!/usr/bin/env python3
"""Read-only 47-quarter SQL original-source evidence reconciler.

Each quarter is independently loaded in real SQL Server 2022, original source
rows field-compared, reimported, deliberately corrupted and rolled back.
The workflow-run artifact-only reports remain untrusted until rechecked against
the canonical original MIMIT release SHA-256 manifest and full S04 source QA.
"""
from __future__ import annotations
import argparse,json,re
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parent
MONTHS=re.compile(r"^mimit_anagrafica_(\d{4})_Q([1-4])\.tar\.gz$")
def compute(artifacts,run_id):
    manifest=json.loads((ROOT.parent/"mimit-station-prices/manifest/github_release_assets.json").read_text())
    full=json.loads((ROOT/"processed/2015_2026_full_source_s04_qa.json").read_text())
    allassets={(a["year"],a["quarter"]):a for a in manifest["assets"] if a["kind"]=="anagrafica"}
    if len(allassets)!=47:raise ValueError("Incomplete immutable MIMIT registry manifest")
    expected_extra={(a["year"],a["quarter"]):a["original_registry_rows"] for a in full["extra_19_quarterly_profiles"]}
    found=set();totals=Counter();perquarter=[];maxfields=Counter()
    files=list(artifacts.glob("**/sql_evidence.json"))
    if len(files)!=47:raise ValueError("Missing SQL artifacts: expected 47 got "+str(len(files)))
    for path in files:
        sql=json.loads(path.read_text())
        qfile=path.parent/"source_qa.json"
        if not qfile.is_file():raise ValueError("Missing original S06 QA alongside SQL proof "+str(path))
        qa=json.loads(qfile.read_text())
        name=sql["original_source_archive"];m=MONTHS.fullmatch(name)
        if not m:raise ValueError("Unexpected source archive "+str(name))
        y,q=int(m.group(1)),int(m.group(2))
        key=(y,q)
        if key in found:raise ValueError("Duplicate SQL proof quarter "+str(key))
        found.add(key)
        asset=allassets.get(key)
        if asset is None or name!=asset["name"]:
            raise ValueError("Missing canonical original archived source "+str(key))
        for sha in (sql["source_sha256"],qa["source_archive_sha256"]):
            if sha!=asset["sha256"]:raise ValueError("Original source SHA mismatch "+str(key))
        if sql["normalized_csv_sha256"]!=qa["normalized_csv_sha256"]:
            raise ValueError("S06 SQL normalized output SHA mismatch "+str(key))
        if not sql["isolated_sql_server_2022"] or sql["permanent_project_database_populated"]:
            raise ValueError("Invalid SQL DB provenance statement")
        if not sql["sql_schema_manager_unbounded_verified"] or not sql["sql_corruption_detected_and_rolled_back"]:
            raise ValueError("Unverified SQL schema or rollback")
        orig=qa["counts"]["source_rows"];normalized=qa["counts"]["normalized_rows"]
        duplicate=qa["counts"].get("duplicate_exact_rows",0)
        quarantined=qa["counts"].get("quarantined_rows",0)
        recovered=qa["counts"].get("recovered_rows",0)
        if orig!=normalized+duplicate+quarantined:
            raise ValueError("Original source rows missing for "+str(key))
        if quarantined:raise ValueError("Unresolved MIMIT registry source rows "+str(key))
        if 2019<=y<=2025:
            source=json.loads((ROOT/f"processed/{y}_Q{q}_price_registry_join.json").read_text())
            expected=source["counts"]["registry_rows"]
        else:expected=expected_extra[key]
        if orig!=expected:raise ValueError("Historical S04 original-source count changed "+str(key))
        first=sql["first_load"];second=sql["second_load"]
        if (first["original_source_rows_exactly_checked"]!=normalized or
            first["inserted_rows"]!=normalized or second["original_source_rows_exactly_checked"]!=normalized or
            second["inserted_rows"]!=0 or sql["real_sql_repeat_inserts"]!=0 or
            sql["all_original_normalized_rows_checked"]!=normalized):
            raise ValueError("SQL real-data row, mutation or idempotence discrepancy "+str(key))
        for field,n in qa["max_source_field_length"].items():maxfields[field]=max(maxfields[field],n)
        totals.update(original_source_rows=orig,normalized_sql_rows=normalized,
                      reconstructed_source_rows=recovered,identical_source_duplicate_rows=duplicate,
                      SQL_first_inserts=first["inserted_rows"],SQL_second_inserts=second["inserted_rows"])
        perquarter.append({"year":y,"quarter":q,"source_sha256":asset["sha256"],
          "normalized_csv_sha256":sql["normalized_csv_sha256"],"source_rows":orig,
          "normalized_sql_rows":normalized,"source_reconstructed_rows":recovered,
          "source_identical_duplicate_rows":duplicate,"unresolved_quarantine_rows":quarantined,
          "sql_mutation_rollback_verified":True,"per_quarter_source_qa_evidence":qa["source_anomaly_ledger_sha256"]})
    if len(found)!=47 or totals["original_source_rows"]!=full["full_source_totals"]["original_registry_source_rows"]:
        raise ValueError("Original 47-quarter source total not conserved")
    if totals["normalized_sql_rows"]!=94609790 or totals["identical_source_duplicate_rows"]!=855:
        raise ValueError("Unexpected SQL validated total or original duplicate count")
    if totals["reconstructed_source_rows"]!=30008:
        raise ValueError("Some original malformed registry source rows not recovered")
    return {"stage":"S07 VERIFIED real SQL all 47 historical original quarters; S08/S09 still require final review",
       "origin":"GitHub Actions run "+str(run_id),
       "original_registry_assets":47,"original_source_quarters":47,
       "all_original_source_rows":totals["original_source_rows"],
       "all_unique_historical_sql_rows_exactly_verified":totals["normalized_sql_rows"],
       "source_reconstruction_count":totals["reconstructed_source_rows"],
       "identical_original_duplicate_rows_excluded_only_from_canonical_keys":totals["identical_source_duplicate_rows"],
       "quarantined_source_rows":0,"second_sql_load_inserted_rows":0,
       "sql_original_source_row_by_row_verified":True,
       "sql_detected_corruption_rolled_back_every_quarter":True,
       "database_environment":"47 independently isolated SQL Server 2022 CI databases; not a populated permanent production instance",
       "observed_max_original_field_lengths":dict(sorted(maxfields.items())),
       "source_original_quarter_records":sorted(perquarter,key=lambda v:(v["year"],v["quarter"]))}
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--artifact-directory",type=Path,required=True)
    ap.add_argument("--run-id",required=True)
    ap.add_argument("--output",type=Path,required=True)
    args=ap.parse_args()
    v=compute(args.artifact_directory,args.run_id)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(v,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("MIMIT_ALL_47_REAL_SQL_AGGREGATE",json.dumps({k:v[k] for k in v if k!="source_original_quarter_records"},ensure_ascii=False))
if __name__=="__main__":main()
