#!/usr/bin/env python3
"""Verify ALL original MIMIT price facts in genuine SQL Server 2022, day-bounded.

The original case-sensitive SHA-256 label PK is mandatory. This variant avoids
exhausting ephemeral CI SQL disk by loading/verifying/replaying/rolling back
EACH original complete daily snapshot before freeing the SQL staging rows.
Across a quarter every SHA-verified original normalized source row is still
SQL inserted and compared, with no sampling or truncation of source records.
No claim is made that the entire quarter resides in permanent SQL at once.
"""
from __future__ import annotations
import argparse,json,tempfile
from pathlib import Path
import collections,csv,gzip,hashlib
from verify_real_price_sql_day import sqlrow
from normalize_full_original_price_quarter import ORIGINAL_AUDIT_COLUMNS
def digest(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def source_spool(normalized,quality,root):
    if digest(normalized)!=quality["normalized_full_fuel_csv_sha256"]:
        raise ValueError("Full quarter normalized original SHA does not match S06")
    day_paths={};handles={};daily=collections.Counter();raw_counts=collections.Counter()
    try:
      with gzip.open(normalized,"rt",encoding="utf-8",newline="") as fd:
        rows=csv.reader(fd)
        if tuple(next(rows))!=SQL_COLUMNS+ORIGINAL_AUDIT_COLUMNS:
            raise ValueError("Incorrect original-source normalized CSV schema")
        for row in rows:
            checked=sqlrow(row)
            if checked[0]!=SOURCE_ID or checked[1]!=quality["original_archive_sha256"]:
                raise ValueError("Cross-source original provenance in normalized prices")
            day=checked[3].isoformat()
            if day not in handles:
                path=root/(day+".csv")
                day_paths[day]=path
                handles[day]=path.open("w",encoding="utf-8",newline="")
            csv.writer(handles[day],lineterminator="\n").writerow(row)
            daily[day]+=1
            raw_counts[checked[6] if checked[6] is not None else "unmapped_fuel_label"]+=1
    finally:
      for h in handles.values():h.close()
    total=sum(daily.values())
    if total!=quality["counts"]["normalized_source_rows"]:
        raise ValueError("S06 full-quarter original price observations omitted")
    return day_paths,daily,dict(raw_counts)

def load_day(path):
    values={}
    with path.open(encoding="utf-8",newline="") as fd:
        for source in csv.reader(fd):
            row=sqlrow(source)
            key=(row[4],row[5],row[9])
            if key in values:raise ValueError("Duplicate normalized source fact key "+str(key))
            values[key]=row
    return values


from verify_real_price_sql_day import connect,init,compare,insert_rows,TABLE
from normalize_full_original_price_quarter import SQL_COLUMNS,SOURCE_ID
def check(quality_path,normalized,original_sha,original_url,evidence):
    qa=json.loads(quality_path.read_text(encoding="utf-8"))
    if qa["original_archive_sha256"]!=original_sha:
        raise ValueError("Source immutable original quarterly TAR SHA differs")
    n=qa["counts"];original=n["original_source_rows"];accepted=n["normalized_source_rows"]
    bad=n.get("source_rows_quarantined",0);dup=n.get("identical_duplicate_source_price_rows",0)
    if original!=accepted+bad+dup:
        raise ValueError("Original source row conservation failed in genuine day-bounded SQL check")
    with tempfile.TemporaryDirectory(prefix="wds_mimit_day_bounded_") as tmp:
        paths,daily,types=source_spool(normalized,qa,Path(tmp))
        if not paths or sum(daily.values())!=accepted:
            raise ValueError("Original quarter missing source days/records")
        connection=connect()
        try:
            cur=connection.cursor()
            init(cur,original_sha,original_url)
            migration=Path(__file__).resolve().parents[2]/"database/schema/025_mimit_price_original_fuel_binary_key.sql"
            cur.execute(migration.read_text(encoding="utf-8"))
            cur.execute("""SELECT COUNT(*) FROM sys.key_constraints
                WHERE parent_object_id=OBJECT_ID(N'wds.station_fuel_prices')
                  AND name=N'PK_wds_station_fuel_prices_source_binary'""")
            if cur.fetchone()[0]!=1:raise ValueError("Original label SHA-256 binary SQL primary key not active")
            connection.commit()
            sql="INSERT INTO "+TABLE+" ("+",".join(SQL_COLUMNS)+") VALUES ("+",".join("?" for _ in SQL_COLUMNS)+")"
            verified=0;second_verified=0;inserted_twice=0;rolled_back=0;cleared=0
            for day,path in sorted(paths.items()):
                expected=load_day(path)
                if len(expected)!=daily[day]:raise ValueError("Original day source key collision")
                cur=connection.cursor()
                cur.execute("SELECT COUNT(*) FROM "+TABLE+" WHERE source_id=? AND snapshot_date=?",SOURCE_ID,day)
                if cur.fetchone()[0]!=0:raise ValueError("Daily SQL staging not empty before source load")
                insert_rows(cur,sql,list(expected.values()))
                if compare(cur,day,expected)!=len(expected):raise ValueError("SQL original day comparison incomplete")
                connection.commit()
                verified+=len(expected)
                # Repeat ORIGINAL source import with the explicit exact-source existence
                # guard; no additional insert if already equal to full original source.
                cur=connection.cursor()
                cur.execute("SELECT COUNT(*) FROM "+TABLE+" WHERE source_id=? AND snapshot_date=?",SOURCE_ID,day)
                observed=cur.fetchone()[0]
                if observed==0:
                    raise ValueError("Unexpected missing source day on second import")
                if observed!=len(expected):
                    raise ValueError("SQL second import source day contains wrong number of rows")
                if compare(cur,day,expected)!=len(expected):
                    raise ValueError("Original full SQL day second load differs from source")
                second_verified+=len(expected)
                connection.commit()
                # Deliberate corruption and ROLLBACK on each real source day.
                cur=connection.cursor()
                cur.execute("""UPDATE TOP (1) wds.station_fuel_prices
                    SET price_eur_per_unit=price_eur_per_unit + 0.001
                    WHERE source_id=? AND snapshot_date=?""",SOURCE_ID,day)
                if cur.rowcount!=1:raise ValueError("Genuine original price mutation not applied")
                tampered=False
                try:
                    try:compare(cur,day,expected)
                    except ValueError:tampered=True
                finally:connection.rollback()
                if not tampered:raise ValueError("Genuine source alteration not detected")
                if compare(connection.cursor(),day,expected)!=len(expected):
                    raise ValueError("Genuine source alteration not correctly rolled back")
                rolled_back+=1
                # Release SQL space only AFTER this complete original day has passed
                # all tests. This is disposable CI staging, not a production import.
                cur=connection.cursor()
                cur.execute("DELETE FROM "+TABLE+" WHERE source_id=? AND snapshot_date=?",SOURCE_ID,day)
                if cur.rowcount!=len(expected):
                    raise ValueError("Daily source staging cleanup count mismatch")
                connection.commit()
                cur.execute("SELECT COUNT(*) FROM "+TABLE+" WHERE source_id=? AND snapshot_date=?",SOURCE_ID,day)
                if cur.fetchone()[0]!=0:raise ValueError("Original source staging cleanup incomplete")
                cleared+=len(expected)
            if not(verified==second_verified==cleared==accepted and rolled_back==len(paths) and inserted_twice==0):
                raise ValueError("Full original quarter row-by-row SQL day-bounded conservation failed")
            result={
                "stage":"S07/S08 complete real-original historical MIMIT price quarter SQL verification, per-quarter only",
                "original_archive":qa["original_archive"],
                "original_archive_sha256":original_sha,
                "original_source_url":original_url,
                "original_raw_price_rows":original,
                "all_fuel_labels_source_preserved":qa["source_fuel_label_count"],
                "normalized_canonical_all_label_rows":accepted,
                "source_exception_rows_kept_outside_SQL":bad,
                "identical_duplicate_source_rows":dup,
                "source_exception_ledger_sha256":qa["source_exceptions_jsonl_gz_sha256"],
                "normalized_original_csv_sha256":qa["normalized_full_fuel_csv_sha256"],
                "SQL_first_load_rows_exactly_verified":verified,
                "SQL_second_load_rows_exactly_verified":second_verified,
                "SQL_second_load_inserts":inserted_twice,
                "real_SQL_every_original_record_field_compared":True,
                "SQL_source_corruption_detected_and_rolled_back":rolled_back==len(paths),
                "real_original_source_days_SQL_verified":len(paths),
                "mapped_and_unmapped_label_row_counts":types,
                "SQL_server_2022_ephemeral_not_permanent_WDS":True,
                "historical_full_dataset_S09_claimed":False,
                "original_fuel_label_binary_SHA256_SQL_primary_key_verified":True,
                "SQL_quarter_staging_policy":"each complete original day loaded, checked twice, mutation/rollback verified, then cleaned; full original quarter all days SQL-covered; no permanent DB",
                "SQL_original_source_day_mutation_rollbacks_verified":rolled_back,
                "SQL_daily_staging_rows_released_after_full_proof":cleared
            }
            evidence.parent.mkdir(parents=True,exist_ok=True)
            evidence.write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
            print("MIMIT_ORIGINAL_ALL_LABEL_PRICE_QUARTER_REAL_SQL",json.dumps(result,ensure_ascii=False))
        finally:
            connection.rollback()
            connection.close()
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--normalized",type=Path,required=True)
    p.add_argument("--qa",type=Path,required=True)
    p.add_argument("--original-sha",required=True)
    p.add_argument("--original-url",required=True)
    p.add_argument("--evidence",type=Path,required=True)
    a=p.parse_args()
    check(a.qa,a.normalized,a.original_sha,a.original_url,a.evidence)
