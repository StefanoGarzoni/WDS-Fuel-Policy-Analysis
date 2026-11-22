#!/usr/bin/env python3
"""Exact original-source Brent SQL Server S07/S08 loader and read-only auditor.

Default mode validates raw + normalized files offline, without SQL writes.
--apply installs canonical DDL and inserts atomically, without changing
existing historical observations. --check audits an existing database.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
from datetime import date
from decimal import Decimal
from pathlib import Path

from prepare_brent import (
    HERE, RAW, PROCESSED, FIELDS, SOURCE_ID, SOURCE_URL, analyze
)

ROOT = HERE.parents[2]
SCHEMA = ROOT / "01-data-collection" / "database" / "schema"
NORMALIZED = PROCESSED / "brent_usd_barrel_daily_all.csv"
QA = PROCESSED / "validation_report.json"
SQL_FIELDS = (
    "source_id", "source_snapshot_sha256", "observation_date",
    "commodity_code", "quote_currency", "quote_unit",
    "source_quote_text", "price_per_unit"
)


def validated_rows() -> tuple[list[tuple], dict]:
    if not RAW.is_file() or not NORMALIZED.is_file() or not QA.is_file():
        raise ValueError("Immutable original, normalized CSV, or QA report is absent")
    observations, computed = analyze(RAW.read_bytes())
    original_report = json.loads(QA.read_text(encoding="utf-8"))
    if computed != original_report:
        raise ValueError("Normalized source QA report is not reproducible")
    with NORMALIZED.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != list(FIELDS):
            raise ValueError("Brent canonical CSV header does not match schema")
        disk = [tuple(line[k] for k in FIELDS) for line in reader]
    if disk != observations:
        raise ValueError("Brent normalized rows differ from original-source replay")
    result = [
        (r[0], r[1], date.fromisoformat(r[2]), *r[3:7], Decimal(r[7]))
        for r in observations
    ]
    return result, computed


def connect():
    try:
        import pyodbc
    except ImportError as exc:
        raise RuntimeError("Install pyodbc only when requesting SQL Server operations") from exc
    required = ("WDS_DB_SERVER", "WDS_DB_NAME", "WDS_DB_USER", "WDS_DB_PASSWORD")
    missing = [key for key in required if not os.getenv(key)]
    if missing:
        raise RuntimeError("Missing authorized SQL connection variables: " + ", ".join(missing))
    db = os.environ["WDS_DB_NAME"]
    if db.lower() in {"master", "model", "msdb", "tempdb"}:
        raise ValueError("Refusing a SQL Server system database")
    driver = os.getenv("WDS_DB_DRIVER", "ODBC Driver 18 for SQL Server")
    return pyodbc.connect(
        f"DRIVER={{{driver}}};SERVER={os.environ['WDS_DB_SERVER']};DATABASE={db};"
        f"UID={os.environ['WDS_DB_USER']};PWD={os.environ['WDS_DB_PASSWORD']};"
        f"Encrypt={os.getenv('WDS_DB_ENCRYPT', 'yes')};"
        f"TrustServerCertificate={os.getenv('WDS_DB_TRUST_SERVER_CERTIFICATE', 'no')};",
        autocommit=False, timeout=20
    )


def install_schema(cur):
    for sql_name in (
        "001_provenance.sql", "010_exchange_rates.sql",
        "012_oil_market_prices.sql", "013_brent_fx_daily_view.sql",
        "014_brent_monthly_view.sql"
    ):
        cur.execute((SCHEMA / sql_name).read_text(encoding="utf-8"))


def contract(cur):
    for name in ("data_sources", "source_snapshots", "oil_market_prices"):
        cur.execute("SELECT OBJECT_ID(?, 'U')", f"wds.{name}")
        if cur.fetchone()[0] is None:
            raise ValueError(f"Missing SQL provenance/market table wds.{name}")
    for name in ("v_brent_eur_daily", "v_brent_monthly"):
        cur.execute("SELECT OBJECT_ID(?, 'V')", f"wds.{name}")
        if cur.fetchone()[0] is None:
            raise ValueError(f"Missing Brent analytical view wds.{name}")
    cur.execute("""SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS
                   WHERE TABLE_SCHEMA='wds' AND TABLE_NAME='oil_market_prices'""")
    columns = {r[0] for r in cur.fetchall()}
    if set(SQL_FIELDS) - columns:
        raise ValueError(f"Wrong Brent SQL columns {sorted(set(SQL_FIELDS) - columns)}")
    cur.execute("""SELECT COUNT(*) FROM sys.key_constraints
                   WHERE parent_object_id=OBJECT_ID('wds.oil_market_prices')
                     AND name='PK_wds_oil_market_prices' AND type='PK'""")
    if cur.fetchone()[0] != 1:
        raise ValueError("Brent SQL primary key missing")
    cur.execute("""SELECT COUNT(*) FROM sys.foreign_keys
                   WHERE parent_object_id=OBJECT_ID('wds.oil_market_prices')
                     AND name='FK_wds_oil_market_prices_snapshot'""")
    if cur.fetchone()[0] != 1:
        raise ValueError("Brent SQL original-snapshot foreign key missing")


def register(cur, sha):
    cur.execute("""SELECT category,dataset_slug FROM wds.data_sources
                   WHERE source_id=?""", SOURCE_ID)
    existing = cur.fetchone()
    if existing is None:
        cur.execute("""INSERT INTO wds.data_sources
                       (source_id,category,dataset_slug,official_url)
                       VALUES (?, 'fuel-market', 'brent-crude', ?)""",
                    SOURCE_ID, SOURCE_URL)
    elif tuple(existing) != ("fuel-market", "brent-crude"):
        raise ValueError("Brent source_id collides with another dataset")
    path = RAW.relative_to(ROOT).as_posix()
    cur.execute("""SELECT raw_file_path FROM wds.source_snapshots
                   WHERE source_id=? AND snapshot_sha256=?""", SOURCE_ID, sha)
    snap = cur.fetchone()
    if snap is None:
        cur.execute("""INSERT INTO wds.source_snapshots
                       (source_id,snapshot_sha256,raw_file_path,retrieved_at,published_at)
                       VALUES (?,?,?,NULL,NULL)""", SOURCE_ID, sha, path)
    elif snap[0] != path:
        raise ValueError("Same Brent original SHA recorded with conflicting source path")


def db_rows(cur):
    cur.execute("""SELECT source_id,source_snapshot_sha256,observation_date,
                          commodity_code,quote_currency,quote_unit,
                          source_quote_text,price_per_unit
                   FROM wds.oil_market_prices WHERE source_id=?""", SOURCE_ID)
    return [tuple(x) for x in cur.fetchall()]


def row_key(r):
    return (r[0], r[2], r[3], r[4], r[5])


def facts_equal(a, b) -> bool:
    return (a[:7] == b[:7] and Decimal(str(a[7])) == b[7])


def verify(cur, expected):
    contract(cur)
    actual = db_rows(cur)
    got = {row_key(x): x for x in actual}
    want = {row_key(x): x for x in expected}
    if (len(actual) != len(expected) or len(got) != len(actual)
            or got.keys() != want.keys()):
        raise ValueError("Brent SQL row counts / exact source keys mismatch")
    for key, row in want.items():
        if not facts_equal(got[key], row):
            raise ValueError(f"Brent SQL original/source/value differs at {key}")
    cur.execute("""SELECT COUNT(*) FROM wds.oil_market_prices p
                   LEFT JOIN wds.source_snapshots s
                    ON s.source_id=p.source_id
                   AND s.snapshot_sha256=p.source_snapshot_sha256
                   WHERE p.source_id=? AND s.source_id IS NULL""", SOURCE_ID)
    if cur.fetchone()[0] != 0:
        raise ValueError("Unmatched original source snapshot foreign key")
    cur.execute("""SELECT COUNT(*), COUNT(ecb_snapshot_sha256)
                   FROM wds.v_brent_eur_daily""")
    view_rows, fx_pairs = cur.fetchone()
    if view_rows != len(expected):
        raise ValueError("FX LEFT JOIN unexpectedly lost / duplicated original Brent rows")
    cur.execute("""SELECT COUNT(*) FROM wds.v_brent_monthly WHERE source_id=?""", SOURCE_ID)
    month_rows = cur.fetchone()[0]
    month_keys = {(r[2].year, r[2].month) for r in expected}
    if month_rows != len(month_keys):
        raise ValueError("Brent monthly view lost source months")
    return {
        "db_rows": len(actual),
        "monthly_rows": month_rows,
        "same_day_ecb_matched_prices": fx_pairs,
        "unmatched_original_brent_observations": len(expected) - fx_pairs,
        "min_price_date": min(x[2] for x in actual).isoformat(),
        "max_price_date": max(x[2] for x in actual).isoformat(),
        "original_source_sha256": expected[0][1],
        "all_rows_compared_exactly": True,
        "original_snapshot_fk_verified": True
    }


def apply(cur, expected):
    install_schema(cur)
    contract(cur)
    register(cur, expected[0][1])
    existing = {row_key(r): r for r in db_rows(cur)}
    inserts = []
    unchanged = 0
    for r in expected:
        prev = existing.get(row_key(r))
        if prev is not None:
            if not facts_equal(prev, r):
                raise ValueError(f"Existing historical quote is different; no overwrite: {row_key(r)}")
            unchanged += 1
        else:
            inserts.append(r)
    if inserts:
        cur.fast_executemany = True
        cur.executemany("""INSERT INTO wds.oil_market_prices
                          (source_id,source_snapshot_sha256,observation_date,
                           commodity_code,quote_currency,quote_unit,
                           source_quote_text,price_per_unit)
                          VALUES (?,?,?,?,?,?,?,?)""", inserts)
        cur.fast_executemany = False
    result = verify(cur, expected)
    result["inserted"] = len(inserts)
    result["unchanged"] = unchanged
    return result


def run_database(mode, expected):
    con = connect()
    try:
        cur = con.cursor()
        if mode == "apply":
            result = apply(cur, expected)
            con.commit()
        else:
            result = verify(cur, expected)
            con.rollback()
        return result
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--apply", action="store_true")
    modes.add_argument("--check", action="store_true")
    parser.add_argument("--audit-output", type=Path)
    args = parser.parse_args()
    records, report = validated_rows()
    print(f"BRENT SOURCE VERIFIED {len(records)} rows from "
          f"{report['first_price_date']} to {report['last_price_date']}; "
          f"explicit missing-source values {report['explicit_missing_value_rows']}")
    if not (args.apply or args.check):
        print("Offline preview only; use --apply or --check for SQL Server.")
        return
    result = run_database("apply" if args.apply else "check", records)
    print(json.dumps(result, indent=2))
    if args.audit_output:
        args.audit_output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
