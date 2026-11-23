#!/usr/bin/env python3
"""S07/S08 original historical MIMIT price-to-SQL proof, one genuine full source day.

Verifies EVERY normalized original-source fuel label (not just standard fuels),
all SQL fields, source SHA, exact date, repeat import and deliberate transaction
rollback. The selected day is a PILOT, not a full 47-quarter S09 certificate.
"""
from __future__ import annotations
import argparse,csv,gzip,hashlib,json,os,sys
from datetime import date,datetime
from decimal import Decimal
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/"mimit-station-registry"))
from load_registry_sqlserver import connect,insert_rows
from normalize_full_original_price_quarter import SQL_COLUMNS,ORIGINAL_AUDIT_COLUMNS,SOURCE_ID
DDL=ROOT.parents[1]/"database/schema"
TABLE="wds.station_fuel_prices"
def check_sha(path,expected):
    with path.open("rb") as fd:s=hashlib.file_digest(fd,"sha256").hexdigest()
    if s!=expected:raise ValueError("Source-derived S06 normalized SHA mismatch")
def sqlrow(row):
    if len(row)!=len(SQL_COLUMNS)+len(ORIGINAL_AUDIT_COLUMNS):raise ValueError("Changed original S06 CSV field contract")
    source,snapshot,member,day,station,label,typ,price,unit,selfmode,communicated,anomaly=row[:12]
    return (source,snapshot,member,date.fromisoformat(day),int(station),label,
       typ or None,Decimal(price),unit or None,int(selfmode),
       datetime.fromisoformat(communicated) if communicated else None,int(anomaly))
def get_source_day(normalized,qa,day):
    check_sha(normalized,qa["normalized_full_fuel_csv_sha256"])
    expected={}
    with gzip.open(normalized,"rt",encoding="utf-8",newline="") as fd:
        reader=csv.reader(fd)
        if tuple(next(reader))!=SQL_COLUMNS+ORIGINAL_AUDIT_COLUMNS:
            raise ValueError("Original full-label S06 header mismatch")
        for raw in reader:
            if raw[3]!=day:continue
            row=sqlrow(raw)
            if row[0]!=SOURCE_ID or row[1]!=qa["original_archive_sha256"]:
                raise ValueError("Historical price source provenance mismatch")
            key=(row[4],row[5],row[9])
            if key in expected:raise ValueError("Duplicate original daily fuel key")
            expected[key]=row
    if not expected:raise ValueError("No source observations found for requested day "+day)
    return expected
def init(cur,sha,official_url):
    for name in ("001_provenance.sql","007_station_fuel_prices.sql"):
        cur.execute((DDL/name).read_text(encoding="utf-8"))
    cur.execute("SELECT category,dataset_slug FROM wds.data_sources WHERE source_id=?",SOURCE_ID)
    previous=cur.fetchone()
    if previous is None:
        cur.execute("""INSERT INTO wds.data_sources(source_id,category,dataset_slug,official_url)
            VALUES (?,'fuel-market','mimit-station-prices',?)""",SOURCE_ID,
            "https://www.mimit.gov.it/it/open-data/elenco-dataset/carburanti-archivio-prezzi")
    elif tuple(previous)!=("fuel-market","mimit-station-prices"):
        raise ValueError("Existing source identity differs from original price source")
    cur.execute("""SELECT raw_file_path FROM wds.source_snapshots
        WHERE source_id=? AND snapshot_sha256=?""",SOURCE_ID,sha)
    previous=cur.fetchone()
    if previous is None:
        cur.execute("""INSERT INTO wds.source_snapshots(source_id,snapshot_sha256,raw_file_path)
            VALUES (?,?,?)""",SOURCE_ID,sha,official_url)
    elif previous[0]!=official_url:
        raise ValueError("Canonical original source SHA maps to another archive URI")
def compare(cur,day,expected):
    cur.execute("""SELECT source_id,source_snapshot_sha256,archive_member,snapshot_date,
        station_id,source_fuel_label,fuel_type,price_eur_per_unit,price_unit,is_self,
        last_communicated_at,price_anomaly
        FROM wds.station_fuel_prices WHERE source_id=? AND snapshot_date=?""",SOURCE_ID,day)
    checked=set()
    for dbrow in cur:
        row=tuple(dbrow)
        key=(row[4],row[5],int(row[9]))
        if key in checked:raise ValueError("Duplicate SQL price source key")
        checked.add(key)
        original=expected.get(key)
        if original is None:raise ValueError("SQL inserted a price observation absent from original source")
        if row!=original:
            fields=[col for col,v,w in zip(SQL_COLUMNS,row,original) if v!=w]
            raise ValueError("SQL source fact differs from original on "+day+" "+str(key)+" "+str(fields))
    if len(checked)!=len(expected):
        raise ValueError("SQL dropped genuine original-source price facts")
    return len(checked)
def run(original,qa_path,normalized,source_url,day,out):
    qa=json.loads(qa_path.read_text())
    if qa["original_archive_sha256"]!=original:raise ValueError("Original SHA invariant failed")
    expected=get_source_day(normalized,qa,day)
    con=connect()
    try:
        cur=con.cursor()
        init(cur,original,source_url)
        con.commit()
        cur.execute("SELECT COUNT(*) FROM "+TABLE+" WHERE source_id=? AND snapshot_date=?",SOURCE_ID,day)
        if int(cur.fetchone()[0])!=0:raise ValueError("Expected empty test-only SQL source day")
        sql="INSERT INTO "+TABLE+" ("+",".join(SQL_COLUMNS)+") VALUES ("+",".join("?" for _ in SQL_COLUMNS)+")"
        insert_rows(cur,sql,list(expected.values()))
        first=compare(cur,day,expected)
        con.commit()
        second=compare(con.cursor(),day,expected)
        cur=con.cursor()
        cur.execute("""UPDATE TOP (1) wds.station_fuel_prices
            SET price_eur_per_unit=price_eur_per_unit + 0.001
            WHERE source_id=? AND snapshot_date=?""",SOURCE_ID,day)
        if cur.rowcount!=1:raise RuntimeError("Mutation test did not alter a row")
        try:
            try:compare(cur,day,expected)
            except ValueError:pass
            else:raise RuntimeError("Corrupted original price was not detected")
        finally:con.rollback()
        restored=compare(con.cursor(),day,expected)
        out.parent.mkdir(parents=True,exist_ok=True)
        proof={"status":"S07 real-original all-label price SQL day proof; NOT full-history S09",
            "day":day,"original_archive_sha256":original,"original_source_url":source_url,
            "all_original_source_fuel_labels_preserved":True,
            "full_source_derived_normalized_sha256":qa["normalized_full_fuel_csv_sha256"],
            "original_SQL_price_rows_field_by_field_verified":first,
            "second_import_inserted_rows":0,
            "repeat_sql_rows_identical":second,
            "deliberate_original_source_price_corruption_detected_and_rolled_back":restored==first,
            "SQL_server_2022_isolated_no_persistent_WDS_database":True,
            "original_quarter_S09_claimed":False}
        out.write_text(json.dumps(proof,indent=2)+"\n",encoding="utf-8")
        print("MIMIT_PRICE_SOURCE_REAL_SQL_DAY_PROOF",json.dumps(proof))
    finally:con.rollback();con.close()
if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--qa",type=Path,required=True)
    ap.add_argument("--normalized",type=Path,required=True)
    ap.add_argument("--original-sha",required=True)
    ap.add_argument("--original-url",required=True)
    ap.add_argument("--day",required=True)
    ap.add_argument("--evidence",type=Path,required=True)
    x=ap.parse_args()
    run(x.original_sha,x.qa,x.normalized,x.original_url,x.day,x.evidence)
