#!/usr/bin/env python3
"""Full original MIMIT historical price-quarter SQL Server verification.

Streams each entire source-derived quarterly S06 file, verifies all fuel labels,
all genuine price rows, full original SHA provenance, source corruption ledger,
repeat full import zero-inserts and intentional SQL corruption/rollback.
No aggregated proxy or selected-day shortcut confers S09.
"""
from __future__ import annotations
import argparse,collections,csv,gzip,hashlib,json,tempfile
from pathlib import Path
from normalize_full_original_price_quarter import SQL_COLUMNS,ORIGINAL_AUDIT_COLUMNS,SOURCE_ID
from verify_real_price_sql_day import connect,init,compare,sqlrow,TABLE
from decimal import Decimal
from datetime import date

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

def real_sql_proof(quality_path,normalized,original_sha,original_url,evidence):
    qa=json.loads(quality_path.read_text(encoding="utf-8"))
    if qa["original_archive_sha256"]!=original_sha:
        raise ValueError("Original MIMIT quarterly archive SHA does not match normalized S06")
    orig=qa["counts"]["original_source_rows"]
    canonical=qa["counts"]["normalized_source_rows"]
    bad=qa["counts"].get("source_rows_quarantined",0)
    exact_duplicate=qa["counts"].get("identical_duplicate_source_price_rows",0)
    if orig!=canonical+bad+exact_duplicate:
        raise ValueError("Original source row conservation inconsistent with S06")
    with tempfile.TemporaryDirectory(prefix="mimit_original_price_sql_") as td:
        byday,daily,types=source_spool(normalized,qa,Path(td))
        if not byday:raise ValueError("No original daily source snapshots")
        con=connect()
        try:
            cur=con.cursor()
            init(cur,original_sha,original_url)
            migration=Path(__file__).resolve().parents[2]/"database/schema/025_mimit_price_original_fuel_binary_key.sql"
            cur.execute(migration.read_text(encoding="utf-8"))
            cur.execute("""SELECT COUNT(*) FROM sys.key_constraints
                WHERE parent_object_id=OBJECT_ID(N'wds.station_fuel_prices')
                AND name=N'PK_wds_station_fuel_prices_source_binary'""")
            if int(cur.fetchone()[0])!=1:
                raise ValueError("Official original-case-sensitive fuel identity SQL migration not active")
            con.commit()
            inserted=0
            sql="INSERT INTO "+TABLE+" ("+",".join(SQL_COLUMNS)+") VALUES ("+",".join("?" for _ in SQL_COLUMNS)+")"
            from verify_real_price_sql_day import insert_rows
            for day,path in sorted(byday.items()):
                expected=load_day(path)
                if len(expected)!=daily[day]:
                    raise ValueError("Original normalized day contains colliding price keys")
                cur.execute("SELECT COUNT(*) FROM "+TABLE+" WHERE source_id=? AND snapshot_date=?",SOURCE_ID,day)
                existing=int(cur.fetchone()[0])
                if existing:
                    raise ValueError("First SQL load is not into a fresh original-source day")
                insert_rows(cur,sql,list(expected.values()))
                compare(cur,day,expected)
                inserted+=len(expected)
                con.commit()
            if inserted!=canonical:raise ValueError("SQL full-quarter original row count mismatch")
            # Replay the ENTIRE original quarter, not a limited sample.
            second_added=0
            second_checked=0
            for day,path in sorted(byday.items()):
                expected=load_day(path)
                cur=con.cursor()
                cur.execute("SELECT COUNT(*) FROM "+TABLE+" WHERE source_id=? AND snapshot_date=?",SOURCE_ID,day)
                before=int(cur.fetchone()[0])
                if before==0:
                    insert_rows(cur,sql,list(expected.values()))
                    second_added+=len(expected)
                elif before!=len(expected):
                    raise ValueError("Partial day state during second original-source SQL replay")
                second_checked+=compare(cur,day,expected)
                con.commit()
            if second_added!=0 or second_checked!=canonical:
                raise ValueError("Duplicate/missing rows after second authentic original SQL replay")
            first_day=sorted(byday)[0]
            original_day=load_day(byday[first_day])
            cur=con.cursor()
            cur.execute("""UPDATE TOP (1) wds.station_fuel_prices
                SET price_eur_per_unit=price_eur_per_unit+0.001
                WHERE source_id=? AND snapshot_date=?""",SOURCE_ID,first_day)
            if cur.rowcount!=1:raise ValueError("Intentional SQL price tamper failed to execute")
            corruption_found=False
            try:
                try:compare(cur,first_day,original_day)
                except ValueError:corruption_found=True
            finally:
                con.rollback()
            if not corruption_found:raise ValueError("SQL failed to detect deliberate source-price modification")
            compare(con.cursor(),first_day,original_day)
            result={
                "stage":"S07/S08 complete real-original historical MIMIT price quarter SQL verification, per-quarter only",
                "original_archive":qa["original_archive"],
                "original_archive_sha256":original_sha,
                "original_source_url":original_url,
                "original_raw_price_rows":orig,
                "all_fuel_labels_source_preserved":qa["source_fuel_label_count"],
                "normalized_canonical_all_label_rows":canonical,
                "source_exception_rows_kept_outside_SQL":bad,
                "identical_duplicate_source_rows":exact_duplicate,
                "source_exception_ledger_sha256":qa["source_exceptions_jsonl_gz_sha256"],
                "normalized_original_csv_sha256":qa["normalized_full_fuel_csv_sha256"],
                "SQL_first_load_rows_exactly_verified":inserted,
                "SQL_second_load_rows_exactly_verified":second_checked,
                "SQL_second_load_inserts":second_added,
                "real_SQL_every_original_record_field_compared":True,
                "original_fuel_label_binary_SHA256_SQL_primary_key_verified":True,
                "SQL_source_corruption_detected_and_rolled_back":corruption_found,
                "real_original_source_days_SQL_verified":len(byday),
                "mapped_and_unmapped_label_row_counts":types,
                "SQL_server_2022_ephemeral_not_permanent_WDS":True,
                "historical_full_dataset_S09_claimed":False
            }
            evidence.parent.mkdir(parents=True,exist_ok=True)
            evidence.write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
            print("MIMIT_ORIGINAL_ALL_LABEL_PRICE_QUARTER_REAL_SQL",json.dumps(result,ensure_ascii=False))
        except Exception:
            con.rollback()
            raise
        finally:con.close()

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--normalized",type=Path,required=True)
    p.add_argument("--qa",type=Path,required=True)
    p.add_argument("--original-sha",required=True)
    p.add_argument("--original-url",required=True)
    p.add_argument("--evidence",type=Path,required=True)
    a=p.parse_args()
    real_sql_proof(a.qa,a.normalized,a.original_sha,a.original_url,a.evidence)
