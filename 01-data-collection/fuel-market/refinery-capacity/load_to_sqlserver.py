#!/usr/bin/env python3
"""Parse legacy EU refinery data and optionally upsert to SQL Server.

Safe by default: without --apply only prints a preview. This script never drops a table.
Original XLSX provenance and raw row alignment must be independently checked.
"""
from __future__ import annotations

import argparse
import os
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_FILE = HERE / "raw" / "refineries_extracted.txt"
YEARS = list(range(2025, 2008, -1))


def country_header(value: str) -> bool:
    value = value.strip()
    if not value or value.startswith("-") or value.lower() in {"nan"}:
        return False
    if re.fullmatch(r"[\d.,]+%?", value):
        return False
    return True


def optional_number(value: str, kind: type = float):
    if value.strip().lower() in {"nan", "undefined", "", "-"}:
        return None
    try:
        return kind(value.replace(",", ".").rstrip("%"))
    except ValueError as exc:
        raise ValueError(f"Invalid numeric field: {value!r}") from exc


def parse_file(path: Path) -> list[dict]:
    lines = path.read_text(encoding="utf-8").splitlines()
    header_indices = [
        i for i, s in enumerate(lines[1:], 1)
        if country_header(s)
    ]
    parsed = []
    for pos, start in enumerate(header_indices):
        country = lines[start].strip()
        if country.lower() == "undefined":
            continue  # malformed trailing source block; keep it out of the preceding country
        end = header_indices[pos + 1] if pos + 1 < len(header_indices) else len(lines)
        block = lines[start + 1:end]
        has_bio = any("Biorefiner" in s for s in block if s.strip().startswith("-"))
        stride = 5 if has_bio else 4
        values = [s.strip() for s in block if s.strip() and not s.strip().startswith("-")]
        if not values or len(values) % stride:
            raise ValueError(f"Malformed refinery group for {country}: {len(values)} values / {stride}")
        n_years = len(values) // stride
        if n_years > len(YEARS):
            raise ValueError(f"Unexpected year count for {country}: {n_years}")
        for idx in range(n_years):
            row = values[idx * stride:(idx + 1) * stride]
            percent = optional_number(row[3])
            parsed.append({
                "country": country,
                "year": YEARS[idx],
                "refineries": optional_number(row[0], int),
                "primary_capacity_kbbl_cd": optional_number(row[1]),
                "primary_capacity_mt_a": optional_number(row[2]),
                "pct_eu_total": percent / 100 if percent is not None else None,
                "biorefineries": optional_number(row[4], int) if has_bio else None,
            })
    keys = [(x["country"], x["year"]) for x in parsed]
    if len(set(keys)) != len(keys):
        raise ValueError("Duplicate country/year keys")
    if not parsed:
        raise ValueError("Empty parsed refinery dataset")
    return parsed


CREATE_TABLE = """
IF OBJECT_ID('dbo.Refineries', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.Refineries (
        country NVARCHAR(255) NOT NULL,
        [year] INT NOT NULL,
        refineries INT NULL,
        primary_capacity_kbbl_cd DECIMAL(14,3) NULL,
        primary_capacity_mt_a DECIMAL(14,3) NULL,
        pct_eu_total DECIMAL(10,6) NULL,
        biorefineries INT NULL,
        CONSTRAINT PK_Refineries PRIMARY KEY(country,[year])
    )
END
"""

UPDATE_ROW = """
UPDATE dbo.Refineries SET
    refineries=?, primary_capacity_kbbl_cd=?, primary_capacity_mt_a=?,
    pct_eu_total=?, biorefineries=?
WHERE country=? AND [year]=?
"""
INSERT_ROW = """
INSERT INTO dbo.Refineries
(country,[year],refineries,primary_capacity_kbbl_cd,primary_capacity_mt_a,pct_eu_total,biorefineries)
VALUES (?,?,?,?,?,?,?)
"""


def connect_sqlserver():
    import pyodbc
    user, password = os.getenv("WDS_DB_USER"), os.getenv("WDS_DB_PASSWORD")
    if not user or not password:
        raise RuntimeError("Set WDS_DB_USER and WDS_DB_PASSWORD before --apply")
    driver = os.getenv("WDS_DB_DRIVER", "ODBC Driver 18 for SQL Server")
    server = os.getenv("WDS_DB_SERVER", "127.0.0.1,1433")
    db = os.getenv("WDS_DB_NAME", "DB_WTS1")
    return pyodbc.connect(
        f"DRIVER={{{driver}}};SERVER={server};DATABASE={db};"
        f"UID={user};PWD={password};Encrypt=yes;TrustServerCertificate=yes;",
        autocommit=False,
    )


def upsert(rows: list[dict]) -> None:
    conn = connect_sqlserver()
    try:
        cur = conn.cursor()
        cur.execute(CREATE_TABLE)
        for r in rows:
            vals = (
                r["refineries"], r["primary_capacity_kbbl_cd"],
                r["primary_capacity_mt_a"], r["pct_eu_total"], r["biorefineries"],
            )
            cur.execute(UPDATE_ROW, (*vals, r["country"], r["year"]))
            if cur.rowcount == 0:
                cur.execute(INSERT_ROW, (r["country"], r["year"], *vals))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def main() -> None:
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--input", type=Path, default=DEFAULT_FILE)
    args.add_argument("--apply", action="store_true")
    ns = args.parse_args()
    rows = parse_file(ns.input)
    countries = sorted({r["country"] for r in rows})
    print(f"Parsed {len(rows)} rows for {len(countries)} countries, {min(r['year'] for r in rows)}–{max(r['year'] for r in rows)}")
    print("Italy 2025:", next((r for r in rows if r["country"] == "Italy" and r["year"] == 2025), None))
    if ns.apply:
        upsert(rows)
        print("SQL upsert committed (no table drop).")
    else:
        print("Preview only; pass --apply with WDS_DB_* variables for SQL Server.")


if __name__ == "__main__":
    main()
