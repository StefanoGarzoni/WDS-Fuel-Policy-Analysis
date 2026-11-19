#!/usr/bin/env python3
"""Preview or safely ingest monthly MASE fuel-price rows into an existing SQL Server FuelPrices table.

Default: read-only local preview. To insert, use --apply and supply WDS_DB_* env vars.
Keeps source numeric units (EUR / 1000 litres) for compatibility with legacy SQL columns.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_FILE = HERE / "raw" / "prezzi_carburanti_mensili_dati_completi_dal_1996_a_20261118.json"
FUELS = {1: "petrol", 2: "diesel"}


def parse_prices(path: Path, all_products: bool = False) -> tuple[list[tuple], int]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError("Expected a JSON list of records")
    result: list[tuple] = []
    excluded = 0
    keys: set[tuple[int, int, int]] = set()
    for row in raw:
        y = int(row["ANNO"])
        m = int(row["CODICE_MESE"])
        product = int(row["CODICE_PRODOTTO"])
        if not 1 <= m <= 12 or (not all_products and product not in FUELS):
            excluded += 1
            continue
        key = (y, m, product)
        if key in keys:
            raise ValueError(f"Duplicate month/product key: {key}")
        keys.add(key)
        values = tuple(float(row[field]) for field in ("PREZZO", "IVA", "ACCISA", "NETTO"))
        if any(v < 0 for v in values):
            raise ValueError(f"Negative monetary value for {key}: {values}")
        result.append((*key, *values))
    if not result:
        raise ValueError("No monthly source records passed the filter")
    result.sort()
    return result, excluded


def connect_sqlserver():
    # pyodbc is intentionally not needed for preview/tests.
    import pyodbc

    user = os.getenv("WDS_DB_USER")
    password = os.getenv("WDS_DB_PASSWORD")
    if not user or not password:
        raise RuntimeError("Set WDS_DB_USER and WDS_DB_PASSWORD before using --apply")
    driver = os.getenv("WDS_DB_DRIVER", "ODBC Driver 18 for SQL Server")
    server = os.getenv("WDS_DB_SERVER", "127.0.0.1,1433")
    database = os.getenv("WDS_DB_NAME", "DB_WTS1")
    conn_str = (
        f"DRIVER={{{driver}}};SERVER={server};DATABASE={database};"
        f"UID={user};PWD={password};Encrypt=yes;TrustServerCertificate=yes;"
    )
    return pyodbc.connect(conn_str, autocommit=False)


def load_records(rows: list[tuple]) -> tuple[int, int]:
    conn = connect_sqlserver()
    inserted = skipped = 0
    try:
        cursor = conn.cursor()
        for row in rows:
            y, month, prod, *_ = row
            cursor.execute(
                "SELECT 1 FROM dbo.FuelPrices WHERE [year]=? AND [month]=? AND [product_code]=?",
                (y, month, prod),
            )
            if cursor.fetchone():
                skipped += 1
                continue
            cursor.execute(
                "INSERT INTO dbo.FuelPrices "
                "([year],[month],[product_code],[price],[iva],[accisa],[netto]) "
                "VALUES (?,?,?,?,?,?,?)",
                row,
            )
            inserted += 1
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    return inserted, skipped


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_FILE, help="Source JSON path")
    parser.add_argument("--all-products", action="store_true", help="Include other MASE fuel/energy products")
    parser.add_argument("--apply", action="store_true", help="Actually write to SQL Server (default: preview)")
    args = parser.parse_args()
    rows, excluded = parse_prices(args.input, all_products=args.all_products)
    print(f"Source: {args.input}")
    print(f"Monthly observations: {len(rows)}; excluded summaries/other products: {excluded}")
    print(f"Years: {min(row[0] for row in rows)}–{max(row[0] for row in rows)}")
    print("Example (source EUR/1000 L):", rows[0])
    if args.apply:
        written, skipped = load_records(rows)
        print(f"Inserted: {written}; already present: {skipped}")
    else:
        print("Preview only — use --apply with WDS_DB_* environment variables to insert.")


if __name__ == "__main__":
    main()
