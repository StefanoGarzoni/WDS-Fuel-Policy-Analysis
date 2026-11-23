#!/usr/bin/env python3
"""Source-faithful 2026-11-22 MIMIT daily snapshot normalization.

Includes EVERY published price and station registry row; official originals
are immutable. Exactly documented unescaped | delimiter artifacts around the
literal vendor token are reconstructed without inventing any source characters.
Unexpected source anomalies fail closed. Original IDs, fuel labels, timestamps,
amounts and registry metadata are all preserved.
"""
from __future__ import annotations
import argparse,collections,csv,gzip,hashlib,io,json
from decimal import Decimal,InvalidOperation,ROUND_HALF_EVEN
from pathlib import Path
from datetime import datetime
from audit_daily import audit,parse_csv,PRICE_FILE,REG_FILE
ROOT=Path(__file__).resolve().parent
OUT=ROOT/"processed"
DATE="2026-11-22"
SOURCE_ID="FUEL_MARKET__MIMIT_DAILY_PRICES"
PRICE_HASH="45bf4e59513f52e2cd2faf6e2c2f1cce9ecba7522ab6dd667a2eb4fc4f87664c"
REG_HASH="88aa720926d15ba0734ea67f5efb198c17ab2b3a250da3393b7f9ee90048514e"
VENDOR=" gestori.prezzibenzina.it"
P_COLUMNS=("source_id","source_snapshot_sha256","archive_member","snapshot_date",
   "station_id","source_fuel_label","fuel_type","price_eur_per_unit","price_unit",
   "is_self","last_communicated_at","price_anomaly","original_csv_row")
R_COLUMNS=("source_id","source_snapshot_sha256","archive_member","snapshot_date",
   "station_id","source_manager","source_brand","source_station_type","source_station_name",
   "source_address","source_municipality","source_province","source_latitude",
   "source_longitude","latitude","longitude","coordinate_anomaly","original_csv_row",
   "source_reconstruction_rule")
RECON_RULE="EXACT_VENDOR_LITERAL_PIPE_JOIN_v1"
LABELS={"Benzina":("petrol","L"),"Gasolio":("diesel","L"),
        "GPL":("lpg","L"),"Metano":("methane","KG")}

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def normalize_registry_row(row):
    """Restore exactly source-byte-preserving pipe fragments, with explicit rule."""
    if len(row)==10:return row,"source_complete"
    if not 10<len(row)<=13:
        raise ValueError(f"Original registry source width unsupported: {len(row)}")
    original="|".join(row)
    v=list(row)
    # Exact vendor website fragments split by *unescaped* ministry source delimiter.
    while len(v)>10:
        matches=[i for i,x in enumerate(v) if x==VENDOR and i>0]
        if matches:
            for idx in reversed(matches):
                if len(v)<=10:break
                v[idx-1]=v[idx-1]+"|"+v[idx]
                del v[idx]
            continue
        matches=[i for i,x in enumerate(v) if x=="|"+VENDOR and i>=1]
        if len(matches)==1 and v[matches[0]-1].strip():
            i=matches[0]
            v[i-1]=v[i-1]+"|"+v[i]
            del v[i]
            continue
        raise ValueError(f"Unresolved original registry source pipe structure: {row[:8]}")
    if len(v)!=10 or "|".join(v)!=original:
        raise ValueError("Original raw registry line reconstruction changed bytes")
    if v[3] not in ("Stradale","Autostradale","Altro"):
        raise ValueError("Recovered registry type position not trustworthy")
    if not v[0].isdigit() or len(v[7])!=2:
        raise ValueError("Recovered source station/province fields not trustworthy")
    try:
        if not (Decimal(35)<Decimal(v[8])<Decimal(49) and
                Decimal(5)<Decimal(v[9])<Decimal(21)):
            raise ValueError("Recovered coordinate fails Italian geographical plausibility")
    except InvalidOperation as exc:
        raise ValueError("Recovered source coordinate is not numeric") from exc
    return v,RECON_RULE

def fcsv(path,fields,rows):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("wb") as raw:
        with gzip.GzipFile(fileobj=raw,filename="",mtime=0,mode="wb",compresslevel=6) as z:
            with io.TextIOWrapper(z,encoding="utf-8",newline="") as f:
                writer=csv.writer(f,lineterminator="\n")
                writer.writerow(fields)
                writer.writerows(rows)

def parse_decimal_geo(text,minimum,maximum):
    try:
        value=Decimal(text)
        if not value.is_finite() or not minimum<=value<=maximum:
            raise InvalidOperation()
        rounded=value.quantize(Decimal("0.000000000000001"),rounding=ROUND_HALF_EVEN)
        return str(rounded),rounded!=value,False
    except (InvalidOperation,ValueError):
        return "",False,True

def process(output=OUT):
    profile=audit()
    if sha(PRICE_FILE)!=PRICE_HASH or sha(REG_FILE)!=REG_HASH:
        raise ValueError("Unchanged official MIMIT original 2026-11-22 SHA pins mismatch")
    if not profile["date_identical"] or profile["price_extraction_date"]!=DATE:
        raise ValueError("Original price/registry source dates inconsistent")
    psha,pdate,price_source=parse_csv(PRICE_FILE)
    rsha,rdate,registry_source=parse_csv(REG_FILE)
    price_records=[]
    registry_records=[]
    counters=collections.Counter()
    outlier=collections.Counter()
    fuel=collections.Counter()
    price_keys=set()
    station_ids=set()
    reg_ids=set()
    recovered=[]
    for index,row in enumerate(price_source,3):
        if len(row)!=5:raise ValueError(f"Malformed original price source row {index}")
        station,label,value,mode,com=row
        if not station.isdigit() or not label.strip() or mode not in ("0","1"):
            raise ValueError(f"Original price key invalid at row {index}")
        n=Decimal(value)
        if not n.is_finite() or n<0 or n>100 or n.as_tuple().exponent<-3:
            raise ValueError(f"Original price numeric incompatible with verified schema at {index}")
        comm=datetime.strptime(com,"%d/%m/%Y %H:%M:%S")
        if comm.date()>pdate:raise ValueError(f"Original last communication after extraction at {index}")
        key=(station,label,mode)
        if key in price_keys:raise ValueError(f"Duplicate original source price natural key at {index}")
        price_keys.add(key);station_ids.add(station)
        typ,unit=LABELS.get(label,("",""))
        anom=int(n<=Decimal(".01") or n>Decimal("10"))
        if anom:outlier[label]+=1
        fuel[label]+=1
        counters["price_rows"]+=1
        price_records.append((SOURCE_ID,psha,PRICE_FILE.name,DATE,station,label,typ,
                              value,unit,mode,comm.strftime("%Y-%m-%d %H:%M:%S"),anom,index))
    for index,original in enumerate(registry_source,3):
        row,rule=normalize_registry_row(original)
        station=row[0]
        if station in reg_ids:
            raise ValueError(f"Duplicate original registry station ID on same day: {station}")
        reg_ids.add(station)
        lat,lat_round,lat_invalid=parse_decimal_geo(row[8],Decimal(-90),Decimal(90))
        lon,lon_round,lon_invalid=parse_decimal_geo(row[9],Decimal(-180),Decimal(180))
        geo_anom=int(lat_invalid or lon_invalid)
        if lat_round or lon_round:counters["coordinates_rounded_for_sql_15_decimal_places"]+=1
        if geo_anom:counters["invalid_or_missing_coordinates"]+=1
        if rule!= "source_complete":
            counters["source_field_pipe_reconstructions"]+=1
            recovered.append({"source_row":index,"station_id":station,"original_source_columns":len(original),
                              "repair_rule":rule,"original_10_column_bytes_reversible":True})
        counters["registry_rows"]+=1
        registry_records.append((SOURCE_ID,rsha,REG_FILE.name,DATE,station,*row[1:],
                   lat,lon,geo_anom,index,rule))
    if station_ids-reg_ids:
        raise ValueError(f"Price stations missing same-day original registry after conservative repair: {list(station_ids-reg_ids)[:20]}")
    if len(price_records)!=92833 or len(registry_records)!=23977 or counters["source_field_pipe_reconstructions"]!=115:
        raise ValueError("Original full MIMIT date-specific source cardinality changed")
    output.mkdir(parents=True,exist_ok=True)
    fcsv(output/"mimit_daily_prices_2026-11-22.csv.gz",P_COLUMNS,price_records)
    fcsv(output/"mimit_daily_registry_2026-11-22.csv.gz",R_COLUMNS,registry_records)
    report={
        "stage":"S06 source-replay verified; SQL stages require real integration",
        "source_id":SOURCE_ID,
        "source_extraction_date":DATE,
        "original_prices_sha256":psha,"original_registry_sha256":rsha,
        "origins_user_supplied_original_urls_not_independently_reacquired_in_ci":True,
        "original_price_rows":len(price_records),
        "original_registry_rows":len(registry_records),
        "published_price_fuel_labels_count":len(fuel),
        "original_distinct_price_station_ids":len(station_ids),
        "original_distinct_registry_station_ids":len(reg_ids),
        "same_day_price_station_ids_without_registry":len(station_ids-reg_ids),
        "source_registry_pipe_reconstructions":counters["source_field_pipe_reconstructions"],
        "unrepairable_registry_source_rows":0,
        "registry_coordinates_missing_or_invalid":counters["invalid_or_missing_coordinates"],
        "source_geo_derived_sql_coordinates_rounded_to_15_decimals":counters["coordinates_rounded_for_sql_15_decimal_places"],
        "suspicious_price_rows":sum(outlier.values()),
        "other_original_fuel_names_left_unmapped":{k:v for k,v in fuel.items() if k not in LABELS},
        "original_unescaped_pipe_repair_rule":RECON_RULE,
        "original_registry_unescaped_pipe_repair_source_rows":recovered,
        "audit":profile,
        "original_source_data_mutated":False,
        "source_period_availability_rule":"Single live current 08:00 date (2026-11-22) only; historic 2015–2026 quarterly archives separately S04.",
    }
    (output/"validation_report.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--output",type=Path,default=OUT)
    args=p.parse_args()
    x=process(args.output)
    print("MIMIT_DAILY_SOURCE_NORMALIZED",json.dumps({k:v for k,v in x.items() if k not in ("audit","original_registry_unescaped_pipe_repair_source_rows","other_original_fuel_names_left_unmapped")},ensure_ascii=False))
