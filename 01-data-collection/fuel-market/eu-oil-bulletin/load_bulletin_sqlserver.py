#!/usr/bin/env python3
"""EU Weekly Oil Bulletin source-faithful full-history SQL Server ETL.

Validate exact immutable official XLSX -> complete normalized CSVs -> original
snapshot FK -> canonical EU price/FX tables. No updates or silent fills.
Default safe offline preview; --apply explicitly writes to an authorized
non-system SQL Server; --check only reads and compares real source facts.
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import os
from datetime import date
from decimal import Decimal
from itertools import zip_longest
from pathlib import Path

from prepare_bulletin import (
    HERE, OUT, RAW, SOURCE_URL, SOURCE_ID, PRICE_FIELDS, FX_FIELDS,
    audit_workbook
)

ROOT = HERE.parents[2]
SCHEMA_DIR = ROOT / "01-data-collection" / "database" / "schema"
PRICE_CSV = OUT / "eu_oil_bulletin_prices_all.csv"
FX_CSV = OUT / "eu_oil_bulletin_exchange_rates_all.csv"
QA = OUT / "validation_report.json"
PRICE_TABLE = "wds.eu_oil_bulletin_prices"
FX_TABLE = "wds.eu_oil_bulletin_fx_references"


def _replay_csv(file: Path, fields: tuple, expected: list[tuple]):
    with file.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != list(fields):
            raise ValueError(f"Source CSV columns changed: {file.name}")
        for n,(csv_record, source_record) in enumerate(
            zip_longest(reader, expected), 2
        ):
            if csv_record is None or source_record is None:
                raise ValueError(f"Source/CSV row count does not match at {file.name}:{n}")
            if tuple(csv_record.get(col) for col in fields) != source_record:
                raise ValueError(f"Original source CSV record differs at {file.name}:{n}")


def validated_rows() -> tuple[list[tuple],list[tuple],dict]:
    if not all(p.is_file() for p in (RAW, PRICE_CSV, FX_CSV, QA)):
        raise ValueError("Immutable original source XLSX or normalized QA/CSV missing")
    price_rows,fx_rows,report = audit_workbook(RAW.read_bytes())
    saved = json.loads(QA.read_text(encoding="utf-8"))
    if report != saved:
        raise ValueError("Saved original-workbook QA differs from real-source replay")
    _replay_csv(PRICE_CSV, PRICE_FIELDS, price_rows)
    _replay_csv(FX_CSV, FX_FIELDS, fx_rows)
    price_sql = [
        (p[0],p[1],date.fromisoformat(p[2]),p[3],p[4],p[5],
         p[6],p[7],Decimal(p[8]),p[9],int(p[10]),p[11])
        for p in price_rows
    ]
    fx_sql = [
        (p[0],p[1],date.fromisoformat(p[2]),p[3],p[4],p[5],
         Decimal(p[5]),p[6],int(p[7]))
        for p in fx_rows
    ]
    # NOTE: source FX tuple is [id,sha,date,geo,source_price_sheet,
    # original_exchange_rate_text,source_header,source_excel_row].
    # Database tuple is [id,sha,date,geo,price_sheet,text,decimal,header,row].
    if len(price_sql)!=report["source_price_rows_normalized"] or len(fx_sql)!=report["source_fx_reference_rows_normalized"]:
        raise ValueError("Source QA row totals do not match normalized tables")
    return price_sql,fx_sql,report


def connect():
    try:
        import pyodbc
    except ImportError as exc:
        raise RuntimeError("Install pyodbc + ODBC Driver 18 for SQL mode") from exc
    required = ("WDS_DB_SERVER","WDS_DB_NAME","WDS_DB_USER","WDS_DB_PASSWORD")
    missing = [x for x in required if not os.getenv(x)]
    if missing:
        raise RuntimeError("Missing WDS database connection variables: "+", ".join(missing))
    db = os.environ["WDS_DB_NAME"]
    if db.lower() in ("master","msdb","model","tempdb"):
        raise ValueError("Refusing to use a SQL Server system database")
    return pyodbc.connect(
        "DRIVER={"+os.getenv("WDS_DB_DRIVER","ODBC Driver 18 for SQL Server")+"};"
        "SERVER="+os.environ["WDS_DB_SERVER"]+";"
        "DATABASE="+db+";"
        "UID="+os.environ["WDS_DB_USER"]+";"
        "PWD="+os.environ["WDS_DB_PASSWORD"]+";"
        "Encrypt="+os.getenv("WDS_DB_ENCRYPT","yes")+";"
        "TrustServerCertificate="+os.getenv("WDS_DB_TRUST_SERVER_CERTIFICATE","no")+";",
        autocommit=False,timeout=20
    )


def install_schema(cur):
    for name in ("001_provenance.sql","015_eu_oil_bulletin_prices.sql",
                 "016_eu_oil_bulletin_road_fuels_view.sql"):
        cur.execute((SCHEMA_DIR/name).read_text(encoding="utf-8"))


def check_contract(cur):
    for name in ("data_sources","source_snapshots","eu_oil_bulletin_prices",
                 "eu_oil_bulletin_fx_references"):
        cur.execute("SELECT OBJECT_ID(?, 'U')", "wds."+name)
        if cur.fetchone()[0] is None:
            raise ValueError("Missing canonical SQL table: "+name)
    cur.execute("SELECT OBJECT_ID('wds.v_eu_oil_bulletin_road_fuels','V')")
    if cur.fetchone()[0] is None:
        raise ValueError("Missing canonical EU Bulletin road-fuel analytical view")
    for t,needed in (
        ("eu_oil_bulletin_prices",{"source_id","source_snapshot_sha256","period_start",
          "geography_code","product_code","tax_status","original_unit","original_price_text",
          "price_per_original_unit","source_header","original_excel_row","quality_status"}),
        ("eu_oil_bulletin_fx_references",{"source_id","source_snapshot_sha256","period_start",
          "geography_code","source_price_sheet","original_exchange_rate_text",
          "original_exchange_rate","source_header","original_excel_row"})
    ):
        cur.execute("""SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS
                       WHERE TABLE_SCHEMA='wds' AND TABLE_NAME=?""",t)
        found = {r[0] for r in cur.fetchall()}
        if needed - found:
            raise ValueError(f"Missing SQL source columns in {t}: {needed-found}")
    for name,table in (
        ("FK_wds_eu_oil_bulletin_prices_snapshot","wds.eu_oil_bulletin_prices"),
        ("FK_wds_eu_oil_fx_refs_snapshot","wds.eu_oil_bulletin_fx_references")
    ):
        cur.execute("""SELECT COUNT(*) FROM sys.foreign_keys
                       WHERE parent_object_id=OBJECT_ID(?) AND name=?""",table,name)
        if cur.fetchone()[0] != 1:
            raise ValueError(f"Missing source snapshot FK: {name}")


def register_source(cur,sha):
    cur.execute("SELECT category,dataset_slug FROM wds.data_sources WHERE source_id=?",SOURCE_ID)
    old=cur.fetchone()
    if old is None:
        cur.execute("""INSERT INTO wds.data_sources
                       (source_id,category,dataset_slug,official_url)
                       VALUES (?, 'fuel-market','eu-oil-bulletin',?)""",SOURCE_ID,SOURCE_URL)
    elif tuple(old)!=("fuel-market","eu-oil-bulletin"):
        raise ValueError("Oil Bulletin source identifier already used by another dataset")
    relative=RAW.relative_to(ROOT).as_posix()
    cur.execute("""SELECT raw_file_path FROM wds.source_snapshots
                   WHERE source_id=? AND snapshot_sha256=?""",SOURCE_ID,sha)
    old=cur.fetchone()
    if old is None:
        cur.execute("""INSERT INTO wds.source_snapshots
                       (source_id,snapshot_sha256,raw_file_path,retrieved_at,published_at)
                       VALUES (?,?,?,NULL,NULL)""",SOURCE_ID,sha,relative)
    elif old[0]!=relative:
        raise ValueError("Source snapshot SHA mapped to a different original file")


def price_key(row):
    return (row[0],row[2],row[3],row[4],row[5])


def fx_key(row):
    return (row[0],row[2],row[3],row[4])


def price_facts_equal(a,b):
    return (a[:8]==b[:8] and Decimal(str(a[8]))==b[8]
            and a[9:]==b[9:])


def fx_facts_equal(a,b):
    return (a[:6]==b[:6] and Decimal(str(a[6]))==b[6]
            and a[7:]==b[7:])


def _fetch(cur,sql,source):
    cur.execute(sql,source)
    rows=[]
    while True:
        chunk=cur.fetchmany(10000)
        if not chunk: break
        rows.extend(tuple(x) for x in chunk)
    return rows


def actual_prices(cur):
    return _fetch(cur,"""SELECT source_id,source_snapshot_sha256,period_start,geography_code,
                                 product_code,tax_status,original_unit,original_price_text,
                                 price_per_original_unit,source_header,original_excel_row,
                                 quality_status
                         FROM wds.eu_oil_bulletin_prices WHERE source_id=?""",SOURCE_ID)


def actual_fx(cur):
    return _fetch(cur,"""SELECT source_id,source_snapshot_sha256,period_start,geography_code,
                                 source_price_sheet,original_exchange_rate_text,
                                 original_exchange_rate,source_header,original_excel_row
                         FROM wds.eu_oil_bulletin_fx_references WHERE source_id=?""",SOURCE_ID)


def verify(cur,wanted_prices,wanted_fx):
    check_contract(cur)
    db_prices=actual_prices(cur)
    db_fx=actual_fx(cur)
    found_price={price_key(row):row for row in db_prices}
    expected_price={price_key(row):row for row in wanted_prices}
    if (len(found_price)!=len(db_prices) or len(expected_price)!=len(wanted_prices)
            or found_price.keys()!=expected_price.keys()):
        raise ValueError("All-source EU Bulletin SQL price keys/count mismatch")
    for key,source in expected_price.items():
        if not price_facts_equal(found_price[key],source):
            raise ValueError(f"Original EU Bulletin SQL price fact differs at {key}")
    found_fx={fx_key(row):row for row in db_fx}
    expected_fx={fx_key(row):row for row in wanted_fx}
    if (len(found_fx)!=len(db_fx) or len(expected_fx)!=len(wanted_fx)
            or found_fx.keys()!=expected_fx.keys()):
        raise ValueError("All-source EU Bulletin FX key/count mismatch")
    for key,source in expected_fx.items():
        if not fx_facts_equal(found_fx[key],source):
            raise ValueError(f"Original EU Bulletin SQL FX fact differs at {key}")
    for table in (PRICE_TABLE,FX_TABLE):
        cur.execute(f"""SELECT COUNT(*) FROM {table} AS facts
                    LEFT JOIN wds.source_snapshots AS s
                      ON s.source_id=facts.source_id
                     AND s.snapshot_sha256=facts.source_snapshot_sha256
                    WHERE facts.source_id=? AND s.source_id IS NULL""",SOURCE_ID)
        if cur.fetchone()[0]:
            raise ValueError("Orphaned real source snapshot FK in "+table)
    cur.execute("""SELECT COUNT(*) FROM wds.v_eu_oil_bulletin_road_fuels
                   WHERE source_id=?""",SOURCE_ID)
    view_count=int(cur.fetchone()[0])
    view_keys={(r[2],r[3],r[4]) for r in wanted_prices if r[4] in ("euro95","diesel")}
    if view_count!=len(view_keys):
        raise ValueError(f"Analytical road-fuel view lost/duplicated original groups: {view_count} != {len(view_keys)}")
    cur.execute("""SELECT COUNT(*) FROM wds.v_eu_oil_bulletin_road_fuels
                   WHERE source_id=? AND geography_code='IT'
                     AND product_code IN ('euro95','diesel')""",SOURCE_ID)
    italian_view=int(cur.fetchone()[0])
    if italian_view<1500:
        raise ValueError("Italian 2005-to-current EU road-fuel view unexpectedly sparse")
    cur.execute("""SELECT quality_status,COUNT(*) FROM wds.eu_oil_bulletin_prices
                   WHERE source_id=? GROUP BY quality_status""",SOURCE_ID)
    quality_counts={str(k):int(n) for k,n in cur.fetchall()}
    wanted_quality=dict(collections.Counter(r[-1] for r in wanted_prices))
    if quality_counts!=wanted_quality:
        raise ValueError("Source anomalous zero/tax-inversion flags were altered")
    return {
      "source_id":SOURCE_ID,
      "original_sha256":wanted_prices[0][1],
      "sql_price_rows":len(db_prices),
      "sql_fx_reference_rows":len(db_fx),
      "sql_road_fuel_view_rows":view_count,
      "italy_road_fuel_view_rows":italian_view,
      "source_coverage_start":min(r[2] for r in wanted_prices).isoformat(),
      "source_coverage_end":max(r[2] for r in wanted_prices).isoformat(),
      "quality_counts":quality_counts,
      "original_snapshot_fks_valid":True,
      "all_source_rows_exactly_checked":True
    }


def _bulk_insert(cur,statement,records):
    # Chunked, transactional batches limit ODBC memory and packet pressure.
    cur.fast_executemany=True
    try:
        for start in range(0,len(records),2000):
            cur.executemany(statement,records[start:start+2000])
    finally:
        cur.fast_executemany=False


def apply(cur,wanted_prices,wanted_fx):
    install_schema(cur)
    check_contract(cur)
    register_source(cur,wanted_prices[0][1])
    exists_price={price_key(r):r for r in actual_prices(cur)}
    exists_fx={fx_key(r):r for r in actual_fx(cur)}
    new_prices=[]
    for row in wanted_prices:
        old=exists_price.get(price_key(row))
        if old is None: new_prices.append(row)
        elif not price_facts_equal(old,row):
            raise ValueError(f"Historical EU price revision not approved: {price_key(row)}")
    new_fx=[]
    for row in wanted_fx:
        old=exists_fx.get(fx_key(row))
        if old is None: new_fx.append(row)
        elif not fx_facts_equal(old,row):
            raise ValueError(f"Historical EU exchange-rate revision not approved: {fx_key(row)}")
    if new_prices:
        _bulk_insert(cur,"""INSERT INTO wds.eu_oil_bulletin_prices
            (source_id,source_snapshot_sha256,period_start,geography_code,product_code,
             tax_status,original_unit,original_price_text,price_per_original_unit,
             source_header,original_excel_row,quality_status)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",new_prices)
    if new_fx:
        _bulk_insert(cur,"""INSERT INTO wds.eu_oil_bulletin_fx_references
            (source_id,source_snapshot_sha256,period_start,geography_code,
             source_price_sheet,original_exchange_rate_text,original_exchange_rate,
             source_header,original_excel_row)
            VALUES (?,?,?,?,?,?,?,?,?)""",new_fx)
    result=verify(cur,wanted_prices,wanted_fx)
    result.update(
        inserted_price_rows=len(new_prices),
        inserted_fx_rows=len(new_fx),
        unchanged_price_rows=len(wanted_prices)-len(new_prices),
        unchanged_fx_rows=len(wanted_fx)-len(new_fx)
    )
    return result


def run_database(mode,prices,fx):
    con=connect()
    try:
        cur=con.cursor()
        if mode=="apply":
            result=apply(cur,prices,fx)
            con.commit()
        else:
            result=verify(cur,prices,fx)
            con.rollback()
        return result
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    mode=p.add_mutually_exclusive_group()
    mode.add_argument("--apply",action="store_true")
    mode.add_argument("--check",action="store_true")
    p.add_argument("--audit-output",type=Path)
    args=p.parse_args()
    prices,fx,qa=validated_rows()
    print(f"OFFICIAL_EU_BULLETIN_VERIFIED {len(prices)} price rows, "
          f"{len(fx)} FX reference rows from {qa['first_price_date']} to {qa['last_price_date']}")
    if not(args.apply or args.check):
        print("Offline source replay preview only; --apply or --check requires authorized WDS_DB_* SQL settings")
    else:
        result=run_database("apply" if args.apply else "check",prices,fx)
        print(json.dumps(result,indent=2))
        if args.audit_output:
            args.audit_output.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
