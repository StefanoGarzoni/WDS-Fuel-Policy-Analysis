#!/usr/bin/env python3
"""Validate, idempotently load and audit normalized MASE monthly fuel prices on SQL Server.

Default: offline preview, using Python standard library only.
--apply: deploy wds canonical DDL, insert atomically and verify every row.
--check: read-only comparison of existing SQL data with the validated CSV.
Requires pyodbc + Microsoft ODBC Driver 18 for SQL Server for --apply/--check.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]                   # repository root
DB_DIR = ROOT / "01-data-collection" / "database"
SOURCE = HERE / "raw" / "prezzi_carburanti_mensili_dati_completi_dal_1996_a_20261118.json"
CSV_FILE = HERE / "processed" / "fuel_prices_monthly_all.csv"
REPORT = HERE / "processed" / "validation_report.json"
SOURCE_ID = "MASE_MONTHLY_FUEL_PRICES"
SOURCE_URL = "https://sisen.mase.gov.it/dgsaie/prezzi-mensili-carburanti"
SOURCE_PATH = SOURCE.relative_to(ROOT).as_posix()
MONETARY = ("retail_price_eur_l", "net_price_eur_l", "vat_eur_l", "excise_eur_l")
COLUMNS = ("date", "country_code", "frequency", "fuel_type", "product_code",
           "service_mode", *MONETARY, "source_id")
DB_COLUMNS = ("source_id", "source_snapshot_sha256", "country_code", "period_start",
              "frequency", "fuel_type", "fuel_grade", "service_mode",
              "source_product_code", *MONETARY)
TOL = Decimal("0.00010")
RAW_SQL = DB_DIR / "schema"


def validated_rows(csv_file: Path = CSV_FILE, report_path: Path = REPORT,
                   source_file: Path = SOURCE) -> tuple[list[tuple], dict]:
    """Return SQL-bound rows with exact Decimal values and trusted source fingerprint."""
    report = json.loads(report_path.read_text(encoding="utf-8"))
    raw_bytes = source_file.read_bytes()
    source_hash = hashlib.sha256(raw_bytes).hexdigest()
    if source_hash != report.get("source_sha256"):
        if (b"\\r\\n" in raw_bytes
                and hashlib.sha256(raw_bytes.replace(b"\\r\\n", b"\\n")).hexdigest()
                == report.get("source_sha256")):
            raise ValueError(
                "Raw file line-ending conversion detected (Windows CRLF). "
                "Restore the tracked raw file after pulling .gitattributes; "
                "do not change its bytes manually."
            )
        raise ValueError("Source SHA-256 differs from validation report; rerun source QA")
    window = report.get("study_window", {})
    if window.get("missing_months") or window.get("arithmetic_anomalies"):
        raise ValueError("Study-window data-quality errors remain unresolved")

    rows = []
    found = set()
    study_count = 0
    with csv_file.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != list(COLUMNS):
            raise ValueError("Normalized CSV column contract differs from expected schema")
        for index, item in enumerate(reader, 2):
            try:
                when = date.fromisoformat(item["date"])
                fuel = item["fuel_type"]
                product = int(item["product_code"])
                values = tuple(Decimal(item[name]) for name in MONETARY)
            except (ValueError, TypeError, InvalidOperation) as exc:
                raise ValueError(f"Invalid value in normalized CSV row {index}") from exc
            if (when.day != 1 or item["country_code"] != "IT"
                    or item["frequency"] != "month"
                    or item["service_mode"] != "self_service"
                    or item["source_id"] != SOURCE_ID
                    or (product, fuel) not in ((1, "petrol"), (2, "diesel"))):
                raise ValueError(f"Invalid source identity or period in CSV row {index}")
            if any(not v.is_finite() or v < 0 for v in values):
                raise ValueError(f"Invalid amount in CSV row {index}")
            if abs(values[0] - sum(values[1:])) > TOL:
                raise ValueError(f"Price decomposition mismatch in CSV row {index}")
            key = (SOURCE_ID, "IT", when, "month", fuel, "source_defined", "self_service")
            if key in found:
                raise ValueError(f"Duplicate normalized source row {key}")
            found.add(key)
            rows.append((SOURCE_ID, source_hash, "IT", when, "month", fuel,
                         "source_defined", "self_service", product, *values))
            if window["start_year"] <= when.year <= window["end_year"]:
                study_count += 1

    if len(rows) != report["exported_monthly_petrol_diesel_rows"]:
        raise ValueError("CSV count differs from source validation report")
    if study_count != window["actual_rows"] or study_count != window["expected_rows"]:
        raise ValueError("Study-window count differs from validation report")
    if len(rows) == 0:
        raise ValueError("No source rows to import")
    return rows, report


def connect_sqlserver():
    try:
        import pyodbc
    except ImportError as exc:
        raise RuntimeError("Install pyodbc to use --apply or --check") from exc
    required = ("WDS_DB_SERVER", "WDS_DB_NAME", "WDS_DB_USER", "WDS_DB_PASSWORD")
    missing = [name for name in required if not os.getenv(name)]
    if missing:
        raise RuntimeError("Missing SQL Server environment settings: " + ", ".join(missing))
    db_name = os.environ["WDS_DB_NAME"]
    if db_name.lower() in {"master", "model", "msdb", "tempdb"}:
        raise RuntimeError("Use a dedicated user database, never a SQL Server system database")
    driver = os.getenv("WDS_DB_DRIVER", "ODBC Driver 18 for SQL Server")
    encrypt = os.getenv("WDS_DB_ENCRYPT", "yes")
    trust = os.getenv("WDS_DB_TRUST_SERVER_CERTIFICATE", "no")
    return pyodbc.connect(
        f"DRIVER={{{driver}}};"
        f"SERVER={os.environ['WDS_DB_SERVER']};DATABASE={db_name};"
        f"UID={os.environ['WDS_DB_USER']};PWD={os.environ['WDS_DB_PASSWORD']};"
        f"Encrypt={encrypt};TrustServerCertificate={trust};",
        autocommit=False, timeout=20,
    )


def check_contract(cursor) -> None:
    """Refuse an incompatible existing table before any insert."""
    for name in ("data_sources", "source_snapshots", "fuel_prices"):
        cursor.execute("SELECT OBJECT_ID(?, 'U')", f"wds.{name}")
        if cursor.fetchone()[0] is None:
            raise ValueError(f"Missing canonical table wds.{name}")
    cursor.execute("""
        SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS
        WHERE TABLE_SCHEMA='wds' AND TABLE_NAME='fuel_prices'
    """)
    cols = {row[0] for row in cursor.fetchall()}
    if set(DB_COLUMNS) - cols:
        raise ValueError(f"Incompatible wds.fuel_prices columns: {sorted(set(DB_COLUMNS) - cols)}")
    for constraint, kind in (("PK_wds_fuel_prices", "PK"),
                              ("FK_wds_fuel_prices_snapshot", "F")):
        if kind == "PK":
            cursor.execute("""SELECT COUNT(*) FROM sys.key_constraints
                              WHERE parent_object_id=OBJECT_ID('wds.fuel_prices')
                                AND name=? AND type='PK'""", constraint)
        else:
            cursor.execute("""SELECT COUNT(*) FROM sys.foreign_keys
                              WHERE parent_object_id=OBJECT_ID('wds.fuel_prices')
                                AND name=?""", constraint)
        if cursor.fetchone()[0] != 1:
            raise ValueError(f"Missing canonical schema constraint: {constraint}")


def same_facts(actual: tuple, wanted: tuple) -> bool:
    """One source row may be re-imported, but NEVER silently changed."""
    if actual[0] != wanted[1] or int(actual[1]) != wanted[8]:
        return False
    return all(Decimal(str(a)) == b for a, b in zip(actual[2:], wanted[9:]))


def install_schema(cursor) -> None:
    for name in ("001_provenance.sql", "002_fuel_prices.sql",
                 "003_mase_source_seed.sql", "004_monthly_view.sql"):
        cursor.execute((RAW_SQL / name).read_text(encoding="utf-8"))


def register_snapshot(cursor, digest: str) -> None:
    cursor.execute("""SELECT category, dataset_slug FROM wds.data_sources
                      WHERE source_id=?""", SOURCE_ID)
    row = cursor.fetchone()
    if row is None:
        cursor.execute("""
            INSERT INTO wds.data_sources(source_id, category, dataset_slug, official_url)
            VALUES (?, 'fuel-market', 'mase-monthly-prices', ?)
        """, SOURCE_ID, SOURCE_URL)
    elif tuple(row) != ("fuel-market", "mase-monthly-prices"):
        raise ValueError("Source ID is already registered to a different dataset")

    cursor.execute("""SELECT raw_file_path FROM wds.source_snapshots
                      WHERE source_id=? AND snapshot_sha256=?""", SOURCE_ID, digest)
    existing = cursor.fetchone()
    if existing is None:
        cursor.execute("""
            INSERT INTO wds.source_snapshots
                (source_id, snapshot_sha256, raw_file_path, retrieved_at, published_at)
            VALUES (?, ?, ?, NULL, NULL)
        """, SOURCE_ID, digest, SOURCE_PATH)
    elif existing[0] != SOURCE_PATH:
        raise ValueError("Snapshot checksum already registered with a different raw path")


def database_rows(cursor) -> list[tuple]:
    cursor.execute("""
        SELECT source_id, source_snapshot_sha256, country_code, period_start,
               frequency, fuel_type, fuel_grade, service_mode,
               source_product_code, retail_price_eur_l, net_price_eur_l,
               vat_eur_l, excise_eur_l
        FROM wds.fuel_prices WHERE source_id=?
    """, SOURCE_ID)
    return [tuple(r) for r in cursor.fetchall()]


def verify(cursor, wanted: list[tuple]) -> dict:
    """Validate every SQL value, provenance FK, 2019–2025 count and analytical view."""
    check_contract(cursor)
    current = database_rows(cursor)
    actual_by_key = {(r[0], r[2], r[3], r[4], r[5], r[6], r[7]): r for r in current}
    expected_by_key = {(r[0], r[2], r[3], r[4], r[5], r[6], r[7]): r for r in wanted}
    if len(current) != len(wanted) or actual_by_key.keys() != expected_by_key.keys():
        raise ValueError("Database rows/keys do not match normalized CSV")
    for key, expected in expected_by_key.items():
        row = actual_by_key[key]
        if row[1] != expected[1] or row[8] != expected[8]:
            raise ValueError(f"Database provenance or product mismatch: {key}")
        for a, b in zip(row[9:], expected[9:]):
            if a is None or Decimal(str(a)) != b:
                raise ValueError(f"Database monetary value mismatch: {key}")

    cursor.execute("""
        SELECT COUNT(*) FROM wds.v_fuel_prices_monthly
        WHERE source_id=? AND country_code='IT'
    """, SOURCE_ID)
    view_count = cursor.fetchone()[0]
    if view_count != len(wanted):
        raise ValueError(f"Analytical view lost rows: {view_count} vs {len(wanted)}")
    study = sum(2019 <= r[3].year <= 2025 for r in current)
    if study != 168:
        raise ValueError("Expected 168 Italy 2019–2025 petrol/diesel observations")
    cursor.execute("""
        SELECT COUNT(*) FROM wds.fuel_prices AS p
        LEFT JOIN wds.source_snapshots AS snap
          ON snap.source_id=p.source_id
         AND snap.snapshot_sha256=p.source_snapshot_sha256
        WHERE p.source_id=? AND snap.source_id IS NULL
    """, SOURCE_ID)
    if cursor.fetchone()[0]:
        raise ValueError("Orphan price observations detected")
    return {"db_rows": len(current), "study_rows": study, "view_rows": view_count,
            "source_id": SOURCE_ID, "source_sha256": wanted[0][1]}


def apply(cursor, wanted: list[tuple]) -> dict:
    install_schema(cursor)
    check_contract(cursor)
    register_snapshot(cursor, wanted[0][1])
    inserted = skipped = 0
    for row in wanted:
        key = (row[0], row[2], row[3], row[4], row[5], row[6], row[7])
        cursor.execute("""
            SELECT source_snapshot_sha256, source_product_code,
                   retail_price_eur_l, net_price_eur_l, vat_eur_l, excise_eur_l
            FROM wds.fuel_prices WITH (UPDLOCK, HOLDLOCK)
            WHERE source_id=? AND country_code=? AND period_start=?
              AND frequency=? AND fuel_type=? AND fuel_grade=? AND service_mode=?
        """, *key)
        existing = cursor.fetchone()
        if existing is not None:
            if not same_facts(tuple(existing), row):
                raise ValueError(f"Conflicting existing database row; refusing overwrite: {key}")
            skipped += 1
            continue
        cursor.execute("""
            INSERT INTO wds.fuel_prices
                (source_id, source_snapshot_sha256, country_code, period_start,
                 frequency, fuel_type, fuel_grade, service_mode, source_product_code,
                 retail_price_eur_l, net_price_eur_l, vat_eur_l, excise_eur_l)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, *row)
        inserted += 1
    result = verify(cursor, wanted)
    result.update(inserted=inserted, skipped=skipped)
    return result


def run_database(mode: str, rows: list[tuple]) -> dict:
    conn = connect_sqlserver()
    try:
        cursor = conn.cursor()
        if mode == "apply":
            result = apply(cursor, rows)
            conn.commit()
        else:
            result = verify(cursor, rows)
            conn.rollback()   # --check is read only
        return result
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true",
                      help="Create wds schema and transactionally load verified rows")
    mode.add_argument("--check", action="store_true",
                      help="Verify existing SQL data without modifying the database")
    parser.add_argument("--csv", type=Path, default=CSV_FILE)
    parser.add_argument("--report", type=Path, default=REPORT)
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--audit-output", type=Path, default=None,
                        help="Write non-secret database verification JSON after success")
    args = parser.parse_args()
    rows, report = validated_rows(args.csv, args.report, args.source)
    print(f"Validated CSV: {len(rows)} rows; {report['study_window']['actual_rows']} study rows")
    print(f"Source snapshot SHA-256: {report['source_sha256']}")
    if not (args.apply or args.check):
        print("Preview only: use --apply to load or --check to compare a SQL Server instance.")
        return
    op = "apply" if args.apply else "check"
    result = run_database(op, rows)
    print(json.dumps({"mode": op, **result}, indent=2))
    if args.audit_output:
        audit = {"mode": op, "checked_at_utc": datetime.now(timezone.utc).isoformat(),
                 "database": os.environ["WDS_DB_NAME"], "validation": result}
        args.audit_output.parent.mkdir(parents=True, exist_ok=True)
        args.audit_output.write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
