#!/usr/bin/env python3
"""Idempotently ingest canonical MASE weekly observations into wds.fuel_prices.

Default: offline validation/preview; --apply creates canonical SQL structures,
writes facts transactionally and verifies every row. --check never commits.
Requires pyodbc/ODBC Driver 18 only for database operations.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import sys
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

from prepare_weekly import analyze, FIELDS, HERE, RAW_FILE, OUT, SOURCE_ID, SOURCE_URL

ROOT = HERE.parents[2]
SOURCE_PATH = RAW_FILE.relative_to(ROOT).as_posix()
MONTHLY_DIR = HERE.parent / "mase-monthly-prices"
sys.path.insert(0, str(MONTHLY_DIR))
from load_canonical_sqlserver import connect_sqlserver, check_contract, install_schema

SQL_DIR = ROOT / "01-data-collection" / "database" / "schema"
CSV_ALL = OUT / "fuel_prices_weekly_all.csv"
REPORT = OUT / "validation_report.json"
COLUMNS = (
    "source_id", "source_snapshot_sha256", "country_code", "period_start",
    "frequency", "fuel_type", "fuel_grade", "service_mode", "source_product_code",
    "retail_price_eur_l", "net_price_eur_l", "vat_eur_l", "excise_eur_l",
    "source_report_date",
)


def validated_rows(raw_path: Path = RAW_FILE, csv_path: Path = CSV_ALL,
                   report_path: Path = REPORT) -> tuple[list[tuple], dict]:
    raw = raw_path.read_bytes()
    official_sha = hashlib.sha256(raw).hexdigest()
    saved = json.loads(report_path.read_text(encoding="utf-8"))
    if saved.get("source_sha256") != official_sha:
        raise ValueError("Raw SHA-256 differs from recorded validation report")
    recreated, _, computed = analyze(raw, strict_study=False)
    if {k: v for k, v in saved.items() if k != "generated_at_utc"} != computed:
        raise ValueError("Stored quality report differs from reproducible source audit")
    with csv_path.open("r", newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != FIELDS:
            raise ValueError("Normalized CSV column contract changed")
        parsed = list(reader)
    if parsed != recreated:
        raise ValueError("Normalized CSV differs from original-source transformation")
    if saved["study_window"]["actual_rows"] < 700:
        raise ValueError("Study window unexpectedly sparse")
    if not parsed:
        raise ValueError("Empty normalized weekly data")
    sql_rows = []
    for row in parsed:
        if row["source_id"] != SOURCE_ID:
            raise ValueError("Source identifier mismatch")
        if any(row[field] != "" for field in ("net_price_eur_l", "vat_eur_l", "excise_eur_l")):
            raise ValueError("Tax components must remain NULL when absent in source")
        week = date.fromisoformat(row["date"])
        obs = date.fromisoformat(row["report_date"])
        if week.weekday() != 0 or not (0 <= (obs - week).days <= 14):
            raise ValueError(f"Invalid source reporting/reference date pair {row['date']}")
        sql_rows.append((
            SOURCE_ID, official_sha, row["country_code"], week,
            row["frequency"], row["fuel_type"], "source_defined",
            row["service_mode"], int(row["product_code"]),
            Decimal(row["retail_price_eur_l"]), None, None, None, obs,
        ))
    return sql_rows, saved


def install_weekly_schema(cur) -> None:
    install_schema(cur)  # Proven monthly integration schema, 001 through 004.
    for filename in ("005_weekly_source_report_date.sql", "006_weekly_view.sql"):
        cur.execute((SQL_DIR / filename).read_text(encoding="utf-8"))
    check_weekly_contract(cur)


def check_weekly_contract(cur) -> None:
    check_contract(cur)
    cur.execute("SELECT COL_LENGTH('wds.fuel_prices', 'source_report_date')")
    if cur.fetchone()[0] is None:
        raise ValueError("Missing canonical weekly source_report_date column")
    cur.execute("SELECT OBJECT_ID('wds.v_fuel_prices_weekly', 'V')")
    if cur.fetchone()[0] is None:
        raise ValueError("Missing canonical weekly analytical view")


def register_source(cur, raw_sha: str) -> None:
    cur.execute("SELECT category, dataset_slug FROM wds.data_sources WHERE source_id=?", SOURCE_ID)
    existing = cur.fetchone()
    if existing is None:
        cur.execute("""
            INSERT INTO wds.data_sources (source_id, category, dataset_slug, official_url)
            VALUES (?, 'fuel-market', 'mase-weekly-prices', ?)
        """, SOURCE_ID, SOURCE_URL)
    elif tuple(existing) != ("fuel-market", "mase-weekly-prices"):
        raise ValueError("Weekly source ID assigned to a different dataset")

    cur.execute("""
        SELECT raw_file_path FROM wds.source_snapshots
        WHERE source_id=? AND snapshot_sha256=?
    """, SOURCE_ID, raw_sha)
    found = cur.fetchone()
    if found is None:
        cur.execute("""
            INSERT INTO wds.source_snapshots
              (source_id, snapshot_sha256, raw_file_path, retrieved_at, published_at)
            VALUES (?, ?, ?, NULL, NULL)
        """, SOURCE_ID, raw_sha, SOURCE_PATH)
    elif found[0] != SOURCE_PATH:
        raise ValueError("Raw SHA already assigned to a different input path")


def db_rows(cur) -> list[tuple]:
    cur.execute("""
        SELECT source_id, source_snapshot_sha256, country_code, period_start,
               frequency, fuel_type, fuel_grade, service_mode, source_product_code,
               retail_price_eur_l, net_price_eur_l, vat_eur_l, excise_eur_l,
               source_report_date
        FROM wds.fuel_prices WHERE source_id=?
    """, SOURCE_ID)
    return [tuple(r) for r in cur.fetchall()]


def compare(actual: tuple, wanted: tuple) -> bool:
    return (
        actual[1] == wanted[1] and actual[8] == wanted[8]
        and Decimal(str(actual[9])) == wanted[9]
        and actual[10:13] == (None, None, None)
        and actual[13] == wanted[13]
    )


def verify(cur, wanted: list[tuple]) -> dict:
    check_weekly_contract(cur)
    rows = db_rows(cur)
    original = {r[:8]: r for r in rows}
    expected = {r[:8]: r for r in wanted}
    if len(rows) != len(wanted) or original.keys() != expected.keys():
        raise ValueError("SQL record count or source-week keys differ from normalized CSV")
    for key, desired in expected.items():
        if not compare(original[key], desired):
            raise ValueError(f"SQL value/provenance mismatch at {key}")
    cur.execute("""
        SELECT COUNT(*) FROM wds.v_fuel_prices_weekly
        WHERE source_id=? AND country_code='IT' AND frequency='week'
    """, SOURCE_ID)
    views = cur.fetchone()[0]
    if views != len(wanted):
        raise ValueError("Weekly SQL view dropped or duplicated source rows")
    study = sum(2019 <= r[3].year <= 2025 for r in rows)
    if study != 726:
        raise ValueError("Expected 726 observed weekly fuel rows in 2019-2025")
    cur.execute("""
        SELECT COUNT(*) FROM wds.fuel_prices p
        LEFT JOIN wds.source_snapshots s
          ON s.source_id = p.source_id
         AND s.snapshot_sha256 = p.source_snapshot_sha256
        WHERE p.source_id=? AND s.source_id IS NULL
    """, SOURCE_ID)
    if cur.fetchone()[0]:
        raise ValueError("Weekly records with orphaned provenance")
    return {"db_rows": len(rows), "study_rows": study, "view_rows": views,
            "source_id": SOURCE_ID, "source_sha256": wanted[0][1]}


def apply(cur, wanted: list[tuple]) -> dict:
    install_weekly_schema(cur)
    register_source(cur, wanted[0][1])
    inserted = skipped = 0
    for row in wanted:
        key = (row[0], row[2], row[3], row[4], row[5], row[6], row[7])
        cur.execute("""
            SELECT source_id, source_snapshot_sha256, country_code, period_start,
                   frequency, fuel_type, fuel_grade, service_mode, source_product_code,
                   retail_price_eur_l, net_price_eur_l, vat_eur_l, excise_eur_l,
                   source_report_date
            FROM wds.fuel_prices WITH (UPDLOCK, HOLDLOCK)
            WHERE source_id=? AND country_code=? AND period_start=?
              AND frequency=? AND fuel_type=? AND fuel_grade=? AND service_mode=?
        """, *key)
        existing = cur.fetchone()
        if existing is not None:
            if not compare(tuple(existing), row):
                raise ValueError(f"Conflicting existing weekly row (not overwritten): {key}")
            skipped += 1
            continue
        cur.execute("""
            INSERT INTO wds.fuel_prices
              (source_id, source_snapshot_sha256, country_code, period_start,
               frequency, fuel_type, fuel_grade, service_mode, source_product_code,
               retail_price_eur_l, net_price_eur_l, vat_eur_l, excise_eur_l,
               source_report_date)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, *row)
        inserted += 1
    result = verify(cur, wanted)
    result.update(inserted=inserted, skipped=skipped)
    return result


def run_database(mode: str, rows: list[tuple]) -> dict:
    conn = connect_sqlserver()
    try:
        cur = conn.cursor()
        if mode == "apply":
            result = apply(cur, rows)
            conn.commit()
        else:
            result = verify(cur, rows)
            conn.rollback()
        return result
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    modes = p.add_mutually_exclusive_group()
    modes.add_argument("--apply", action="store_true")
    modes.add_argument("--check", action="store_true")
    p.add_argument("--audit-output", type=Path)
    args = p.parse_args()
    rows, report = validated_rows()
    print(f"Offline QA: {len(rows)} normalized weekly observations; "
          f"{report['study_window']['actual_rows']} 2019–2025; "
          f"{len(report['study_window']['missing_weeks'])} missing weeks")
    if not (args.apply or args.check):
        print("Preview only; --apply inserts into SQL Server and --check audits it.")
        return
    mode = "apply" if args.apply else "check"
    result = run_database(mode, rows)
    print(json.dumps({"mode": mode, **result}, indent=2))
    if args.audit_output:
        payload = {
            "mode": mode, "checked_at_utc": datetime.now(timezone.utc).isoformat(),
            "database": os.environ["WDS_DB_NAME"], "validation": result,
        }
        args.audit_output.write_text(json.dumps(payload, indent=2)+"\n", encoding="utf-8")


if __name__ == "__main__":
    main()
