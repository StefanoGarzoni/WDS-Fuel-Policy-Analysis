#!/usr/bin/env python3
"""S08 exact-date original MIMIT historical price-to-registry SQL Server proof.

Independent first-party original quarter price + registry TAR pair, both SHA-pinned.
All standard petrol/diesel source price facts from a selected real daily CSV
are inserted, not synthetic fixtures. Original historical registry metadata
comes ONLY from the exact same source day, never a later station snapshot.
"""
from __future__ import annotations
import argparse,csv,gzip,hashlib,json
from datetime import date,datetime
from decimal import Decimal,InvalidOperation
from pathlib import Path
from profile_joint_2019q1 import csv_members,PRICE_HEADER
from normalize_registry_quarter import COLS,SOURCE_ID as REG_SOURCE
from load_registry_sqlserver import connect,setup,normalize_sql_row,insert_rows,ROOT,SCHEMA
P_SOURCE="FUEL_MARKET__MIMIT_STATION_PRICES"
P_COLUMNS=("source_id","source_snapshot_sha256","archive_member","snapshot_date","station_id",
  "source_fuel_label","fuel_type","price_eur_per_unit","price_unit","is_self",
  "last_communicated_at","price_anomaly")
def sha(path):
    with path.open("rb") as fd:return hashlib.file_digest(fd,"sha256").hexdigest()

def source_registry_day(path,qa,day):
    if sha(path)!=qa["normalized_csv_sha256"]:raise ValueError("S06 registry source CSV changed")
    result={}
    with gzip.open(path,"rt",encoding="utf-8",newline="") as fd:
        reader=csv.reader(fd)
        if tuple(next(reader))!=COLS:raise ValueError("S06 registry columns changed")
        for row in reader:
            if row[3]!=day:continue
            sql=normalize_sql_row(row)
            if sql[4] in result:raise ValueError("Duplicate historical registry station-day")
            result[sql[4]]=sql
    if not result:raise ValueError("No original station-day records for "+day)
    return result

def source_price_day(archive,pin,day):
    if sha(archive)!=pin:raise ValueError("Price original TAR SHA not verified")
    chosen=None;records={}
    for observed,member,rows,meta,entry in csv_members(archive,PRICE_HEADER):
        if observed.isoformat()!=day or rows is None:continue
        if chosen is not None:
            if chosen!=entry["csv_sha256"]:
                raise ValueError("Conflicting original daily price TAR duplicates on "+day)
            continue
        chosen=entry["csv_sha256"]
        for row in rows:
            if not row:continue
            if len(row)!=5:raise ValueError("Malformed original price line in requested real day")
            station,label,amount,selfmode,last=row
            fuel={"benzina":"petrol","gasolio":"diesel"}.get(label.casefold())
            if fuel is None:continue
            if not station.isdigit() or selfmode not in ("0","1"):
                raise ValueError("Invalid original standard-fuel station/mode")
            try:
                price=Decimal(amount)
                if not price.is_finite() or price<0 or price.as_tuple().exponent<-3:
                    raise ValueError("Invalid unmodified source fuel price")
            except InvalidOperation as e:raise ValueError("Invalid original numeric fuel price") from e
            notified=datetime.strptime(last,"%d/%m/%Y %H:%M:%S") if last else None
            key=(int(station),label,int(selfmode))
            if key in records:raise ValueError("Duplicate original price fact key")
            records[key]=(P_SOURCE,pin,member,date.fromisoformat(day),int(station),label,
                fuel,price,"L",int(selfmode),notified,int(price<=Decimal("0.010")))
    if chosen is None or not records:raise ValueError("No real original price member for "+day)
    return records,chosen

def run(registry_csv,registry_qa,price_archive,price_manifest,registry_manifest,day,evidence):
    qa=json.loads(registry_qa.read_text())
    original_registry=source_registry_day(registry_csv,qa,day)
    price_rows,source_day_sha=source_price_day(price_archive,price_manifest["sha256"],day)
    expected=len(price_rows)
    matched=sum(int(x[0] in original_registry) for x in price_rows)
    con=connect()
    try:
        cur=con.cursor()
        setup(cur,registry_manifest["sha256"],registry_manifest["github_url"])
        cur.execute((SCHEMA/"007_station_fuel_prices.sql").read_text())
        cur.execute("SELECT category,dataset_slug FROM wds.data_sources WHERE source_id=?",P_SOURCE)
        identity=cur.fetchone()
        if identity is None:
            cur.execute("""INSERT INTO wds.data_sources(source_id,category,dataset_slug,official_url)
                VALUES (?,'fuel-market','mimit-station-prices',
                'https://www.mimit.gov.it/it/open-data/elenco-dataset/carburanti-archivio-prezzi')""",P_SOURCE)
        elif tuple(identity)!=("fuel-market","mimit-station-prices"):
            raise ValueError("Wrong historical original price source ID")
        cur.execute("SELECT raw_file_path FROM wds.source_snapshots WHERE source_id=? AND snapshot_sha256=?",
                    P_SOURCE,price_manifest["sha256"])
        existing=cur.fetchone()
        if existing is None:
            cur.execute("INSERT INTO wds.source_snapshots(source_id,snapshot_sha256,raw_file_path) VALUES (?,?,?)",
                        P_SOURCE,price_manifest["sha256"],price_manifest["github_url"])
        elif existing[0]!=price_manifest["github_url"]:
            raise ValueError("Price original sha URI mismatch")
        ids=[(x,) for x in sorted(original_registry)]
        insert_rows(cur,"INSERT INTO wds.stations(station_id) VALUES (?)",ids)
        columns=COLS[:17]
        sql="INSERT INTO wds.station_registry_snapshots("+",".join(columns)+") VALUES ("+",".join("?" for _ in columns)+")"
        insert_rows(cur,sql,list(original_registry.values()))
        psql="INSERT INTO wds.station_fuel_prices("+",".join(P_COLUMNS)+") VALUES ("+",".join("?" for _ in P_COLUMNS)+")"
        insert_rows(cur,psql,list(price_rows.values()))
        con.commit()
        cur.execute((SCHEMA/"009_station_price_registry_view.sql").read_text())
        con.commit()
        cur.execute("""SELECT COUNT(*),COALESCE(SUM(CAST(has_same_day_registry AS INT)),0),
             COALESCE(SUM(CASE WHEN has_same_day_registry=0 THEN 1 ELSE 0 END),0)
             FROM wds.v_station_prices_with_registry WHERE snapshot_date=? AND price_source_id=?""",
             day,P_SOURCE)
        sql_count,sql_matched,sql_unmatched=map(int,cur.fetchone())
        if (sql_count,sql_matched,sql_unmatched)!=(expected,matched,expected-matched):
            raise ValueError("Original same-day station SQL view count/matches disagree")
        cur.execute("""SELECT station_id,source_fuel_label,is_self,price_eur_per_unit,
               has_same_day_registry,source_province,registry_source_id,source_brand,
               registry_archive_sha256 FROM wds.v_station_prices_with_registry
               WHERE snapshot_date=? AND price_source_id=?""",day,P_SOURCE)
        seen=set()
        for p in cur:
            station,label,selfmode,price,match,province,r_source,brand,r_hash=p
            key=(int(station),label,int(selfmode))
            if key in seen:raise ValueError("SQL duplicate original price view key")
            seen.add(key)
            realprice=price_rows.get(key)
            if realprice is None or Decimal(price)!=realprice[7]:
                raise ValueError("SQL view lost original fuel price provenance")
            original=original_registry.get(int(station))
            if original is None:
                if match or province is not None or r_source is not None or brand is not None or r_hash is not None:
                    raise ValueError("Future/imputed station metadata leaked into missing source day")
            else:
                if (not match or province!=original[11] or r_source!=REG_SOURCE or
                    brand!=original[6] or r_hash!=registry_manifest["sha256"]):
                    raise ValueError("Wrong same-day original registry source attributes")
        if len(seen)!=expected:raise ValueError("Original source price keys missing from real SQL view")
        result={"stage":"S08 real-original SQL cross-source join verified for sampled genuine price day",
                "day":day,"original_price_archive":price_manifest["name"],
                "original_registry_archive":registry_manifest["name"],
                "price_archive_sha256":price_manifest["sha256"],
                "registry_archive_sha256":registry_manifest["sha256"],
                "original_price_daily_member_sha256":source_day_sha,
                "real_source_standard_fuel_price_rows_exactly_checked":expected,
                "real_sql_same_day_registry_price_matches":matched,
                "real_sql_unmatched_source_price_rows_preserved":expected-matched,
                "sql_joins_only_to_original_same_day_station_snapshots":True,
                "sql_has_no_future_date_station_metadata_imputation":True,
                "all_joined_original_fields_exactly_compared":True,
                "dataset_full_history_s09_not_implied_by_single_day":True}
        evidence.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
        print("MIMIT_S08_REAL_ORIGINAL_PRICE_REGISTRY_JOIN",json.dumps(result))
        return result
    finally:con.rollback();con.close()

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--registry-csv",type=Path,required=True)
    ap.add_argument("--registry-qa",type=Path,required=True)
    ap.add_argument("--price-tar",type=Path,required=True)
    ap.add_argument("--manifest",type=Path,required=True)
    ap.add_argument("--year",type=int,required=True)
    ap.add_argument("--quarter",type=int,required=True)
    ap.add_argument("--day",required=True)
    ap.add_argument("--evidence",type=Path,required=True)
    a=ap.parse_args()
    m=json.loads(a.manifest.read_text())
    def source(kind):
        values=[x for x in m["assets"] if x["year"]==a.year and x["quarter"]==a.quarter and x["kind"]==kind]
        if len(values)!=1:raise ValueError("Missing exact original SHA-pinned source "+kind)
        return values[0]
    run(a.registry_csv,a.registry_qa,a.price_tar,source("prezzi"),source("anagrafica"),a.day,a.evidence)
