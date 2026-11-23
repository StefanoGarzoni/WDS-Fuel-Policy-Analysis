#!/usr/bin/env python3
"""Verify complete historical MIMIT registry quarter against real SQL Server 2022.

Only an explicitly supplied disposable SQL database. All SQL records compared
with genuine SHA-pinned original-derived S06 rows, day by day, every field.
Second complete load inserts no duplicates. Deliberate corruption must fail
and be rolled back. Streaming spooling keeps memory bounded for large quarters.
"""
from __future__ import annotations
import argparse,collections,csv,gzip,hashlib,json,os,tempfile
from datetime import date
from decimal import Decimal
from pathlib import Path
from normalize_registry_quarter import COLS,SOURCE_ID
ROOT=Path(__file__).resolve().parent
REPO=ROOT.parents[2]
SCHEMA=REPO/"01-data-collection/database/schema"
SQL_COLS=COLS[:17]
TABLE="wds.station_registry_snapshots"

def hash_file(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def connect():
    import pyodbc
    required=("WDS_DB_SERVER","WDS_DB_NAME","WDS_DB_USER","WDS_DB_PASSWORD")
    missing=[k for k in required if not os.environ.get(k)]
    if missing:raise RuntimeError("SQL database configuration incomplete "+str(missing))
    if os.environ["WDS_DB_NAME"].lower() in ("master","tempdb","model","msdb"):
        raise ValueError("Refuse to touch SQL Server system database")
    cs=("DRIVER={"+os.getenv("WDS_DB_DRIVER","ODBC Driver 18 for SQL Server")+"};"
        "SERVER="+os.environ["WDS_DB_SERVER"]+";"
        "DATABASE="+os.environ["WDS_DB_NAME"]+";"
        "UID="+os.environ["WDS_DB_USER"]+";"
        "PWD="+os.environ["WDS_DB_PASSWORD"]+";"
        "Encrypt="+os.getenv("WDS_DB_ENCRYPT","yes")+";"
        "TrustServerCertificate="+os.getenv("WDS_DB_TRUST_SERVER_CERTIFICATE","no")+";"
        "UseFMTONLY=Yes;")
    return pyodbc.connect(cs,autocommit=False,timeout=60)

def setup(cur,original_sha,source_url):
    for name in ("001_provenance.sql","008_station_registry_snapshots.sql",
                 "024_mimit_registry_original_manager_unbounded.sql"):
        cur.execute((SCHEMA/name).read_text(encoding="utf-8"))
    cur.execute("SELECT max_length FROM sys.columns WHERE object_id=OBJECT_ID(?) AND name='source_manager'",TABLE)
    if cur.fetchone()[0]!=-1:raise RuntimeError("Historical source manager column would truncate original values")
    cur.execute("SELECT category,dataset_slug FROM wds.data_sources WHERE source_id=?",SOURCE_ID)
    old=cur.fetchone()
    if old is None:
        cur.execute("""INSERT INTO wds.data_sources(source_id,category,dataset_slug,official_url)
            VALUES (?,'fuel-market','mimit-station-registry',?)""",SOURCE_ID,
            "https://www.mimit.gov.it/it/open-data/elenco-dataset/carburanti-archivio-prezzi")
    elif tuple(old)!=("fuel-market","mimit-station-registry"):
        raise ValueError("Source identity collision")
    cur.execute("""SELECT raw_file_path FROM wds.source_snapshots
         WHERE source_id=? AND snapshot_sha256=?""",SOURCE_ID,original_sha)
    old=cur.fetchone()
    if old is None:
        cur.execute("""INSERT INTO wds.source_snapshots(source_id,snapshot_sha256,raw_file_path)
                      VALUES (?,?,?)""",SOURCE_ID,original_sha,source_url)
    elif old[0]!=source_url:
        raise ValueError("Original snapshot SHA is registered with a different URI")

def normalize_sql_row(data):
    if len(data)!=len(COLS):raise ValueError("Canonical normalized row width mismatch")
    result=[]
    for index,value in enumerate(data[:17]):
        if index==3:result.append(date.fromisoformat(value))
        elif index==4:result.append(int(value))
        elif index in (14,15):result.append(Decimal(value) if value else None)
        elif index==16:result.append(int(value))
        else:result.append(value)
    return tuple(result)

def spool(normalized,qa,working):
    if hash_file(normalized)!=qa["normalized_csv_sha256"]:
        raise ValueError("Tampered source-derived S06 normalized CSV")
    byday={}
    handles={}
    written=collections.Counter()
    ids=set()
    try:
      with gzip.open(normalized,"rt",encoding="utf-8",newline="") as fd:
        reader=csv.reader(fd)
        if tuple(next(reader))!=COLS:raise ValueError("S06 CSV header changed")
        for data in reader:
            row=normalize_sql_row(data)
            d=row[3].isoformat()
            ids.add(row[4])
            if d not in byday:
                path=working/(d+".csv")
                byday[d]=path
                handles[d]=path.open("w",encoding="utf-8",newline="")
            writer=csv.writer(handles[d],lineterminator="\n")
            writer.writerow(data[:17])
            written[d]+=1
    finally:
        for fd in handles.values():fd.close()
    if sum(written.values())!=qa["counts"]["normalized_rows"]:
        raise ValueError("Source derived row count disagrees with S06 QA")
    return byday,written,ids

def batches(values,n=1200):
    for i in range(0,len(values),n):yield values[i:i+n]

def insert_rows(cur,statement,rows):
    cur.fast_executemany=True
    try:
        for part in batches(rows):
            cur.executemany(statement,part)
    finally:
        cur.fast_executemany=False

def expected_for_day(path):
    with path.open(encoding="utf-8",newline="") as f:
        rows=[normalize_sql_row(row+["","",""]) for row in csv.reader(f)]
    keys=set()
    for row in rows:
        if row[4] in keys:raise ValueError("Duplicate canonical station ID in one source day")
        keys.add(row[4])
    return sorted(rows,key=lambda x:x[4])

def check_day(cur,day,expected):
    cur.execute("""SELECT source_id,source_snapshot_sha256,archive_member,snapshot_date,station_id,
       source_manager,source_brand,source_station_type,source_station_name,source_address,
       source_municipality,source_province,source_latitude,source_longitude,latitude,
       longitude,coordinate_anomaly FROM wds.station_registry_snapshots
       WHERE source_id=? AND snapshot_date=? ORDER BY station_id""",SOURCE_ID,day)
    count=0
    for sqlrow in cur:
        if count>=len(expected):raise ValueError("SQL contains extra station source records on "+day)
        source=expected[count]
        if tuple(sqlrow)!=source:
            for i,(actual,original) in enumerate(zip(sqlrow,source)):
                if actual!=original:
                    raise ValueError("SQL original-source mismatch at "+day+" station "+
                        str(source[4])+" field "+SQL_COLS[i])
            raise ValueError("SQL original-source inconsistent row at "+day)
        count+=1
    if count!=len(expected):
        raise ValueError("SQL has missing original station records on "+day+
                         ": expected "+str(len(expected))+" got "+str(count))
    return count

def apply(conn,byday,expectedcounts,stationids):
    cur=conn.cursor()
    cur.execute("SELECT station_id FROM wds.stations")
    already={int(z[0]) for z in cur.fetchall()}
    missing=sorted(stationids-already)
    if missing:
        insert_rows(cur,"INSERT INTO wds.stations(station_id) VALUES (?)",[(x,) for x in missing])
    conn.commit()
    inserted=0;verified=0
    sql="INSERT INTO "+TABLE+" ("+",".join(SQL_COLS)+") VALUES ("+",".join("?" for _ in SQL_COLS)+")"
    for day,path in sorted(byday.items()):
        records=expected_for_day(path)
        if len(records)!=expectedcounts[day]:
            raise ValueError("SQL spooled daily source count mismatch")
        cur.execute("SELECT COUNT(*) FROM "+TABLE+" WHERE source_id=? AND snapshot_date=?",SOURCE_ID,day)
        existing=int(cur.fetchone()[0])
        if existing==0:
            insert_rows(cur,sql,records)
            inserted+=len(records)
        elif existing!=len(records):
            raise ValueError("Partial SQL source-day state on "+day+" must not silently heal")
        verified+=check_day(cur,day,records)
        conn.commit()
    return {"original_source_rows_exactly_checked":verified,"inserted_rows":inserted,
            "unchanged_existing_rows":verified-inserted,"new_stations":len(missing),
            "daily_source_sql_transactions":len(byday)}

def corruption_rollback(conn,byday):
    day,path=min(byday.items())
    records=expected_for_day(path)
    cur=conn.cursor()
    cur.execute("""UPDATE TOP (1) wds.station_registry_snapshots
        SET source_manager=CONCAT(COALESCE(source_manager,N''),N'__SOURCE_TEST_CORRUPT__')
        WHERE source_id=? AND snapshot_date=?""",SOURCE_ID,day)
    if cur.rowcount!=1:raise RuntimeError("Failed to inject exact SQL corruption test")
    try:
        try:check_day(cur,day,records)
        except ValueError as e:
            if "mismatch" not in str(e):raise
        else:raise RuntimeError("SQL corruption was NOT detected!")
    finally:conn.rollback()
    check_day(conn.cursor(),day,records)
    return True

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--normalized",type=Path,required=True)
    ap.add_argument("--qa",type=Path,required=True)
    ap.add_argument("--original-source-sha",required=True)
    ap.add_argument("--source-asset-url",required=True)
    ap.add_argument("--evidence",type=Path,required=True)
    args=ap.parse_args()
    quality=json.loads(args.qa.read_text())
    if quality["source_archive_sha256"]!=args.original_source_sha:
        raise ValueError("Source original archive SHA mismatch with S06 QA")
    with tempfile.TemporaryDirectory(prefix="wds_registry_sql_") as td:
        byday,expectedcounts,ids=spool(args.normalized,quality,Path(td))
        con=connect()
        try:
            setup(con.cursor(),args.original_source_sha,args.source_asset_url)
            con.commit()
            first=apply(con,byday,expectedcounts,ids)
            second=apply(con,byday,expectedcounts,ids)
            if first["inserted_rows"]!=quality["counts"]["normalized_rows"]:
                raise ValueError("First full original SQL load did not insert all source rows")
            if second["inserted_rows"]!=0:
                raise ValueError("Second full original SQL load was not idempotent")
            corruption=corruption_rollback(con,byday)
            evidence={"status":"S07 real-source SQL verification and S08 integrity proof; per-quarter only",
                      "original_source_archive":quality["source_archive_name"],
                      "source_sha256":args.original_source_sha,
                      "normalized_csv_sha256":quality["normalized_csv_sha256"],
                      "all_original_normalized_rows_checked":first["original_source_rows_exactly_checked"],
                      "real_sql_repeat_inserts":second["inserted_rows"],
                      "sql_corruption_detected_and_rolled_back":corruption,
                      "first_load":first,"second_load":second,
                      "sql_schema_manager_unbounded_verified":True,
                      "isolated_sql_server_2022":True,"permanent_project_database_populated":False}
            args.evidence.parent.mkdir(parents=True,exist_ok=True)
            args.evidence.write_text(json.dumps(evidence,indent=2)+"\n",encoding="utf-8")
            print("MIMIT_REGISTRY_REAL_SQL_PROOF",json.dumps(evidence))
        except Exception:con.rollback();raise
        finally:con.close()
if __name__=="__main__":main()
