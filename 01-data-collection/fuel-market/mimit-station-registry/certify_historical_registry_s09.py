#!/usr/bin/env python3
"""Fail-closed publisher for the full MIMIT historical station-registry source.

S09 is NEVER emitted until all 47 real-original per-quarter SQL proofs,
two genuine price/registry day SQL joins, and two genuine multi-quarter-in-one-DB
SQL integrity probes have passed and match the immutable original-source
manifest. Does not certify the separate station-price history.
"""
from __future__ import annotations
import argparse,json
from datetime import date
from pathlib import Path
from aggregate_historical_sql_evidence import ROOT,compute
MANIFEST=ROOT.parent/"mimit-station-prices/manifest/github_release_assets.json"
HISTORY=ROOT/"processed/2015_2026_full_source_s04_qa.json"
OFFICIAL="https://www.mimit.gov.it/it/open-data/elenco-dataset/carburanti-archivio-prezzi"
EXPECTED_JOIN_DAYS={"2019-01-01","2026-05-11"}
EXPECTED_CROSS_PAIRS={((2015,4),(2016,1)),((2026,2),(2026,3))}
def load_index():
    assets=json.loads(MANIFEST.read_text(encoding="utf-8"))["assets"]
    index={(x["year"],x["quarter"],x["kind"]):x for x in assets}
    if len(index)!=94:raise ValueError("Original dual-feed manifest not complete")
    return index

def verify_joins(evidences,index):
    if len(evidences)!=2:raise ValueError("Expected both independently validated original-source SQL joins")
    seen=set()
    totals={"price_rows":0,"matched":0,"unmatched":0}
    records=[]
    for j in evidences:
        day=j["day"];d=date.fromisoformat(day)
        if day not in EXPECTED_JOIN_DAYS or day in seen:raise ValueError("Unsupported or duplicate original SQL join day")
        seen.add(day)
        y,q=d.year,(d.month-1)//3+1
        p=index[y,q,"prezzi"];r=index[y,q,"anagrafica"]
        if (j["original_price_archive"]!=p["name"] or j["price_archive_sha256"]!=p["sha256"] or
            j["original_registry_archive"]!=r["name"] or j["registry_archive_sha256"]!=r["sha256"]):
            raise ValueError("Price/registry original source SHA or quarter mismatch")
        if len(j["original_price_daily_member_sha256"])!=64:
            raise ValueError("Price daily original CSV member SHA absent")
        for k in ("sql_joins_only_to_original_same_day_station_snapshots",
                  "sql_has_no_future_date_station_metadata_imputation","all_joined_original_fields_exactly_compared"):
            if j[k] is not True:raise ValueError("Original SQL cross-source join integrity failed: "+k)
        n=j["real_source_standard_fuel_price_rows_exactly_checked"]
        m=j["real_sql_same_day_registry_price_matches"]
        u=j["real_sql_unmatched_source_price_rows_preserved"]
        if not (n>0 and 0<=m<=n and u==n-m):raise ValueError("SQL source day loss or duplicate count")
        totals["price_rows"]+=n;totals["matched"]+=m;totals["unmatched"]+=u
        records.append({"source_day":day,"price_archive_sha256":p["sha256"],
            "registry_archive_sha256":r["sha256"],"real_price_rows":n,
            "real_same_day_registry_matches":m,"real_unmatched_prices_preserved":u})
    if seen!=EXPECTED_JOIN_DAYS or totals!={"price_rows":137247,"matched":137114,"unmatched":133}:
        raise ValueError("Exact original two-day SQL reference facts differ")
    return {"summary":totals,"source_day_proofs":sorted(records,key=lambda x:x["source_day"])}

def verify_cross_quarters(evidences,index,full):
    if len(evidences)!=2:raise ValueError("Expected two real original multi-quarter SQL proof jobs")
    source={ (x["year"],x["quarter"]):x for x in full["extra_19_quarterly_profiles"] }
    seen=set();records=[]
    for x in evidences:
        if (x["same_physical_SQL_database_contains_both_original_quarters"] is not True or
            x["all_original_boundary_days_rechecked_after_second_import"] is not True or
            x["corruption_after_two_quarters_detected_and_rolled_back"] is not True or
            x["original_source_files_mutated"] is not False or
            x["permanent_sql_database_populated"] is not False or
            x["third_full_import_inserted_rows"]!=0 or
            x["distinct_original_source_archives"]!=2 or
            x["cross_quarter_reused_original_station_ids"]<=0):
            raise ValueError("Cross-quarter physical SQL or original-source provenance gate failed")
        quarters=x["source_paired_original_sha_and_counts"]
        if len(quarters)!=2:raise ValueError("Incorrect original cross-quarter members")
        parsed=[];total=0
        for item in quarters:
            name=item["original_name"]
            import re
            m=re.fullmatch(r"mimit_anagrafica_(\d{4})_Q([1-4])\.tar\.gz",name)
            if not m:raise ValueError("Unrecognized cross-quarter original source")
            y,q=int(m.group(1)),int(m.group(2))
            a=index[y,q,"anagrafica"]
            if a["name"]!=name or a["sha256"]!=item["source_sha256"]:
                raise ValueError("Cross-quarter original archive fingerprint changed")
            if item["original_source_rows"]!=source[y,q]["original_registry_rows"]:
                raise ValueError("Cross-quarter original row source count disagrees with S04")
            if (item["canonical_rows"]+item["source_duplicates"]!=item["original_source_rows"] or
                item["real_sql_reimport_inserted_rows"]!=0 or
                item["individual_source_field_by_field_verified"] is not True):
                raise ValueError("Original SQL row reconciliation lost facts")
            total+=item["canonical_rows"]
            parsed.append((y,q))
        pair=tuple(parsed)
        if pair not in EXPECTED_CROSS_PAIRS or pair in seen:
            raise ValueError("Duplicate or unexpected consecutive-quarter integration")
        seen.add(pair)
        if x["total_canonical_original_rows_checked"]!=total:
            raise ValueError("Two-quarter SQL combined cardinality mismatch")
        records.append({"quarters":[{"year":y,"quarter":q} for y,q in pair],
              "source_correct_original_sql_rows":total,
              "genuine_reused_station_ids":x["cross_quarter_reused_original_station_ids"]})
    if seen!=EXPECTED_CROSS_PAIRS:raise ValueError("Not all required cross-quarter source pairs verified")
    return sorted(records,key=lambda r:r["quarters"][0]["year"])

def collect(directory,basename,count):
    paths=list(directory.glob("**/"+basename))
    if len(paths)!=count:
        raise ValueError("Expected "+str(count)+" original CI evidences "+basename+", got "+str(len(paths)))
    return [json.loads(p.read_text(encoding="utf-8")) for p in paths]

def certify(sql_dir,joins_dir,cross_dir,sql_run,join_run,cross_run,output_dir):
    idx=load_index()
    full=json.loads(HISTORY.read_text(encoding="utf-8"))
    verified=compute(sql_dir,sql_run)
    joins=verify_joins(collect(joins_dir,"s08_sql_join_evidence.json",2),idx)
    pairs=verify_cross_quarters(collect(cross_dir,"cross_quarter_sql_evidence.json",2),idx,full)
    if (verified["all_original_source_rows"]!=94610645 or
        verified["all_unique_historical_sql_rows_exactly_verified"]!=94609790 or
        verified["source_reconstruction_count"]!=30008 or
        verified["identical_original_duplicate_rows_excluded_only_from_canonical_keys"]!=855 or
        verified["second_sql_load_inserted_rows"]!=0 or
        verified["quarantined_source_rows"]!=0):
        raise ValueError("Historical MIMIT registry full-source SQL S09 invariants broken")
    result={"stage":"S09 · Analysis Ready: original MIMIT historical station registry ONLY",
       "certification_version":"MIMIT-HISTORICAL-STATION-REGISTRY-2026-11-23",
       "source_vintage":"47 original 2015-Q1–2026-Q3 quarterly MIMIT registry releases",
       "official_source":OFFICIAL,"source_archive_count":47,
       "original_stored_dual_feed_archive_count":94,
       "original_registry_source_rows":94610645,
       "exact_original_unique_canonical_station_day_rows":94609790,
       "reconstructed_original_width_defect_rows":30008,
       "duplicate_byte_identical_original_station_day_rows":855,
       "unrecoverable_source_rows":0,
       "source_gaps_and_invalid_geographies_remain_unfilled":True,
       "real_original_source_all_quarters_SQL_2022_verified":True,
       "original_values_field_by_field_SQL_verified":True,
       "all_quarters_repeat_import_zero_inserts":True,
       "all_quarters_deliberate_SQL_corruption_rolled_back":True,
       "cross_source_exact_day_join_tests":joins,
       "multi_quarter_single_database_proofs":pairs,
       "historical_station_price_dataset_S09":False,
       "historical_price_full_source_SQL_import_claimed":False,
       "database_integration_environment":"ephemeral isolated SQL Server 2022 in GitHub Actions; permanent WDS database not yet populated",
       "ci_source_S05":"https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45156535194",
       "ci_source_S06":"https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45156535165",
       "ci_registry_SQL_47":"https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/"+str(sql_run),
       "ci_price_registry_join":"https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/"+str(join_run),
       "ci_cross_quarter_SQL":"https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/"+str(cross_run),
       "full_original_SQL_evidence":verified}
    output_dir.mkdir(parents=True,exist_ok=True)
    (output_dir/"s09_evidence.json").write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    document=f"""# MIMIT historical station registry — S09 certification

**S09 · Analysis Ready for the source-frozen historical registry, 2015-Q1–2026-Q3** (47 verified original quarters, 47 original registry archives). Version: **MIMIT-HISTORICAL-STATION-REGISTRY-2026-11-23**.

## Original source and certification scope

- First-party source: [MIMIT historical archive]({OFFICIAL}). Complete 47-quarter dual-feed originals are preserved externally as [94 immutable, SHA-256-verified GitHub Release assets](../mimit-station-prices/manifest/github_release_assets.json).
- Requested 1970 floor is constrained by the actual archive availability, beginning 2015. Source-vintage upper limit is **2026 Q3**; no future or unobserved dates have been invented.
- {result['original_registry_source_rows']:,} original source station-day rows → **{result['exact_original_unique_canonical_station_day_rows']:,}** canonical unique station/day rows, **{result['duplicate_byte_identical_original_station_day_rows']:,}** exactly identical original duplicates (retained in TARs, not duplicated in SQL). All **{result['reconstructed_original_width_defect_rows']:,}** malformed source field widths were handled by auditable original-byte-linked rules; **0** unrecoverable rows remain.
- S05 classified source abnormalities; S06 normalization preserves full original text and SHA identifiers. Original missing dates and anomalous/missing geocoordinates are not forward-filled, interpolated or substituted.
- Real SQL Server 2022 S07 proved each of the 47 entire original quarters with every normalized field compared to SQL; subsequent full import inserted **0** records in each quarter; deliberate source-data mutation was detected and rolled back. Tests ran in isolated CI databases, **not** a claimed permanently populated WDS database.

## Verified cross-source and cross-quarter checks

- Real MIMIT price-to-registry same-day SQL LEFT JOIN: **{joins['summary']['price_rows']:,}** original Benzina/Gasolio daily price facts tested on two first-party source days; **{joins['summary']['matched']:,}** had same-day anagrafica and **{joins['summary']['unmatched']:,}** retained NULL geography, without importing attributes from another date. This is a **targeted real-SQL source join test**, not full original historical price-series SQL certification.
- Complete adjacent original registry quarters coexisted in one isolated SQL Server DB for **2015 Q4 → 2016 Q1** and **2026 Q2 → 2026 Q3**. Original station IDs, quarterly SHA relationships, all facts, repeated imports and a deliberate corruption/rollback were checked.
- SQL entities: [registry schema 008](../../database/schema/008_station_registry_snapshots.sql), [lossless historical manager widening 024](../../database/schema/024_mimit_registry_original_manager_unbounded.sql); actual-source normalizer and SQL loader remain in this dataset directory.

## Reproducibility and limitations

[Machine-readable full S09 evidence](processed/2015_2026_historical_registry_s09_evidence.json) includes all 47 source SHA256s, original source/SQL row counts, normalized checksums and SQL proof references. Original CSV TARs remain unchanged in their Release assets; heavy source-derived normalized files are deterministic and reproducible from immutable originals, not misrepresented as committed Git blobs.

**Not covered by this S09:** the separate **2015–2026 historical station-price dataset**, which remains at its independently evidenced lifecycle stage; the MIMIT single-current-day 2026-11-22 dataset has its own distinct S09 certificate. Source-coordinate uncertainty, genuine missing source days and unmatched historical price observations remain caveats.

## Evidence runs

- [S04 full original source audit](processed/2015_2026_full_source_s04_qa.json)
- [S05 full original source recovery](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45156535194)
- [S06 complete original-source normalized history](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45156535165)
- [S07 47-quarter real SQL original-source proof](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/{sql_run})
- [S08 original same-day price/registry join](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/{join_run})
- [S08 adjacent-original-quarter shared-database proof](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/{cross_run})
"""
    (output_dir/"CERTIFICATION.md").write_text(document,encoding="utf-8")
    print("MIMIT_HISTORICAL_REGISTRY_S09_CERTIFICATION_CHECKS_PASSED",
          json.dumps({k:v for k,v in result.items() if k!="full_original_SQL_evidence"},ensure_ascii=False))
    return result
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--sql-dir",type=Path,required=True)
    p.add_argument("--joins-dir",type=Path,required=True)
    p.add_argument("--cross-dir",type=Path,required=True)
    p.add_argument("--sql-run",required=True)
    p.add_argument("--join-run",required=True)
    p.add_argument("--cross-run",required=True)
    p.add_argument("--output-dir",type=Path,required=True)
    x=p.parse_args()
    certify(x.sql_dir,x.joins_dir,x.cross_dir,x.sql_run,x.join_run,x.cross_run,x.output_dir)
