#!/usr/bin/env python3
"""Genuine-original MIMIT consecutive-quarter SQL Server integration proof.

Loads BOTH complete original quarters into one temporary SQL Server DB.
Replays both fully and verifies original SHA/source values, PK isolation,
source provenance, station ID reuse, full row conservation and SQL rollback.
"""
import argparse,json,tempfile
from pathlib import Path
from load_registry_sqlserver import (
    SOURCE_ID,TABLE,connect,setup,spool,apply,check_day,
    expected_for_day,corruption_rollback
)
def run(config,output):
    if len(config)!=2:raise ValueError("Expect exactly two source-backed adjacent quarters")
    datasets=[]
    with tempfile.TemporaryDirectory(prefix="wds_mimit_crossquarter_") as temp:
        for i,p in enumerate(config):
            qa=json.loads(Path(p["qa"]).read_text(encoding="utf-8"))
            if qa["source_archive_sha256"]!=p["sha256"]:
                raise ValueError("Official original SHA mismatch for pair part "+str(i))
            if qa["counts"].get("quarantined_rows",0):
                raise ValueError("Cannot prove source integrity while quarantine remains")
            path=Path(temp)/str(i)
            path.mkdir()
            byday,day_counts,ids=spool(Path(p["normalized"]),qa,path)
            if not byday or set(byday).intersection({day for q in datasets for day in q["byday"]}):
                raise ValueError("Quarter day ranges overlap or source is empty")
            datasets.append(dict(input=p,qa=qa,byday=byday,day_counts=day_counts,ids=ids))
        if not datasets[0]["byday"].keys() < datasets[1]["byday"].keys():
            if max(datasets[0]["byday"])>=min(datasets[1]["byday"]):
                raise ValueError("Quarter ordering is not strictly chronological")
        common_ids=len(datasets[0]["ids"].intersection(datasets[1]["ids"]))
        if common_ids==0:raise ValueError("Unexpected complete station ID discontinuity")
        conn=connect()
        try:
            reports=[]
            for entry in datasets:
                x=entry["input"]
                setup(conn.cursor(),x["sha256"],x["source_asset_url"])
                conn.commit()
                first=apply(conn,entry["byday"],entry["day_counts"],entry["ids"])
                second=apply(conn,entry["byday"],entry["day_counts"],entry["ids"])
                if first["inserted_rows"]!=entry["qa"]["counts"]["normalized_rows"]:
                    raise ValueError("First SQL import lost original quarter facts")
                if second["inserted_rows"]!=0 or second["original_source_rows_exactly_checked"]!=first["inserted_rows"]:
                    raise ValueError("Reimport not idempotent")
                reports.append({"source_sha256":x["sha256"],"original_name":entry["qa"]["source_archive_name"],
                    "canonical_rows":first["original_source_rows_exactly_checked"],
                    "original_source_rows":entry["qa"]["counts"]["source_rows"],
                    "source_duplicates":entry["qa"]["counts"].get("duplicate_exact_rows",0),
                    "real_sql_reimport_inserted_rows":0,
                    "individual_source_field_by_field_verified":True})
            cur=conn.cursor()
            cur.execute("""SELECT source_snapshot_sha256,COUNT(*) FROM wds.station_registry_snapshots
                         WHERE source_id=? GROUP BY source_snapshot_sha256""",SOURCE_ID)
            actual={row[0]:int(row[1]) for row in cur.fetchall()}
            expected={x["source_sha256"]:x["canonical_rows"] for x in reports}
            if actual!=expected:raise ValueError("Cross-quarter SQL source SHA/row counts do not reconcile")
            # Re-verify the boundary days from BOTH originals after loading the second quarter.
            for entry in datasets:
                for day in (min(entry["byday"]),max(entry["byday"])):
                    got=check_day(conn.cursor(),day,expected_for_day(entry["byday"][day]))
                    if got!=entry["day_counts"][day]:raise ValueError("Cross-quarter boundary source changed")
            # After both original quarters coexist, another complete replay remains a no-op.
            final=[]
            for entry in datasets:
                v=apply(conn,entry["byday"],entry["day_counts"],entry["ids"])
                if v["inserted_rows"]!=0:raise ValueError("Cross-quarter third replay duplicated facts")
                final.append(v)
            if not corruption_rollback(conn,datasets[0]["byday"]):
                raise ValueError("Deliberate cross-quarter SQL mutation passed undetected")
            output.parent.mkdir(parents=True,exist_ok=True)
            evidence={"stage":"S08 genuine consecutive-quarter multi-source SQL join/integrity proof",
                 "SQL_environment":"one isolated real SQL Server 2022 DB containing both full original quarters",
                 "source_paired_original_sha_and_counts":reports,
                 "same_physical_SQL_database_contains_both_original_quarters":True,
                 "total_canonical_original_rows_checked":sum(x["canonical_rows"] for x in reports),
                 "distinct_original_source_archives":len(actual),
                 "cross_quarter_reused_original_station_ids":common_ids,
                 "all_original_boundary_days_rechecked_after_second_import":True,
                 "third_full_import_inserted_rows":sum(x["inserted_rows"] for x in final),
                 "corruption_after_two_quarters_detected_and_rolled_back":True,
                 "original_source_files_mutated":False,"permanent_sql_database_populated":False}
            output.write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
            print("MIMIT_CROSS_QUARTER_SQL_PROOF",json.dumps(evidence,ensure_ascii=False))
            return evidence
        except Exception:conn.rollback();raise
        finally:conn.close()
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--input",type=Path,required=True)
    p.add_argument("--evidence",type=Path,required=True)
    a=p.parse_args()
    run(json.loads(a.input.read_text(encoding="utf-8")),a.evidence)
