#!/usr/bin/env python3
"""UNSD original refinery capacity full-source SQL Server loader / S09 audit.

Default: offline, source-immutable reproducibility validation. --apply
transactionally inserts all 4,045 original country/area × year facts; --check
reads back each original field. Historical Concawe TXT, EV XLSX and
dbo.Refineries legacy loader are NOT used. No permanent DB implied.
"""
from __future__ import annotations
import argparse,csv,gzip,json,os,tempfile
from decimal import Decimal
from pathlib import Path
from prepare_undata_refinery import (
    HERE,ORIGINAL,MANIFEST,OUT,SOURCE_ID,FIELDS,normalized,sha_bytes
)
REPO=HERE.parents[2]
SCHEMA=REPO/"01-data-collection/database/schema"
TABLE="wds.refinery_capacity"
DURL="https://data.un.org/legacy/Data.aspx?d=EDATA&f=cmID%3ACR%3BtrID%3A131"

def replay_original():
    man=json.loads(MANIFEST.read_text(encoding="utf-8"))
    digest=sha_bytes(ORIGINAL.read_bytes())
    if digest!=man["raw_zip_sha256"]:
        raise ValueError("Original UNdata refinery 2026-11-23 SHA mismatch")
    with tempfile.TemporaryDirectory(prefix="wds_original_un_") as tmp:
        check=normalized(Path(tmp))
        for fn in ("source_quality.json","undata_refinery_capacity_1990_2024_all.csv.gz"):
            if (Path(tmp)/fn).read_bytes()!=(OUT/fn).read_bytes():
                raise ValueError(f"Original UNdata raw-to-processed replay not byte-identical: {fn}")
    if check["source_row_counts"]["source_observations"]!=4045:
        raise ValueError("UNdata source incomplete")
    return man,check

def source_facts():
    with gzip.open(OUT/"undata_refinery_capacity_1990_2024_all.csv.gz","rt",encoding="utf-8",newline="") as fd:
        d=csv.DictReader(fd)
        if tuple(d.fieldnames or ())!=FIELDS:
            raise ValueError("Wrong original UNSD normalized column contract")
        rows=[]
        for x in d:
            if any(v is None for v in x.values()):
                raise ValueError("Truncated original UNSD source row")
            if x["source_id"]!=SOURCE_ID:
                raise ValueError("Unexpected original source ID")
            item=tuple(
                int(x[k]) if k in ("original_csv_row","year","derived_decimal_rounded","estimated_source_flag")
                else Decimal(x[k]) if k=="capacity_thousand_metric_tonnes_derived"
                else x[k]
                for k in FIELDS
            )
            rows.append(item)
    if len(rows)!=4045:raise ValueError("Original UNdata complete source fact count changed")
    if len({(a[5],a[7]) for a in rows})!=4045:
        raise ValueError("Duplicated original UN area/year natural key")
    return rows

def connect():
    import pyodbc
    needed=("WDS_DB_SERVER","WDS_DB_NAME","WDS_DB_USER","WDS_DB_PASSWORD")
    if any(not os.environ.get(k) for k in needed):
        raise RuntimeError("Missing authorized SQL Server WDS_DB_* credentials")
    if os.environ["WDS_DB_NAME"].lower() in ("master","tempdb","model","msdb"):
        raise ValueError("No SQL writes to system databases")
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

def install(cur):
    for name in ("001_provenance.sql","022_undata_refinery_capacity.sql","023_undata_refinery_capacity_view.sql"):
        cur.execute((SCHEMA/name).read_text(encoding="utf-8"))

def register_source(cur,man):
    cur.execute("SELECT category,dataset_slug,official_url FROM wds.data_sources WHERE source_id=?",SOURCE_ID)
    old=cur.fetchone()
    if old is None:
        cur.execute("""INSERT INTO wds.data_sources
           (source_id,category,dataset_slug,official_url)
           VALUES (?,'fuel-market','refinery-capacity',?)""",SOURCE_ID,DURL)
    elif tuple(old)!=("fuel-market","refinery-capacity",DURL):
        raise ValueError("UNSD original source ID conflicts with other source")
    relative=ORIGINAL.relative_to(REPO).as_posix()
    cur.execute("""SELECT raw_file_path FROM wds.source_snapshots
       WHERE source_id=? AND snapshot_sha256=?""",SOURCE_ID,man["raw_zip_sha256"])
    present=cur.fetchone()
    if present is None:
        cur.execute("""INSERT INTO wds.source_snapshots
           (source_id,snapshot_sha256,raw_file_path,retrieved_at,published_at)
           VALUES (?,?,?,NULL,NULL)""",SOURCE_ID,man["raw_zip_sha256"],relative)
    elif present[0]!=relative:
        raise ValueError("Existing original UNdata source SHA refers to a different archive")

def actual(cur):
    cur.execute("SELECT "+",".join("["+f+"]" for f in FIELDS)+f" FROM {TABLE} WHERE source_id=?",SOURCE_ID)
    return [tuple(x) for x in cur.fetchall()]

def compare(rows,original):
    if len(rows)!=len(original):
        raise ValueError(f"Refinery source count mismatch SQL={len(rows)} original={len(original)}")
    dic={}
    for row in rows:
        key=(row[0],row[5],row[7])
        if key in dic:raise ValueError("Duplicate SQL source key "+str(key))
        dic[key]=row
    for item in original:
        key=(item[0],item[5],item[7])
        r=dic.get(key)
        if r is None:raise ValueError("Original source country/year missing from SQL "+str(key))
        if r!=item:
            for index,(a,b) in enumerate(zip(r,item)):
                if a!=b:
                    raise ValueError(f"UNSD original source SQL value corruption {key} column={FIELDS[index]} stored={a!r} published={b!r}")

def verify(cur,original,man,qa):
    cur.execute("SELECT OBJECT_ID(?,'U')",TABLE)
    if cur.fetchone()[0] is None:raise ValueError("Canonical UN refinery table absent")
    cur.execute("SELECT OBJECT_ID('wds.v_refinery_capacity_observed','V')")
    if cur.fetchone()[0] is None:raise ValueError("Original-country observed-year capacity view absent")
    values=actual(cur)
    compare(values,original)
    cur.execute("""SELECT COUNT(*),COUNT(DISTINCT country_or_area_original),
       SUM(CASE WHEN estimated_source_flag=1 THEN 1 ELSE 0 END),
       SUM(CASE WHEN capacity_thousand_metric_tonnes_derived=0 THEN 1 ELSE 0 END),
       SUM(CASE WHEN [year]=2024 THEN 1 ELSE 0 END)
       FROM wds.refinery_capacity WHERE source_id=?""",SOURCE_ID)
    count,countries,estimates,zeros,latest=map(int,cur.fetchone())
    if (count,countries,estimates,zeros,latest)!=(4045,146,685,10,27):
        raise ValueError(f"Original UNSD SQL census discrepancy: {(count,countries,estimates,zeros,latest)}")
    cur.execute("""SELECT COUNT(*),SUM(CASE WHEN annual_capacity_change_thousand_tonnes IS NOT NULL THEN 1 ELSE 0 END)
        FROM wds.v_refinery_capacity_observed""")
    view_count,view_yoy=cur.fetchone()
    if view_count!=4045:raise ValueError("UN original view does not preserve all published years")
    cur.execute("""SELECT COUNT(*) FROM wds.refinery_capacity r
        LEFT JOIN wds.source_snapshots s
          ON r.source_id=s.source_id AND r.source_snapshot_sha256=s.snapshot_sha256
        WHERE r.source_id=? AND s.source_id IS NULL""",SOURCE_ID)
    if cur.fetchone()[0]:raise ValueError("Orphan original UNdata source reference in SQL")
    return {
        "source_id":SOURCE_ID,"original_zip_sha256":man["raw_zip_sha256"],
        "original_member_sha256":man["original_csv_member_sha256"],
        "source_latest_year":2024,"source_latest_year_partial":True,
        "sql_exact_original_rows":count,"sql_original_countries_or_areas":countries,
        "sql_source_estimate_footnote_rows":estimates,
        "sql_original_explicit_numeric_zero_rows":zeros,
        "sql_source_2024_rows":latest,
        "view_all_original_rows":int(view_count),
        "view_consecutive_year_changes":int(view_yoy or 0),
        "all_original_source_values_and_footnotes_exactly_equal_sql":True,
        "old_concawe_unknown_provenance_data_used":False,
        "old_unrelated_EV_charging_xlsx_used":False,
        "sql_server_environment":"ephemeral SQL Server 2022 GitHub Actions (not deployed)"}

def apply(cur,original,man,qa):
    install(cur)
    register_source(cur,man)
    old=actual(cur)
    if old:
        compare(old,original)
        inserted=0
    else:
        query=f"INSERT INTO {TABLE} ({','.join('['+c+']' for c in FIELDS)}) VALUES ({','.join(['?']*len(FIELDS))})"
        cur.fast_executemany=True
        try:
            for i in range(0,len(original),1000):
                cur.executemany(query,original[i:i+1000])
        finally:cur.fast_executemany=False
        inserted=len(original)
    result=verify(cur,original,man,qa)
    result["inserted_source_rows"]=inserted
    return result

def run(mode,original,man,qa):
    db=connect()
    try:
        cur=db.cursor()
        if mode=="apply":result=apply(cur,original,man,qa)
        else:result=verify(cur,original,man,qa)
        if mode=="apply":db.commit()
        else:db.rollback()
        return result
    except:
        db.rollback()
        raise
    finally:db.close()

if __name__=="__main__":
    p=argparse.ArgumentParser()
    choices=p.add_mutually_exclusive_group()
    choices.add_argument("--apply",action="store_true")
    choices.add_argument("--check",action="store_true")
    p.add_argument("--evidence",type=Path)
    args=p.parse_args()
    man,qa=replay_original()
    original=source_facts()
    if any(x[1]!=man["raw_zip_sha256"] or x[2]!=man["original_csv_member_sha256"] for x in original):
        raise ValueError("Original UNdata ZIP/member fingerprints differ from row-by-row normalized data")
    print("UNSD_UNDATA_ORIGINAL_FULL_SOURCE_REPLAY",len(original),qa["source_row_counts"],flush=True)
    if args.apply or args.check:
        result=run("apply" if args.apply else "check",original,man,qa)
        print("UNSD_REFINERY_REAL_SQL",json.dumps(result),flush=True)
        if args.evidence:
            args.evidence.write_text(json.dumps(result,indent=2)+"\n")
    else:print("Offline read-only original source SHA and byte-for-byte replay succeeded")
