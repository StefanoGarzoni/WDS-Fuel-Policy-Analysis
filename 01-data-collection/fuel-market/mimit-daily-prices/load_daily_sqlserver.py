#!/usr/bin/env python3
"""Exact original-source MIMIT current 2026-11-22 daily SQL Server certification.

Safe offline source/CSV byte replay by default. --apply and --check require
authorized WDS_DB_* SQL Server config. Current-source IDs remain separate
from historical quarterly MIMIT source IDs; no permanent DB is assumed.
"""
from __future__ import annotations
import argparse,csv,gzip,json,os,tempfile
from datetime import date,datetime
from decimal import Decimal
from pathlib import Path
from normalize_daily import (
   ROOT,OUT,DATE,SOURCE_ID,PRICE_FILE,REG_FILE,PRICE_HASH,REG_HASH,
   P_COLUMNS,R_COLUMNS,process,sha
)

REPO=ROOT.parents[2]
SCHEMAS=REPO/"01-data-collection/database/schema"
P_TABLE="wds.station_fuel_prices"
R_TABLE="wds.station_registry_snapshots"
PRICE_COLS=("source_id","source_snapshot_sha256","archive_member","snapshot_date",
   "station_id","source_fuel_label","fuel_type","price_eur_per_unit","price_unit",
   "is_self","last_communicated_at","price_anomaly")
REG_COLS=("source_id","source_snapshot_sha256","archive_member","snapshot_date",
   "station_id","source_manager","source_brand","source_station_type","source_station_name",
   "source_address","source_municipality","source_province","source_latitude",
   "source_longitude","latitude","longitude","coordinate_anomaly")

def exact_source_replay():
    for path,pin in ((PRICE_FILE,PRICE_HASH),(REG_FILE,REG_HASH)):
        if sha(path)!=pin:raise ValueError("Unmodified official original file missing/changed")
    expected=(OUT/"validation_report.json").read_bytes()
    with tempfile.TemporaryDirectory(prefix="wds_mimit_") as d:
        process(Path(d))
        for basename in ("validation_report.json","mimit_daily_prices_2026-11-22.csv.gz",
                         "mimit_daily_registry_2026-11-22.csv.gz"):
            if (OUT/basename).read_bytes()!=(Path(d)/basename).read_bytes():
                raise ValueError(f"Original source-to-processed replay differs: {basename}")
    qa=json.loads(expected)
    if qa["original_price_rows"]!=92833 or qa["original_registry_rows"]!=23977:
        raise ValueError("Original source counts changed from verified source vintage")
    return qa

def _read(path,fields):
    with gzip.open(path,"rt",encoding="utf-8",newline="") as fd:
        reader=csv.DictReader(fd)
        if tuple(reader.fieldnames or ())!=fields:
            raise ValueError("Source columns differ from official canonical normalizer")
        for row in reader:
            if any(v is None for v in row.values()):
                raise ValueError("Incomplete normalized row")
            yield row

def expected_prices():
    out=[]
    for x in _read(OUT/"mimit_daily_prices_2026-11-22.csv.gz",P_COLUMNS):
        out.append((x["source_id"],x["source_snapshot_sha256"],x["archive_member"],
          date.fromisoformat(x["snapshot_date"]),int(x["station_id"]),
          x["source_fuel_label"],x["fuel_type"] or None,Decimal(x["price_eur_per_unit"]),
          x["price_unit"] or None,int(x["is_self"]),
          datetime.fromisoformat(x["last_communicated_at"]),int(x["price_anomaly"])))
    return out

def expected_registry():
    out=[]
    for x in _read(OUT/"mimit_daily_registry_2026-11-22.csv.gz",R_COLUMNS):
        row=tuple(
            date.fromisoformat(x[c]) if c=="snapshot_date"
            else int(x[c]) if c in ("station_id","coordinate_anomaly")
            else Decimal(x[c]) if c in ("latitude","longitude") and x[c]
            else None if c in ("latitude","longitude") else x[c]
            for c in REG_COLS
        )
        out.append(row)
    return out

def connect():
    import pyodbc
    vars=("WDS_DB_SERVER","WDS_DB_NAME","WDS_DB_USER","WDS_DB_PASSWORD")
    absent=[x for x in vars if not os.environ.get(x)]
    if absent:raise RuntimeError(f"Missing SQL Server environment: {absent}")
    if os.environ["WDS_DB_NAME"].lower() in ("master","tempdb","model","msdb"):
        raise ValueError("Refuse to write SQL Server system database")
    return pyodbc.connect(
      "DRIVER={"+os.getenv("WDS_DB_DRIVER","ODBC Driver 18 for SQL Server")+"};"
      "SERVER="+os.environ["WDS_DB_SERVER"]+";"
      "DATABASE="+os.environ["WDS_DB_NAME"]+";"
      "UID="+os.environ["WDS_DB_USER"]+";"
      "PWD="+os.environ["WDS_DB_PASSWORD"]+";"
      "Encrypt="+os.getenv("WDS_DB_ENCRYPT","yes")+";"
      "TrustServerCertificate="+os.getenv("WDS_DB_TRUST_SERVER_CERTIFICATE","no")+";"
      "UseFMTONLY=Yes;",
      autocommit=False,timeout=20)

def install_schema(cur):
    for name in ("001_provenance.sql","007_station_fuel_prices.sql",
                 "008_station_registry_snapshots.sql","019_mimit_current_daily_join_view.sql"):
        cur.execute((SCHEMAS/name).read_text(encoding="utf-8"))

def check_contract(cur):
    for table in ("wds.data_sources","wds.source_snapshots","wds.stations",
                  P_TABLE,R_TABLE):
        cur.execute("SELECT OBJECT_ID(?,'U')",table)
        if cur.fetchone()[0] is None:raise ValueError("Missing canonical SQL table "+table)
    cur.execute("SELECT OBJECT_ID('wds.v_mimit_current_daily_price_registry','V')")
    if cur.fetchone()[0] is None:raise ValueError("Missing current MIMIT same-day view")

def register_source(cur):
    cur.execute("SELECT category,dataset_slug FROM wds.data_sources WHERE source_id=?",SOURCE_ID)
    old=cur.fetchone()
    if old is None:
        cur.execute("""INSERT INTO wds.data_sources
           (source_id,category,dataset_slug,official_url)
           VALUES (?,'fuel-market','mimit-daily-prices',
           'https://www.mimit.gov.it/it/open-data/elenco-dataset/carburanti-prezzi-praticati-e-anagrafica-degli-impianti')""",SOURCE_ID)
    elif tuple(old)!=("fuel-market","mimit-daily-prices"):
        raise ValueError("Existing source ID is used by another dataset")
    for path,sha_value in ((PRICE_FILE,PRICE_HASH),(REG_FILE,REG_HASH)):
        expected_path=path.relative_to(REPO).as_posix()
        cur.execute("""SELECT raw_file_path FROM wds.source_snapshots
           WHERE source_id=? AND snapshot_sha256=?""",SOURCE_ID,sha_value)
        old=cur.fetchone()
        if old is None:
            cur.execute("""INSERT INTO wds.source_snapshots
               (source_id,snapshot_sha256,raw_file_path,retrieved_at,published_at)
               VALUES (?,?,?,NULL,NULL)""",SOURCE_ID,sha_value,expected_path)
        elif old[0]!=expected_path:
            raise ValueError("Immutable original SHA unexpectedly points to different source path")

def _actual(cur,table,cols):
    cur.execute(f"SELECT {','.join('['+x+']' for x in cols)} FROM {table} WHERE source_id=? AND snapshot_date=?",SOURCE_ID,DATE)
    return [tuple(x) for x in cur.fetchall()]

def _compare(table,actual,source,indices):
    if len(actual)!=len(source):raise ValueError(f"Original {table} SQL rows missing or duplicated: {len(actual)} != {len(source)}")
    act={}
    for row in actual:
        key=tuple(row[i] for i in indices)
        if key in act:raise ValueError(f"Duplicate physical SQL key {key}")
        act[key]=row
    for item in source:
        key=tuple(item[i] for i in indices)
        row=act.get(key)
        if row is None:raise ValueError(f"Original source key not in SQL: {key}")
        if row!=item:
            for i,(a,b) in enumerate(zip(row,item)):
                if a!=b:
                    raise ValueError(f"Original {table} SQL fact differs at {key} column {i}: {a!r} != {b!r}")

def verify(cur,prices,registry):
    check_contract(cur)
    actualp=_actual(cur,P_TABLE,PRICE_COLS)
    actualr=_actual(cur,R_TABLE,REG_COLS)
    _compare("prices",actualp,prices,(0,3,4,5,9))
    _compare("registry",actualr,registry,(0,3,4))
    cur.execute("""SELECT COUNT(*),COALESCE(SUM(CASE WHEN has_same_day_station_registry=0 THEN 1 ELSE 0 END),0)
        FROM wds.v_mimit_current_daily_price_registry WHERE source_id=? AND snapshot_date=?""",SOURCE_ID,DATE)
    count,missing=cur.fetchone()
    if (count,missing)!=(92833,0):
        raise ValueError(f"Daily original-source exact-date geo join mismatch: count={count}, missing={missing}")
    for table in (P_TABLE,R_TABLE):
        cur.execute(f"""SELECT COUNT(*) FROM {table} x LEFT JOIN wds.source_snapshots y
          ON x.source_id=y.source_id AND x.source_snapshot_sha256=y.snapshot_sha256
          WHERE x.source_id=? AND x.snapshot_date=? AND y.source_id IS NULL""",SOURCE_ID,DATE)
        if cur.fetchone()[0]:raise ValueError("Orphaned source original snapshot in "+table)
    return {
      "source_id":SOURCE_ID,"source_day":DATE,
      "real_sql_prices":len(actualp),"real_sql_registry_snapshots":len(actualr),
      "original_price_sha256":PRICE_HASH,"original_registry_sha256":REG_HASH,
      "same_day_station_registry_joined_prices":int(count)-int(missing),
      "unmatched_same_day_prices":int(missing),
      "all_original_rows_and_values_exactly_checked":True,
      "current_source_is_not_full_historical_quarterly_dataset":True,
      "no_permanent_database_claimed":True}

def insert_batches(cur,sql,rows):
    cur.fast_executemany=True
    try:
        for i in range(0,len(rows),1500):
            cur.executemany(sql,rows[i:i+1500])
    finally:
        cur.fast_executemany=False

def apply(cur,prices,registry):
    install_schema(cur)
    check_contract(cur)
    register_source(cur)
    existingp=_actual(cur,P_TABLE,PRICE_COLS)
    existingr=_actual(cur,R_TABLE,REG_COLS)
    if existingp:
        _compare("existing prices",existingp,prices,(0,3,4,5,9))
        prices_to_insert=[]
    else:prices_to_insert=prices
    if existingr:
        _compare("existing registry",existingr,registry,(0,3,4))
        registry_to_insert=[]
    else:registry_to_insert=registry
    cur.execute("SELECT station_id FROM wds.stations")
    existing_ids={int(row[0]) for row in cur.fetchall()}
    all_ids=sorted({row[4] for row in registry})
    missing_ids=[(i,) for i in all_ids if i not in existing_ids]
    if missing_ids:insert_batches(cur,"INSERT INTO wds.stations(station_id) VALUES (?)",missing_ids)
    if registry_to_insert:
        insert_batches(cur,"""INSERT INTO wds.station_registry_snapshots
          (source_id,source_snapshot_sha256,archive_member,snapshot_date,station_id,
          source_manager,source_brand,source_station_type,source_station_name,source_address,
          source_municipality,source_province,source_latitude,source_longitude,latitude,
          longitude,coordinate_anomaly) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",registry_to_insert)
    if prices_to_insert:
        insert_batches(cur,"""INSERT INTO wds.station_fuel_prices
          (source_id,source_snapshot_sha256,archive_member,snapshot_date,station_id,
           source_fuel_label,fuel_type,price_eur_per_unit,price_unit,is_self,
           last_communicated_at,price_anomaly)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",prices_to_insert)
    result=verify(cur,prices,registry)
    result.update({
      "inserted_prices":len(prices_to_insert),
      "inserted_registry":len(registry_to_insert),
      "inserted_station_ids":len(missing_ids),
      "unchanged_prices":len(prices)-len(prices_to_insert),
      "unchanged_registry":len(registry)-len(registry_to_insert)
    })
    return result

def run_db(mode,prices,registry):
    conn=connect()
    try:
        cur=conn.cursor()
        output=apply(cur,prices,registry) if mode=="apply" else verify(cur,prices,registry)
        if mode=="apply":conn.commit()
        else:conn.rollback()
        return output
    except Exception:
        conn.rollback()
        raise
    finally:conn.close()

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group()
    g.add_argument("--apply",action="store_true")
    g.add_argument("--check",action="store_true")
    p.add_argument("--evidence",type=Path)
    a=p.parse_args()
    qa=exact_source_replay()
    prices=expected_prices()
    registry=expected_registry()
    print("MIMIT_DAILY_SOURCE_REPLAY_OK",len(prices),len(registry),flush=True)
    if a.apply or a.check:
        result=run_db("apply" if a.apply else "check",prices,registry)
        print("MIMIT_DAILY_SQL_REAL_DATA",json.dumps(result),flush=True)
        if a.evidence:a.evidence.write_text(json.dumps(result,indent=2)+"\n")
    else:print("No SQL write; offline original/normalized equality verified")
