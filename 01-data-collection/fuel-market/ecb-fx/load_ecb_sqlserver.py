#!/usr/bin/env python3
"""ECB EUR/USD source-aware SQL Server loader, validation, and audit.

Default is safe offline validation. --apply writes in one transaction to a
dedicated database; --check is read-only and compares ALL rows against raw ZIP.
Existing historical FX facts are never silently updated across source snapshots.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
from datetime import date
from decimal import Decimal
from pathlib import Path

from prepare_ecb import FIELDS, HERE, OUT, RAW, SOURCE_ID, SOURCE_URL, parse_zip

ROOT = HERE.parents[2]
SCHEMA = ROOT / "01-data-collection" / "database" / "schema"
NORMALIZED = OUT / "ecb_usd_eur_daily_all.csv"
QA = OUT / "validation_report.json"
DB_COLUMNS = (
    "source_id", "source_snapshot_sha256", "quote_date",
    "base_currency", "quote_currency", "usd_per_eur", "eur_per_usd"
)


def validated_rows() -> tuple[list[tuple], dict]:
    if not RAW.exists() or not NORMALIZED.exists() or not QA.exists():
        raise ValueError("Missing versioned raw/normalized/QA artifacts; acquire first")
    wanted, report = parse_zip(RAW.read_bytes())
    existing_report = json.loads(QA.read_text(encoding="utf-8"))
    if existing_report != report:
        raise ValueError("Raw ECB QA report does not reproduce exactly")
    with NORMALIZED.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != FIELDS:
            raise ValueError("Changed ECB normalized column schema")
        found = [tuple(item[col] for col in FIELDS) for item in reader]
    if found != wanted:
        raise ValueError("Normalized ECB data differs from the original-source reconstruction")
    rows = []
    for src, sha, day, base, quote, usd, inverse in wanted:
        rows.append((src, sha, date.fromisoformat(day), base, quote,
                     Decimal(usd), Decimal(inverse)))
    return rows, report


def connect():
    try:
        import pyodbc
    except ImportError as exc:
        raise RuntimeError("pyodbc required only for database integration") from exc
    mandatory = ("WDS_DB_SERVER", "WDS_DB_NAME", "WDS_DB_USER", "WDS_DB_PASSWORD")
    absent = [name for name in mandatory if not os.getenv(name)]
    if absent:
        raise RuntimeError("SQL connection not configured: " + ", ".join(absent))
    database = os.environ["WDS_DB_NAME"]
    if database.lower() in {"master", "model", "msdb", "tempdb"}:
        raise ValueError("Refusing to connect to SQL Server system database")
    return pyodbc.connect(
        "DRIVER={" + os.getenv("WDS_DB_DRIVER", "ODBC Driver 18 for SQL Server") + "};"
        "SERVER=" + os.environ["WDS_DB_SERVER"] + ";"
        "DATABASE=" + database + ";"
        "UID=" + os.environ["WDS_DB_USER"] + ";"
        "PWD=" + os.environ["WDS_DB_PASSWORD"] + ";"
        "Encrypt=" + os.getenv("WDS_DB_ENCRYPT", "yes") + ";"
        "TrustServerCertificate=" + os.getenv("WDS_DB_TRUST_SERVER_CERTIFICATE", "no") + ";",
        autocommit=False, timeout=20
    )


def install_schema(cur):
    for name in ("001_provenance.sql", "010_exchange_rates.sql",
                 "011_exchange_rates_monthly_view.sql"):
        cur.execute((SCHEMA / name).read_text(encoding="utf-8"))


def contract(cur):
    for t in ("data_sources", "source_snapshots", "exchange_rates"):
        cur.execute("SELECT OBJECT_ID(?, 'U')", f"wds.{t}")
        if cur.fetchone()[0] is None:
            raise ValueError(f"Canonical SQL table missing: wds.{t}")
    cur.execute("SELECT OBJECT_ID('wds.v_exchange_rates_monthly', 'V')")
    if cur.fetchone()[0] is None:
        raise ValueError("Monthly ECB analytical view absent")
    cur.execute("""SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS
                   WHERE TABLE_SCHEMA='wds' AND TABLE_NAME='exchange_rates'""")
    cols = {r[0] for r in cur.fetchall()}
    if set(DB_COLUMNS) - cols:
        raise ValueError(f"ECB schema missing: {sorted(set(DB_COLUMNS) - cols)}")
    cur.execute("""SELECT COUNT(*) FROM sys.key_constraints
                   WHERE parent_object_id=OBJECT_ID('wds.exchange_rates')
                     AND name='PK_wds_exchange_rates' AND type='PK'""")
    if cur.fetchone()[0] != 1:
        raise ValueError("Missing ECB composite primary key")
    cur.execute("""SELECT COUNT(*) FROM sys.foreign_keys
                   WHERE parent_object_id=OBJECT_ID('wds.exchange_rates')
                     AND name='FK_wds_exchange_rates_snapshot'""")
    if cur.fetchone()[0] != 1:
        raise ValueError("Missing ECB provenance FK")


def register(cur, sha):
    cur.execute("SELECT category, dataset_slug FROM wds.data_sources WHERE source_id=?", SOURCE_ID)
    row = cur.fetchone()
    if row is None:
        cur.execute("""INSERT INTO wds.data_sources
                       (source_id,category,dataset_slug,official_url)
                       VALUES (?, 'fuel-market', 'ecb-fx', ?)""", SOURCE_ID, SOURCE_URL)
    elif tuple(row) != ("fuel-market", "ecb-fx"):
        raise ValueError("ECB source ID collides with unrelated dataset")
    source_path = RAW.relative_to(ROOT).as_posix()
    cur.execute("""SELECT raw_file_path FROM wds.source_snapshots
                   WHERE source_id=? AND snapshot_sha256=?""", SOURCE_ID, sha)
    snap = cur.fetchone()
    if snap is None:
        cur.execute("""INSERT INTO wds.source_snapshots
                       (source_id,snapshot_sha256,raw_file_path,retrieved_at,published_at)
                       VALUES (?,?,?,NULL,NULL)""", SOURCE_ID, sha, source_path)
    elif snap[0] != source_path:
        raise ValueError("ECB raw snapshot SHA assigned to different original path")


def rows_in_db(cur):
    cur.execute("""SELECT source_id, source_snapshot_sha256, quote_date,
                          base_currency, quote_currency, usd_per_eur, eur_per_usd
                   FROM wds.exchange_rates WHERE source_id=?""", SOURCE_ID)
    return [tuple(x) for x in cur.fetchall()]


def record_key(row):
    return (row[0], row[2], row[3], row[4])


def verify(cur, expected) -> dict:
    contract(cur)
    actual = rows_in_db(cur)
    got = {record_key(x): x for x in actual}
    want = {record_key(x): x for x in expected}
    if len(got) != len(actual) or len(want) != len(expected):
        raise ValueError("Duplicated ECB keys")
    if got.keys() != want.keys():
        raise ValueError("ECB SQL keys and row count differ from immutable raw")
    for key, row in want.items():
        observed = got[key]
        if (Decimal(str(observed[5])) != row[5]
                or Decimal(str(observed[6])) != row[6]):
            raise ValueError(f"ECB SQL exchange rate differs at {key}")
    cur.execute("""SELECT COUNT(*)
                   FROM wds.exchange_rates AS r
                   LEFT JOIN wds.source_snapshots AS s
                   ON r.source_id=s.source_id AND r.source_snapshot_sha256=s.snapshot_sha256
                   WHERE r.source_id=? AND s.source_id IS NULL""", SOURCE_ID)
    if cur.fetchone()[0]:
        raise ValueError("Orphaned ECB provenance found")
    cur.execute("SELECT COUNT(*) FROM wds.v_exchange_rates_monthly WHERE source_id=?", SOURCE_ID)
    month_count = int(cur.fetchone()[0])
    wanted_months = {(x[2].year, x[2].month) for x in expected}
    if month_count != len(wanted_months):
        raise ValueError("SQL monthly view omitted or duplicated ECB months")
    return {
        "rows": len(actual), "months": month_count,
        "date_first": min(x[2] for x in actual).isoformat(),
        "date_last": max(x[2] for x in actual).isoformat(),
        "source_id": SOURCE_ID,
        "all_prices_exact": True,
        "snapshot_foreign_keys": True
    }


def apply(cur, expected):
    install_schema(cur)
    contract(cur)
    register(cur, expected[0][1])
    actual = rows_in_db(cur)
    old = {record_key(x): x for x in actual}
    to_insert = []
    unchanged = 0
    for wanted in expected:
        key = record_key(wanted)
        if key in old:
            previous = old[key]
            if (Decimal(str(previous[5])) != wanted[5]
                    or Decimal(str(previous[6])) != wanted[6]):
                raise ValueError(f"Conflicting historical ECB fact; no overwrite: {key}")
            unchanged += 1
        else:
            to_insert.append(wanted)
    if to_insert:
        cur.executemany("""INSERT INTO wds.exchange_rates
              (source_id,source_snapshot_sha256,quote_date,
               base_currency,quote_currency,usd_per_eur,eur_per_usd)
              VALUES (?,?,?,?,?,?,?)""", to_insert)
    result = verify(cur, expected)
    result.update(inserted=len(to_insert), unchanged=unchanged)
    return result


def run_database(mode, expected):
    con = connect()
    try:
        cur = con.cursor()
        if mode == "apply":
            output = apply(cur, expected)
            con.commit()
        else:
            output = verify(cur, expected)
            con.rollback()
        return output
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true")
    mode.add_argument("--check", action="store_true")
    p.add_argument("--audit-output", type=Path)
    args = p.parse_args()
    wanted, summary = validated_rows()
    print(f"ECB OFFLINE VERIFIED: {len(wanted)} original-source rows from "
          f"{summary['quote_start']} to {summary['quote_end']}")
    if not (args.apply or args.check):
        print("Preview only: supply --apply or --check for SQL Server.")
        return
    result = run_database("apply" if args.apply else "check", wanted)
    print(json.dumps(result, indent=2))
    if args.audit_output:
        args.audit_output.write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")


if __name__ == "__main__":
    main()
