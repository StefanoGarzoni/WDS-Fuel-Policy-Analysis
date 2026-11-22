#!/usr/bin/env python3
"""Reproducible full-source Eurostat oil imports/stocks SQL Server load.

Safe preview by default. --apply is atomic: original-source SHA, complete
stored normalized dataset, source FK and every compressed fact is checked;
a detected existing revision rolls the whole transaction back. --check is
strict read-only on base tables (temporary session tables only). Real zeros
are losslessly stored as source-series-specific contiguous month runs.
"""
from __future__ import annotations
import argparse
import csv
import gzip
import json
import os
from datetime import date
from decimal import Decimal
from pathlib import Path
from prepare_eurostat import (
    HERE,PROCESSED,RAW,SOURCE_ID,SOURCE_DATE,SOURCE_FILES,SOURCE_HASHES,
    NONZERO_FIELDS,ZERO_FIELDS,sha256,next_month
)

REPO=HERE.parents[2]
SCHEMA=REPO/"01-data-collection/database/schema"
PROVENANCE="001_provenance.sql"
NON_TABLE="wds.oil_supply_nonzero"
ZERO_TABLE="wds.oil_supply_zero_runs"
MONTH_TABLE="wds.oil_supply_month_calendar"
TYPES={
 "nonzero":(NON_TABLE,NONZERO_FIELDS,"period_start"),
 "zero_runs":(ZERO_TABLE,ZERO_FIELDS,"first_period")
}

def connect():
    import pyodbc
    env=("WDS_DB_SERVER","WDS_DB_NAME","WDS_DB_USER","WDS_DB_PASSWORD")
    bad=[name for name in env if not os.getenv(name)]
    if bad:raise RuntimeError("SQL Server connection not configured: "+str(bad))
    if os.environ["WDS_DB_NAME"].lower() in ("master","tempdb","msdb","model"):
        raise ValueError("Cannot operate on SQL Server system databases")
    return pyodbc.connect(
        "DRIVER={"+os.getenv("WDS_DB_DRIVER","ODBC Driver 18 for SQL Server")+"};"
        "SERVER="+os.environ["WDS_DB_SERVER"]+";"
        "DATABASE="+os.environ["WDS_DB_NAME"]+";"
        "UID="+os.environ["WDS_DB_USER"]+";"
        "PWD="+os.environ["WDS_DB_PASSWORD"]+";"
        "Encrypt="+os.getenv("WDS_DB_ENCRYPT","yes")+";"
        "TrustServerCertificate="+os.getenv("WDS_DB_TRUST_SERVER_CERTIFICATE","no")+";"
        "UseFMTONLY=Yes;",
        timeout=30,autocommit=False
    )

def validate_raw_qa():
    p=PROCESSED/"source_quality.json"
    if not p.is_file():raise ValueError("Source-quality QA report absent")
    report=json.loads(p.read_text(encoding="utf-8"))
    if set(report)!=set(SOURCE_FILES):raise ValueError("Source QA dataset codes differ")
    for code,filename in SOURCE_FILES.items():
        raw=RAW/filename
        q=report[code]
        if not raw.is_file() or sha256(raw)!=SOURCE_HASHES[code]:
            raise ValueError("Exact official frozen original source missing/mutated "+code)
        if q["original_sha256"]!=SOURCE_HASHES[code] or q["source_id"]!=SOURCE_ID:
            raise ValueError("CSV source provenance differs from official source original")
        if q["original_numeric_cells"]!=q["original_nonzero_cells"]+q["original_zero_cells"]:
            raise ValueError("Original zero/nonzero accounting broken")
        if q["original_series"]<50000 or q["compressed_zero_runs"]<500:
            raise ValueError("Unexpectedly sparse original source")
        for kind in TYPES:
            if not (PROCESSED/f"{code}_{kind}_all.csv.gz").is_file():
                raise ValueError("Normalized full-history file missing")
    return report

def install_schema(cur):
    for name in (PROVENANCE,"017_eurostat_oil_supply.sql","018_eurostat_oil_supply_view.sql"):
        cur.execute((SCHEMA/name).read_text(encoding="utf-8"))

def check_contract(cur):
    for table in ("data_sources","source_snapshots",
                  "oil_supply_nonzero","oil_supply_zero_runs","oil_supply_month_calendar"):
        cur.execute("SELECT OBJECT_ID(?,'U')","wds."+table)
        if cur.fetchone()[0] is None:raise ValueError("Missing canonical table: "+table)
    cur.execute("SELECT OBJECT_ID('wds.v_oil_supply_all_observed','V')")
    if cur.fetchone()[0] is None:raise ValueError("Missing observed-zero reconstruction view")
    for constraint,table in (
        ("FK_wds_oil_supply_nonzero_snapshot",NON_TABLE),
        ("FK_wds_oil_supply_zero_runs_snapshot",ZERO_TABLE)
    ):
        cur.execute("SELECT COUNT(*) FROM sys.foreign_keys WHERE name=? AND parent_object_id=OBJECT_ID(?)",constraint,table)
        if cur.fetchone()[0]!=1:raise ValueError("Missing original-source FK "+constraint)

def register_sources(cur,report):
    cur.execute("SELECT category,dataset_slug FROM wds.data_sources WHERE source_id=?",SOURCE_ID)
    old=cur.fetchone()
    if old is None:
        cur.execute("""INSERT INTO wds.data_sources
            (source_id,category,dataset_slug,official_url) VALUES
            (?,'fuel-market','oil-imports-stocks',
            'https://ec.europa.eu/eurostat/databrowser/product/view/nrg_stk_oilm')""",SOURCE_ID)
    elif tuple(old)!=("fuel-market","oil-imports-stocks"):
        raise ValueError("Source identifier collision")
    for code,filename in SOURCE_FILES.items():
        digest=report[code]["original_sha256"]
        path=(RAW/filename).relative_to(REPO).as_posix()
        cur.execute("""SELECT raw_file_path FROM wds.source_snapshots
                       WHERE source_id=? AND snapshot_sha256=?""",SOURCE_ID,digest)
        old=cur.fetchone()
        if old is None:
            cur.execute("""INSERT INTO wds.source_snapshots
               (source_id,snapshot_sha256,raw_file_path,retrieved_at,published_at)
               VALUES (?,?,?,NULL,NULL)""",SOURCE_ID,digest,path)
        elif old[0]!=path:
            raise ValueError("Original source SHA points to a different raw file")
        start,end=report[code]["first_month_column"],report[code]["last_month_column"]
        month=start
        while True:
            original_date=month+"-01"
            cur.execute("""IF NOT EXISTS
                (SELECT 1 FROM wds.oil_supply_month_calendar
                 WHERE dataset_code=? AND period_start=?)
                INSERT INTO wds.oil_supply_month_calendar(dataset_code,period_start)
                    VALUES (?,?)""",code,original_date,code,original_date)
            if month==end:break
            month=next_month(month)

def parsed_records(code,kind):
    path=PROCESSED/f"{code}_{kind}_all.csv.gz"
    target,fields,_=TYPES[kind]
    with gzip.open(path,"rt",encoding="utf-8",newline="") as source:
        rows=csv.DictReader(source)
        if rows.fieldnames!=list(fields):
            raise ValueError("Normalized original source CSV header changed: "+path.name)
        for n,row in enumerate(rows,2):
            if any(v is None for v in row.values()):
                raise ValueError(f"Malformed input CSV record {code}/{kind}:{n}")
            if row["source_id"]!=SOURCE_ID or row["source_snapshot_sha256"]!=SOURCE_HASHES[code] or row["dataset_code"]!=code:
                raise ValueError(f"Invalid source identity in normalized CSV {code}/{kind}:{n}")
            if row["unit_code"]!="THS_T" or row["original_flag"] not in ("","p"):
                raise ValueError("Unexpected original unit/status qualifier")
            if kind=="nonzero":
                dateval=date.fromisoformat(row["period_start"])
                val=Decimal(row["quantity_thousand_tonnes"])
                if val==0 or val!=Decimal(row["original_numeric_text"]):
                    raise ValueError("Nonzero source value precision or RLE classification invalid")
                values=tuple(
                    dateval if field=="period_start" else
                    val if field=="quantity_thousand_tonnes" else
                    int(row[field]) if field=="original_tsv_row" else row[field]
                    for field in fields
                )
            else:
                first=date.fromisoformat(row["first_period"])
                last=date.fromisoformat(row["last_period"])
                length=int(row["number_of_months"])
                if (last.year-first.year)*12+(last.month-first.month)+1!=length or length<=0:
                    raise ValueError("Lossless zero-run month length mismatch")
                if Decimal(row["original_numeric_text"])!=0:
                    raise ValueError("Zero-run contains nonzero literal")
                values=tuple(
                    first if field=="first_period" else
                    last if field=="last_period" else
                    length if field=="number_of_months" else
                    int(row[field]) if field=="original_tsv_row" else row[field]
                    for field in fields
                )
            yield values

def join_keys(kind):
    return (
       ("dataset_code","original_series_key","period_start")
       if kind=="nonzero" else
       ("dataset_code","original_series_key","first_period")
    )

def stage_and_compare(cur,code,kind, *, apply=False, batch_size=6000):
    target,fields,_=TYPES[kind]
    stage="#wds_oil_stage"
    selectcols=",".join("["+f+"]" for f in fields)
    keys=join_keys(kind)
    join=" AND ".join("t.["+key+"]=s.["+key+"]" for key in keys)
    othercols=[c for c in fields if c not in keys]
    mismatch=" OR ".join("t.["+col+"]<>s.["+col+"]" for col in othercols)
    # The staging schema is copied exactly from the canonical target schema;
    # all original numeric text/flag dimensions are compared without rounding.
    cur.execute(f"SELECT TOP (0) {selectcols} INTO {stage} FROM {target};")
    insert_stage=f"INSERT INTO {stage}({selectcols}) VALUES ({','.join('?' for _ in fields)})"
    created=0
    already=0
    inspected=0
    count_batches=0

    def commit_batch(records):
        nonlocal created,already,inspected,count_batches
        if not records:return
        cur.fast_executemany=True
        try:
            cur.executemany(insert_stage,records)
        finally:
            cur.fast_executemany=False
        cur.execute(f"""SELECT COUNT(*) FROM {stage} s JOIN {target} t
            ON {join} WHERE {mismatch}""")
        conflicts=int(cur.fetchone()[0])
        if conflicts:raise ValueError(f"Original Eurostat SQL fact conflict {code}/{kind}: {conflicts}")
        if apply:
            cur.execute(f"""INSERT INTO {target} ({selectcols})
                SELECT {','.join('s.['+f+']' for f in fields)} FROM {stage} s
                WHERE NOT EXISTS (SELECT 1 FROM {target} t WITH (UPDLOCK,HOLDLOCK)
                                  WHERE {join})""")
            inserted=int(cur.rowcount)
        else:
            inserted=0
        cur.execute(f"""SELECT COUNT(*) FROM {stage} s
             LEFT JOIN {target} t ON {join}
             WHERE t.dataset_code IS NULL OR ({mismatch})""")
        incomplete=int(cur.fetchone()[0])
        if incomplete:raise ValueError(f"Source-SQL exact staging comparison failed {code}/{kind}: {incomplete}")
        created+=inserted
        already+=len(records)-inserted
        inspected+=len(records)
        count_batches+=1
        cur.execute(f"DELETE FROM {stage}")
    chunk=[]
    for row in parsed_records(code,kind):
        chunk.append(row)
        if len(chunk)>=batch_size:
            commit_batch(chunk)
            chunk=[]
    commit_batch(chunk)
    cur.execute(f"DROP TABLE {stage}")
    print("EUROSTAT_SQL_STAGE",code,kind,"checked",inspected,
          "inserted",created,"unchanged",already,"batches",count_batches,flush=True)
    return {"source_dataset":code,"storage_kind":kind,"inspected":inspected,
            "inserted":created,"unchanged":already,"batches":count_batches}

def verify_complete(cur,report):
    check_contract(cur)
    outcome={}
    for code,qa in report.items():
        cur.execute(f"""SELECT COUNT(*), SUM(CASE WHEN quantity_thousand_tonnes<0 THEN 1 ELSE 0 END),
            SUM(CASE WHEN original_flag='p' THEN 1 ELSE 0 END)
            FROM {NON_TABLE} WHERE source_id=? AND dataset_code=?""",SOURCE_ID,code)
        nz,neg,provisional_nz=cur.fetchone()
        cur.execute(f"""SELECT COUNT(*), COALESCE(SUM(CAST(number_of_months AS BIGINT)),0),
            COALESCE(SUM(CASE WHEN original_flag='p' THEN CAST(number_of_months AS BIGINT) ELSE 0 END),0)
            FROM {ZERO_TABLE} WHERE source_id=? AND dataset_code=?""",SOURCE_ID,code)
        nrun,zero,provisional_zero=cur.fetchone()
        values={
          "real_sql_nonzero_facts":int(nz),
          "real_sql_zero_runs":int(nrun),
          "expanded_real_source_numeric_facts":int(nz)+int(zero),
          "expanded_real_source_zero_facts":int(zero),
          "real_sql_negative_facts":int(neg or 0),
          "real_sql_provisional_facts":int(provisional_nz or 0)+int(provisional_zero or 0)
        }
        checks={
          "real_sql_nonzero_facts":qa["original_nonzero_cells"],
          "real_sql_zero_runs":qa["compressed_zero_runs"],
          "expanded_real_source_numeric_facts":qa["original_numeric_cells"],
          "expanded_real_source_zero_facts":qa["original_zero_cells"],
          "real_sql_negative_facts":qa["source_negative_nonzero_cells"],
          "real_sql_provisional_facts":qa["source_provisional_cells"]
        }
        if values!=checks:
            raise ValueError(f"Eurostat source numeric/zero compression SQL totals differ at {code}: {values} != {checks}")
        # The original monthly period calendar is exact: no inventions or skipped years.
        cur.execute("SELECT COUNT(*),MIN(period_start),MAX(period_start) FROM wds.oil_supply_month_calendar WHERE dataset_code=?",code)
        n,first,last=cur.fetchone()
        if (int(n),first.isoformat()[:7],last.isoformat()[:7])!=(
             qa["source_month_columns"],qa["first_month_column"],qa["last_month_column"]):
            raise ValueError("Eurostat source month calendar different from original")
        # FK enforced by database; additionally check all historical source SHA values.
        for table in (NON_TABLE,ZERO_TABLE):
            cur.execute(f"""SELECT COUNT(*) FROM {table}
              WHERE source_id=? AND dataset_code=? AND source_snapshot_sha256<>?""",
              SOURCE_ID,code,qa["original_sha256"])
            if int(cur.fetchone()[0]):
                raise ValueError("Historical source SHA mismatch")
        outcome[code]=values
    return outcome

def run_db(mode,report):
    con=connect()
    try:
        cur=con.cursor()
        if mode=="apply":
            install_schema(cur)
            register_sources(cur,report)
        else:
            check_contract(cur)
        source_checks={}
        for code in SOURCE_FILES:
            for kind in TYPES:
                source_checks[code+"_"+kind]=stage_and_compare(cur,code,kind,apply=(mode=="apply"))
                qa=report[code]
                expected=qa["original_nonzero_cells"] if kind=="nonzero" else qa["compressed_zero_runs"]
                if source_checks[code+"_"+kind]["inspected"]!=expected:
                    raise ValueError("Source emitted file has wrong original facts/runs")
        totals=verify_complete(cur,report)
        if mode=="apply":con.commit()
        else:con.rollback()
        return {
          "mode":mode,"source_id":SOURCE_ID,"snapshot_date":SOURCE_DATE,
          "staged_exact_original_rows":source_checks,
          "real_sql_source_coverage":totals,
          "all_original_numeric_cells_reconstructed":True,
          "source_missing_cells_never_filled":True,
          "all_stored_source_cell_flags_equal_original":True,
          "original_source_shas_verified":True,
          "real_sql_transaction":mode=="apply",
          "persistent_database_deployed":False
        }
    except:
        con.rollback()
        raise
    finally:
        con.close()

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    mode=p.add_mutually_exclusive_group()
    mode.add_argument("--apply",action="store_true")
    mode.add_argument("--check",action="store_true")
    p.add_argument("--evidence",type=Path)
    args=p.parse_args()
    qa=validate_raw_qa()
    print("OFFICIAL_EUROSTAT_RAW_SHA_VERIFIED",
       {code:s["original_sha256"] for code,s in qa.items()})
    if args.apply or args.check:
        result=run_db("apply" if args.apply else "check",qa)
        print("OFFICIAL_EUROSTAT_REAL_SQL",json.dumps(result))
        if args.evidence:
            args.evidence.write_text(json.dumps(result,indent=2)+"\n")
    else:
        print("Offline source SHA and normalized CSV availability passed, no SQL changes")
