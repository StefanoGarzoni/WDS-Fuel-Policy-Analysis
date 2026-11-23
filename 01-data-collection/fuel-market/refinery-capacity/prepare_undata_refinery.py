#!/usr/bin/env python3
"""Original UNdata/UNSD refinery capacity source (EDATA CR/trID 131).

S03–S06, all 4,045 original country/area×year rows (1990–2024) with
source-provided unit/quantity, distinct duplicate footnote columns, and
footnote glossary. Does not invent a country code, refinery site count, 2025
data, or data before 1990. Do not conflate capacity with actual throughput.
Original UNdata ZIP bytes remain untouched. Replaying is deterministic.
"""
from __future__ import annotations
import argparse,collections,csv,gzip,hashlib,io,json,zipfile
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_EVEN
from pathlib import Path

HERE=Path(__file__).resolve().parent
ORIGINAL=HERE/"raw"/"undata_refinery_capacity_2026-11-23.zip"
MANIFEST=HERE/"raw"/"undata_refinery_capacity_2026-11-23_manifest.json"
OUT=HERE/"processed"
SOURCE_ID="FUEL_MARKET__REFINERY_CAPACITY"
HEADER=("Country or Area","Commodity - Transaction","Year","Unit","Quantity","Quantity Footnotes","Quantity Footnotes")
MEASURE="Crude petroleum - refinery capacity"
UNIT="Metric tons,  thousand"
FIELDS=("source_id","source_snapshot_sha256","original_member_sha256",
  "original_csv_member","original_csv_row","country_or_area_original","original_transaction",
  "year","unit_original","quantity_original_text","capacity_thousand_metric_tonnes_derived",
  "derived_decimal_rounded","quantity_footnote_1","quantity_footnote_2","estimated_source_flag")
PRECISION=Decimal("0.000000000001")

def sha_bytes(data:bytes)->str:
    return hashlib.sha256(data).hexdigest()

def gz_csv(path,rows):
    path.parent.mkdir(exist_ok=True,parents=True)
    with path.open("wb") as dest:
        with gzip.GzipFile(filename="",mtime=0,fileobj=dest,mode="wb",compresslevel=6) as zipped:
            with io.TextIOWrapper(zipped,encoding="utf-8",newline="") as f:
                writer=csv.writer(f,lineterminator="\n")
                writer.writerow(FIELDS)
                writer.writerows(rows)

def normalized(out=OUT):
    manifest=json.loads(MANIFEST.read_text(encoding="utf-8"))
    raw=ORIGINAL.read_bytes()
    zip_sha=sha_bytes(raw)
    if zip_sha!=manifest["raw_zip_sha256"]:
        raise ValueError("Original UNdata ZIP fingerprint differs: immutable 2026-11-23 source was changed")
    if manifest["source_id"]!=SOURCE_ID or manifest["original_observation_rows"]!=4045:
        raise ValueError("Source attribution/count do not match official frozen source manifest")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        inf=z.infolist()
        if len(inf)!=1 or inf[0].filename!=manifest["original_csv_member_name"]:
            raise ValueError("Original UNdata ZIP member unexpectedly differs")
        member=z.read(inf[0])
    if sha_bytes(member)!=manifest["original_csv_member_sha256"]:
        raise ValueError("Official source CSV bytes not consistent with original manifest")
    lines=list(csv.reader(io.StringIO(member.decode("utf-8-sig"))))
    if tuple(lines[0])!=HEADER:
        raise ValueError(f"Official UNdata EDATA source columns unexpectedly changed: {lines[0]}")
    facts=[]
    suffix=[]
    seen=set()
    count=collections.Counter()
    per_year=collections.Counter()
    per_area=collections.Counter()
    flag_one=collections.Counter()
    flag_two=collections.Counter()
    quantity_shapes=collections.Counter()
    invalid=[]
    max_value=None
    min_value=None
    for rownumber,row in enumerate(lines[1:],2):
        if len(row)!=7:
            suffix.append({"original_csv_row":rownumber,"source_cells":row})
            if len(row) not in (0,2):
                raise ValueError(f"Unexpected raw source row width at {rownumber}: {row}")
            continue
        area,measure,year_str,unit,quantity,footnote1,footnote2=row
        if measure!=MEASURE or unit!=UNIT:
            raise ValueError(f"Official UNSD variable or source unit changed at {rownumber}: {row}")
        if not area.strip() or not year_str.isdigit():
            raise ValueError(f"Missing original UN area/year at {rownumber}")
        year=int(year_str)
        if year<1990 or year>2024:
            raise ValueError(f"UNdata original source year outside verified provider window: {year}")
        key=(area,year)
        if key in seen:
            raise ValueError(f"Duplicate published area/year key {key}")
        seen.add(key)
        try:
            val=Decimal(quantity)
            if not val.is_finite():
                raise InvalidOperation()
        except (InvalidOperation,ValueError):
            count["original_non_numeric_quantities"]+=1
            quantity_shapes[quantity]+=1
            derived=""
            rounded=0
            if len(invalid)<30:invalid.append({"row":rownumber,"country_or_area":area,"year":year,"original":quantity})
        else:
            count["source_numeric_observations"]+=1
            if val==0:count["source_explicit_numeric_zeros"]+=1
            if val<0:count["source_original_negative_quantities"]+=1
            max_value=val if max_value is None or val>max_value else max_value
            min_value=val if min_value is None or val<min_value else min_value
            converted=val.quantize(PRECISION,rounding=ROUND_HALF_EVEN)
            rounded=int(val!=converted)
            if rounded:count["numeric_derived_rounded"]+=1
            derived=format(converted,"f")
        if footnote1=="1" or footnote2=="1":
            count["source_estimated_observations"]+=1
        flag_one[footnote1]+=1;flag_two[footnote2]+=1
        count["source_observations"]+=1
        per_year[year]+=1
        per_area[area]+=1
        facts.append((SOURCE_ID,zip_sha,manifest["original_csv_member_sha256"],
          manifest["original_csv_member_name"],rownumber,area,measure,year_str,unit,
          quantity,derived,rounded,footnote1,footnote2,int("1" in (footnote1,footnote2))))
    if len(facts)!=4045 or len(per_year)!=35:
        raise ValueError("Incomplete original UNdata full history; changed country-year source cardinality")
    if min(per_year)!=1990 or max(per_year)!=2024 or per_year[2024]!=27:
        raise ValueError("Provider source years or latest-year partial country coverage changed")
    if suffix!=[
         {"original_csv_row":4047,"source_cells":[]},
         {"original_csv_row":4048,"source_cells":["fnSeqID","Footnote"]},
         {"original_csv_row":4049,"source_cells":["1","Estimate"]}
       ]:
        raise ValueError(f"Original UNdata source footnote legend/metadata changed: {suffix}")
    if manifest["original_observation_rows"]!=len(facts):
        raise ValueError("Original UN first-party capture manifest cardinality mismatch")
    out.mkdir(parents=True,exist_ok=True)
    gz_csv(out/"undata_refinery_capacity_1990_2024_all.csv.gz",facts)
    report={
      "source_id":SOURCE_ID,"original_publisher":"United Nations Statistics Division (UNdata EDATA)",
      "primary_source_query":manifest["original_query_url"],
      "original_raw_zip_sha256":zip_sha,
      "original_member_sha256":manifest["original_csv_member_sha256"],
      "original_member_filename":manifest["original_csv_member_name"],
      "source_snapshot_retrieved_utc":manifest["retrieved_utc"],
      "original_variable":MEASURE,
      "original_unit":UNIT,
      "original_temporal_frequency":"annual",
      "source_start_year":min(per_year),
      "source_latest_year":max(per_year),
      "source_latest_year_partial":True,
      "original_country_area_names":len(per_area),
      "source_row_counts":dict(sorted(count.items())),
      "original_quantity_min_text":str(min_value),
      "original_quantity_max_text":str(max_value),
      "original_year_counts":[{"year":y,"observations":v} for y,v in sorted(per_year.items())],
      "original_country_or_area_counts":dict(sorted(per_area.items())),
      "footnote_first_column_original_values":dict(sorted(flag_one.items())),
      "footnote_second_column_original_values":dict(sorted(flag_two.items())),
      "original_footer":suffix,
      "original_non_numeric_examples":invalid,
      "no_pre_1990_years_in_UNdata_EDATA_export":True,
      "source_is_not_refinery_site_locations_or_biorefinery_counts":True,
      "legacy_concawe_extracted_text_not_verified_or_used":True,
      "unrelated_EV_charging_workbook_not_used":True,
      "source_original_zip_mutated":False,
      "certification":"S06 complete; SQL integration required for S09"
    }
    (out/"source_quality.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,default=OUT)
    args=p.parse_args()
    qa=normalized(args.output)
    print("UNSD_REFINERY_FULL_SOURCE_QA",json.dumps({k:v for k,v in qa.items() if k not in ("original_year_counts","original_country_or_area_counts","original_footer")},ensure_ascii=False),flush=True)
