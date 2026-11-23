#!/usr/bin/env python3
"""Forensic, immutable-source audit of the manually acquired MIMIT live daily 08:00 CSV files.

All results come exclusively from repository raw bytes. No repairs, imputation,
third-party data or false statements about the MIMIT HTTPS connection.
"""
from __future__ import annotations
import collections,csv,hashlib,json,re
from pathlib import Path
from datetime import date,datetime
from decimal import Decimal,InvalidOperation
ROOT=Path(__file__).resolve().parent
RAW=ROOT/"raw"
PRICE_FILE=RAW/"prezzo_alle_8.csv"
REG_FILE=RAW/"anagrafica_impianti_attivi.csv"
HEADERS={
 PRICE_FILE.name:("idImpianto","descCarburante","prezzo","isSelf","dtComu"),
 REG_FILE.name:("idImpianto","Gestore","Bandiera","Tipo Impianto","Nome Impianto","Indirizzo","Comune","Provincia","Latitudine","Longitudine")
}
PREAMBLE=re.compile(r"^Estrazione del (\d{4}-\d\d-\d\d)$")
def parse_csv(path):
    data=path.read_bytes()
    if not data or data.count(b"\0") or len(data)<50000:raise ValueError(f"Incorrect original source bytes: {path}")
    sha=hashlib.sha256(data).hexdigest()
    with path.open("r",encoding="utf-8-sig",newline="") as fd:
        preamble=fd.readline().rstrip("\r\n")
        m=PREAMBLE.fullmatch(preamble)
        if not m:raise ValueError(f"Unexpected MIMIT source extraction marker: {preamble}")
        snapshot=date.fromisoformat(m.group(1))
        # Original ministry file has literal double quotes in station names but no reliable CSV escaping.
        # Never allow a stray quote to merge separate physical source records.
        reader=csv.reader(fd,delimiter="|",quoting=csv.QUOTE_NONE,strict=True)
        heading=next(reader)
        if tuple(heading)!=HEADERS[path.name]:
            raise ValueError(f"Original source headers/delimiter changed {path.name}: {heading}")
        rawrows=list(reader)
    return sha,snapshot,rawrows

def audit():
    psha,pdate,prows=parse_csv(PRICE_FILE)
    rsha,rdate,rrows=parse_csv(REG_FILE)
    p=collections.Counter()
    r=collections.Counter()
    prices_keys=set()
    registries=set()
    fuel_counts=collections.Counter()
    fuel_self_counts=collections.Counter()
    dt_future=collections.Counter()
    missing=collections.Counter()
    malformed=[]
    requires_manual=[]
    bad_rows=[]
    price_ids=set()
    reg_ids=set()
    source_price_samples=[]
    pmin=pmax=None
    commin=commax=None
    for rowi,row in enumerate(prows,3):
        p["total_record_rows"]+=1
        if len(row)!=5:
            p["incorrect_field_count"]+=1
            if len(bad_rows)<25:bad_rows.append({"file":"prices","logical_row":rowi,"columns":len(row),"raw":row[:10]})
            continue
        station,label,textprice,selfmode,com=row
        if not station.isdigit() or int(station)<=0 or not label.strip() or selfmode not in ("0","1"):
            p["invalid_key_or_mode"]+=1
            continue
        try:
            value=Decimal(textprice)
            if not value.is_finite() or value<0 or value>100 or value.as_tuple().exponent<-3:raise ValueError("Invalid magnitude or price precision")
        except (InvalidOperation,ValueError):
            p["invalid_numeric_price"]+=1
            continue
        try: dt=datetime.strptime(com,"%d/%m/%Y %H:%M:%S")
        except ValueError:
            p["invalid_communication_timestamp"]+=1
            continue
        key=(station,label,selfmode)
        if key in prices_keys:
            p["duplicate_natural_keys"]+=1
            if len(bad_rows)<25:bad_rows.append({"file":"prices","logical_row":rowi,"problem":"duplicate original station/fuel/mode","key":key})
        prices_keys.add(key)
        price_ids.add(station)
        fuel_counts[label]+=1
        fuel_self_counts[(label,selfmode)]+=1
        if dt.date()>pdate:dt_future["after_extraction_date"]+=1
        if dt.date()<date(2000,1,1):dt_future["implausibly_early"]+=1
        if value<=Decimal(".010"):p["zero_or_tiny_price"]+=1
        if value>Decimal("10"):p["above_ten_per_unit"]+=1
        if pmin is None or value<pmin:pmin=value
        if pmax is None or value>pmax:pmax=value
        if commin is None or dt<commin:commin=dt
        if commax is None or dt>commax:commax=dt
        p["validated_price_rows"]+=1
    for rowi,row in enumerate(rrows,3):
        r["total_logical_record_rows"]+=1
        if len(row)!=10:
            r["malformed_field_count"]+=1
            markers=sum(v.strip()=="gestori.prezzibenzina.it" for v in row)
            r[f"malformed_vendor_marker_count_{markers}"]+=1
            if markers==len(row)-10:r["candidate_deterministic_vendor_pipe_reconstruction"]+=1
            else:
                r["requires_individual_manual_source_review"]+=1
                requires_manual.append({"row":rowi,"fields":row})

            r[f"malformed_width_{len(row)}"]+=1
            if len(malformed)<30:
                malformed.append({"logical_row":rowi,"fields":len(row),
                                  "source_station_identifier":row[0] if row else "",
                                  "first_6_fields":row[:6],"last_4_fields":row[-4:]})
            continue
        key=row[0]
        if not key.isdigit() or int(key)<=0:
            r["invalid_station_id"]+=1
            continue
        if key in registries:r["duplicate_station_id"]+=1
        registries.add(key);reg_ids.add(key)
        if len(row[7])!=2:r["unexpected_province_code_length"]+=1
        try:
            lat=Decimal(row[8]);lon=Decimal(row[9])
            if not lat.is_finite() or not lon.is_finite():raise InvalidOperation()
        except (InvalidOperation,ValueError):
            r["missing_or_invalid_lat_long"]+=1
        else:
            if not (Decimal(35)<=lat<=Decimal("48.5") and Decimal(6)<=lon<=Decimal(20)):
                r["coordinates_outside_italy_bbox"]+=1
        for col,v in zip(HEADERS[REG_FILE.name],row):
            if not v.strip():missing[col]+=1
        r["validated_10_field_rows"]+=1
    return {
      "source_kind":"original MIMIT user-acquired CSV files; HTTPS independently inaccessible from CI",
      "source_urls":{
        "prices":"https://www.mimit.gov.it/images/exportCSV/prezzo_alle_8.csv",
        "registry":"https://www.mimit.gov.it/images/exportCSV/anagrafica_impianti_attivi.csv"},
      "price_original_sha256":psha,"registry_original_sha256":rsha,
      "price_extraction_date":pdate.isoformat(),"registry_extraction_date":rdate.isoformat(),
      "date_identical":pdate==rdate,
      "prices_counts":dict(p),"registry_counts":dict(r),
      "distinct_price_station_ids":len(price_ids),
      "distinct_valid_registry_station_ids":len(reg_ids),
      "price_station_ids_missing_valid_registry":len(price_ids-reg_ids),
      "price_value_min":str(pmin),"price_value_max":str(pmax),
      "communication_first":commin.isoformat() if commin else None,
      "communication_last":commax.isoformat() if commax else None,
      "communication_anomalies":dict(dt_future),
      "original_fuel_labels":dict(sorted(fuel_counts.items())),
      "original_fuel_service_count":[{"fuel":k[0],"self":k[1],"count":v} for k,v in sorted(fuel_self_counts.items())],
      "registry_blank_fields":dict(sorted(missing.items())),
      "malformed_registry_source_samples":malformed,
      "unresolved_original_rows":requires_manual,
      "bad_price_source_samples":bad_rows,
      "inference_warning":"Source extraction date represents published 08:00 observation date, not price communication time or download time; source cross-check via independent HTTPS not achieved."
    }

if __name__=="__main__":
    result=audit()
    print("FULL_SOURCE_FORENSIC_QA",json.dumps({k:v for k,v in result.items() if k not in ("original_fuel_service_count","malformed_registry_source_samples","bad_price_source_samples")},ensure_ascii=False))
    print("MALFORMED_REGISTRY_EXAMPLES",json.dumps(result["malformed_registry_source_samples"][:8],ensure_ascii=False))
    print("UNRESOLVED_SOURCE_ROWS",json.dumps(result["unresolved_original_rows"][:5],ensure_ascii=False))
    print("PRICE_ANOMALY_EXAMPLES",json.dumps(result["bad_price_source_samples"][:8],ensure_ascii=False))
    path=ROOT/"processed"/"source_audit.json"
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
