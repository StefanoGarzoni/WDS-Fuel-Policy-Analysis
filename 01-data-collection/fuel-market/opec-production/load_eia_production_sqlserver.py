#!/usr/bin/env python3
"""Full EIA original source crude+condensate SQL Server audit and replay.

Original EIA product/activity 57/1, complete 261 monthly and 261 annual
geography/group original source series (not OPEC published crude-only).
Default is offline, read-only source/S06 verification. --apply atomic real
SQL load. Second --apply must insert zero facts. --check exact readback.
"""
from __future__ import annotations
import argparse,csv,gzip,json,os,tempfile
from datetime import date
from decimal import Decimal
from pathlib import Path
from prepare_eia_production import (
    HERE,RAW,OUT,ORIGINAL_NAME,ORIGINAL_SHA,SOURCE_ID,SOURCE_URL,S_COLUMNS,
    F_COLUMNS,digest,process
)
REPO=HERE.parents[2]
SCHEMA=REPO/"01-data-collection/database/schema"
SOURCE_TABLE="wds.oil_production_series"
FACT_TABLE="wds.oil_production"

def official_source_replay():
    original=RAW/ORIGINAL_NAME
    if digest(original)!=ORIGINAL_SHA:raise ValueError("Original first party EIA bulk ZIP SHA mismatch")
    qa=json.loads((OUT/"source_quality.json").read_text())
    if qa["original_sha256"]!=ORIGINAL_SHA or qa["count"]["all_source_observation_cells"]!=117527:
        raise ValueError("EIA original source quality report stale/corrupt")
    with tempfile.TemporaryDirectory(prefix="eia_source_audit_") as d:
        process(RAW,Path(d))
        for file in ("source_quality.json","eia_crude_production_series_all.csv.gz",
                     "eia_crude_production_observations_all.csv.gz"):
            if (OUT/file).read_bytes()!=(Path(d)/file).read_bytes():
                raise ValueError(f"Original-to-normalized full EIA source bytes differ {file}")
    return qa

def read_csv(path,columns):
    with gzip.open(path,"rt",encoding="utf-8",newline="") as f:
        reader=csv.DictReader(f)
        if tuple(reader.fieldnames or ())!=columns:
            raise ValueError(f"Unexpected EIA original derived dataset CSV fields {path}")
        for row in reader:
            if any(v is None for v in row.values()):
                raise ValueError("Truncated EIA original normalized row")
            yield row

def source_series():
    out=[]
    for row in read_csv(OUT/"eia_crude_production_series_all.csv.gz",S_COLUMNS):
        if row["source_id"]!=SOURCE_ID or row["source_snapshot_sha256"]!=ORIGINAL_SHA:
            raise ValueError("Original series linked to unexpected source SHA")
        out.append(tuple(
            int(row[x]) if x=="original_jsonl_line" else row[x]
            for x in S_COLUMNS
        ))
    return out

def source_facts():
    out=[]
    for row in read_csv(OUT/"eia_crude_production_observations_all.csv.gz",F_COLUMNS):
        if row["source_id"]!=SOURCE_ID or row["source_snapshot_sha256"]!=ORIGINAL_SHA:
            raise ValueError("Original EIA observation linked to wrong source SHA")
        is_numeric=int(row["source_is_numeric"])
        value=row["original_value_text"]
        derived=Decimal(row["quantity_thousand_bpd_derived"]) if is_numeric else None
        if not is_numeric and (value!="--" or row["quantity_thousand_bpd_derived"]):
            raise ValueError("Original missing value wrongly converted into numerical observation")
        if is_numeric and not value:raise ValueError("Blank original EIA numeric value")
        out.append(tuple(
            date.fromisoformat(row[x]) if x=="period_start" else
            derived if x=="quantity_thousand_bpd_derived" else
            int(row[x]) if x in ("source_is_numeric","numeric_derivation_rounded","original_jsonl_line","original_series_cell_index") else
            row[x]
            for x in F_COLUMNS
        ))
    return out

def connect():
    import pyodbc
    variables=("WDS_DB_SERVER","WDS_DB_NAME","WDS_DB_USER","WDS_DB_PASSWORD")
    missing=[x for x in variables if not os.environ.get(x)]
    if missing:raise RuntimeError("Authorized SQL configuration missing: "+str(missing))
    if os.environ["WDS_DB_NAME"].lower() in ("master","tempdb","msdb","model"):
        raise ValueError("Refuse to write in SQL Server system database")
    return pyodbc.connect(
        "DRIVER={"+os.getenv("WDS_DB_DRIVER","ODBC Driver 18 for SQL Server")+"};"
        "SERVER="+os.environ["WDS_DB_SERVER"]+";"
        "DATABASE="+os.environ["WDS_DB_NAME"]+";"
        "UID="+os.environ["WDS_DB_USER"]+";"
        "PWD="+os.environ["WDS_DB_PASSWORD"]+";"
        "Encrypt="+os.getenv("WDS_DB_ENCRYPT","yes")+";"
        "TrustServerCertificate="+os.getenv("WDS_DB_TRUST_SERVER_CERTIFICATE","no")+";"
        "UseFMTONLY=Yes;",
        autocommit=False,timeout=25)

def install_schema(cur):
    for name in ("001_provenance.sql","020_eia_opec_crude_production.sql","021_eia_opec_crude_production_view.sql"):
        cur.execute((SCHEMA/name).read_text(encoding="utf-8"))

def check_contract(cur):
    for table in ("wds.data_sources","wds.source_snapshots",SOURCE_TABLE,FACT_TABLE):
        cur.execute("SELECT OBJECT_ID(?,'U')",table)
        if cur.fetchone()[0] is None:raise ValueError("Canonical SQL original EIA table missing "+table)
    cur.execute("SELECT OBJECT_ID('wds.v_eia_opec_world_production','V')")
    if cur.fetchone()[0] is None:raise ValueError("OPEC/World original-source SQL view missing")

def register_source(cur):
    cur.execute("SELECT category,dataset_slug FROM wds.data_sources WHERE source_id=?",SOURCE_ID)
    r=cur.fetchone()
    if r is None:
        cur.execute("""INSERT INTO wds.data_sources
        (source_id,category,dataset_slug,official_url)
        VALUES (?,'fuel-market','opec-production',?)""",SOURCE_ID,SOURCE_URL)
    elif tuple(r)!=("fuel-market","opec-production"):
        raise ValueError("EIA derived OPEC production source ID collision")
    file=(RAW/ORIGINAL_NAME).relative_to(REPO).as_posix()
    cur.execute("""SELECT raw_file_path FROM wds.source_snapshots
        WHERE source_id=? AND snapshot_sha256=?""",SOURCE_ID,ORIGINAL_SHA)
    old=cur.fetchone()
    if old is None:
        cur.execute("""INSERT INTO wds.source_snapshots
           (source_id,snapshot_sha256,raw_file_path,retrieved_at,published_at)
           VALUES (?,?,?,NULL,NULL)""",SOURCE_ID,ORIGINAL_SHA,file)
    elif old[0]!=file:
        raise ValueError("Changed immutable SHA source reference in SQL")

def sql_rows(cur,table,cols):
    cur.execute(f"SELECT {','.join('['+x+']' for x in cols)} FROM {table} WHERE source_id=?",SOURCE_ID)
    return [tuple(row) for row in cur.fetchall()]

def compare_exact(table,actual,original,keys):
    if len(actual)!=len(original):
        raise ValueError(f"Complete original EIA row count differs in {table}: SQL {len(actual)} vs source {len(original)}")
    indexed={}
    for row in actual:
        key=tuple(row[k] for k in keys)
        if key in indexed:raise ValueError("Duplicated original EIA SQL key "+str(key))
        indexed[key]=row
    for row in original:
        key=tuple(row[k] for k in keys)
        match=indexed.get(key)
        if match is None:raise ValueError(f"Missing original EIA row {table} {key}")
        if match!=row:
            for n,(a,b) in enumerate(zip(match,row)):
                if a!=b:raise ValueError(f"Original EIA SQL corruption detected in {table} {key} column {n}: SQL={a!r} SOURCE={b!r}")

def verify(cur,series,facts):
    check_contract(cur)
    ss=sql_rows(cur,SOURCE_TABLE,S_COLUMNS)
    ff=sql_rows(cur,FACT_TABLE,F_COLUMNS)
    compare_exact(SOURCE_TABLE,ss,series,(0,2))
    compare_exact(FACT_TABLE,ff,facts,(0,2,5))
    cur.execute("""SELECT COUNT(*),SUM(CASE WHEN w.world_thousand_bpd IS NOT NULL THEN 1 ELSE 0 END),
       SUM(CASE WHEN w.opec_thousand_bpd IS NOT NULL AND w.world_thousand_bpd>0
                      AND w.opec_thousand_bpd<=w.world_thousand_bpd THEN 1 ELSE 0 END)
       FROM wds.v_eia_opec_world_production w""")
    total,world_join,valid_share=cur.fetchone()
    if total!=696 or world_join!=696 or valid_share!=696:
        raise ValueError(f"Invalid source OPEC/World original periods/shares: {(total,world_join,valid_share)}")
    cur.execute("""SELECT frequency,COUNT(*),MIN(period_start),MAX(period_start)
                   FROM wds.oil_production WHERE source_id=? AND geo_code='OPEC'
                   GROUP BY frequency""",SOURCE_ID)
    coverage={row[0]:[int(row[1]),row[2].isoformat(),row[3].isoformat()] for row in cur.fetchall()}
    if coverage!={"M":[643,"1973-01-01","2026-07-01"],"A":[53,"1973-01-01","2025-01-01"]}:
        raise ValueError("Original full-history EIA OPEC aggregate date coverage mismatch "+str(coverage))
    cur.execute("""SELECT COUNT(*) FROM wds.oil_production p LEFT JOIN wds.source_snapshots s
                 ON s.source_id=p.source_id AND s.snapshot_sha256=p.source_snapshot_sha256
                 WHERE p.source_id=? AND s.source_id IS NULL""",SOURCE_ID)
    if cur.fetchone()[0]:raise ValueError("Orphan source fingerprint in EIA SQL facts")
    return {"source_id":SOURCE_ID,"raw_sha256":ORIGINAL_SHA,
        "source_series_sql_count":len(ss),"actual_observations_sql_count":len(ff),
        "opec_world_original_same_period_matches":int(world_join),
        "opec_aggregate_source_years_and_months":coverage,
        "all_original_sql_rows_exactly_source_replayed":True,
        "missing_values_not_imputed":True,
        "original_eia_not_opec_publisher":True,
        "sql_server_environment":"ephemeral test, not a permanent project DB"}

def insert_rows(cur,table,cols,rows):
    if not rows:return
    insert=f"INSERT INTO {table}({','.join('['+x+']' for x in cols)}) VALUES ({','.join('?' for _ in cols)})"
    cur.fast_executemany=True
    try:
        for offset in range(0,len(rows),2000):
            cur.executemany(insert,rows[offset:offset+2000])
    finally:
        cur.fast_executemany=False

def run_db(mode,series,facts):
    db=connect()
    try:
        cur=db.cursor()
        if mode=="apply":
            install_schema(cur)
            register_source(cur)
        check_contract(cur)
        oldseries=sql_rows(cur,SOURCE_TABLE,S_COLUMNS)
        oldfacts=sql_rows(cur,FACT_TABLE,F_COLUMNS)
        if oldseries:compare_exact(SOURCE_TABLE,oldseries,series,(0,2))
        if oldfacts:compare_exact(FACT_TABLE,oldfacts,facts,(0,2,5))
        if bool(oldseries)!=bool(oldfacts):raise ValueError("Partial source SQL installation")
        if mode=="apply" and not oldseries:
            insert_rows(cur,SOURCE_TABLE,S_COLUMNS,series)
            insert_rows(cur,FACT_TABLE,F_COLUMNS,facts)
        elif mode=="check" and (not oldseries or not oldfacts):
            raise ValueError("Cannot certify an unloaded SQL original source")
        result=verify(cur,series,facts)
        result["mode"]=mode
        result["inserted_series"]=len(series) if (mode=="apply" and not oldseries) else 0
        result["inserted_facts"]=len(facts) if (mode=="apply" and not oldfacts) else 0
        if mode=="apply":db.commit()
        else:db.rollback()
        return result
    except:
        db.rollback()
        raise
    finally:db.close()

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    choice=p.add_mutually_exclusive_group()
    choice.add_argument("--apply",action="store_true")
    choice.add_argument("--check",action="store_true")
    p.add_argument("--evidence",type=Path)
    args=p.parse_args()
    qa=official_source_replay()
    ss=source_series()
    ff=source_facts()
    if len(ss)!=522 or len(ff)!=117527:
        raise ValueError("EIA complete original source observation cardinality changed")
    print("EIA_ALL_ORIGINAL_COUNTRIES_AND_OPEC",len(ss),len(ff),qa["count"],flush=True)
    if args.apply or args.check:
        evidence=run_db("apply" if args.apply else "check",ss,ff)
        print("EIA_REAL_SQL_VERIFIED",json.dumps(evidence),flush=True)
        if args.evidence:args.evidence.write_text(json.dumps(evidence,indent=2)+"\n")
    else:print("No SQL actions, source-to-processed byte replay and full original census passed",flush=True)
