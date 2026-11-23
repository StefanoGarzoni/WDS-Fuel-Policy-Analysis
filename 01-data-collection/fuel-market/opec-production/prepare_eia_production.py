#!/usr/bin/env python3
"""Extract and preserve all EIA International crude+lease-condensate production.

Primary source: unmodified EIA International Energy Statistics INTL.zip bulk
(original official ZIP, not OPEC-published crude-only data). Covers every
available EIA geo/aggregate and monthly+annual date of this exact series
(261 each frequency). EIA OPEC aggregate is used as provider-defined; never
sum modern membership countries backwards in time.
"""
from __future__ import annotations
import argparse,collections,csv,gzip,hashlib,io,json,re,zipfile
from pathlib import Path
from decimal import Decimal, InvalidOperation, ROUND_HALF_EVEN
from datetime import date

HERE=Path(__file__).resolve().parent
RAW=HERE/"raw"
OUT=HERE/"processed"
ORIGINAL_NAME="eia_intl_2026-11-23.zip"
ORIGINAL_SHA="2a79be689b8d93787745b129630b1a5a97365ecb4528381d02da490264628857"
SOURCE_URL="https://www.eia.gov/opendata/bulk/INTL.zip"
SOURCE_ID="FUEL_MARKET__OPEC_PRODUCTION"
NUMERIC_PRECISION=Decimal("0.000000000000000001")
SERIES_RE=re.compile(r"^INTL\.57-1-([A-Z0-9]+)-TBPD\.([AM])$")
S_COLUMNS=("source_id","source_snapshot_sha256","original_series_id","frequency",
  "geo_code","original_geography_expression","original_series_name","original_unit","source_series_start",
  "source_series_end","source_last_updated","original_jsonl_line")
F_COLUMNS=("source_id","source_snapshot_sha256","original_series_id","frequency",
  "geo_code","period_start","original_source_period","original_value_text",
  "source_is_numeric","quantity_thousand_bpd_derived","numeric_derivation_rounded",
  "original_jsonl_line","original_series_cell_index")

def digest(path):
    d=hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""):d.update(block)
    return d.hexdigest()

def gzwrite(path,columns,records):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("wb") as target:
        with gzip.GzipFile(filename="",fileobj=target,mtime=0,mode="wb",compresslevel=6) as z:
            with io.TextIOWrapper(z,encoding="utf-8",newline="") as w:
                writer=csv.writer(w,lineterminator="\n")
                writer.writerow(columns)
                writer.writerows(records)

def parse_source_zip(source:Path,expected_sha:str|None=ORIGINAL_SHA):
    if not source.exists():raise ValueError("Original source ZIP missing")
    source_sha=digest(source)
    if expected_sha and source_sha!=expected_sha:
        raise ValueError(f"Official EIA historical source changed: expected {expected_sha}, got {source_sha}. Never replace certified original silently.")
    with zipfile.ZipFile(source) as z:
        if z.namelist()!=["INTL.txt"]:
            raise ValueError("Unexpected official EIA International bulk ZIP manifest")
        with z.open("INTL.txt") as fd:
            for line_num,line in enumerate(fd,1):
                raw=json.loads(line,parse_float=Decimal)
                match=SERIES_RE.fullmatch(raw.get("series_id",""))
                if match:
                    yield source_sha,line_num,match.groups(),raw

def _time(period,freq):
    if freq=="M":
        if not re.fullmatch(r"\d{6}",period):raise ValueError("Bad original monthly period")
        y,m=int(period[:4]),int(period[4:])
        return date(y,m,1)
    if not re.fullmatch(r"\d{4}",period):raise ValueError("Bad original annual period")
    return date(int(period),1,1)

def process(raw=RAW,out=OUT,expected_sha=ORIGINAL_SHA,strict=True):
    archive=raw/ORIGINAL_NAME
    series_records=[]
    observation_records=[]
    seen_series=set()
    qa=collections.Counter()
    min_by_freq={}
    max_by_freq={}
    geo_by_freq=collections.defaultdict(set)
    numeric_flags=collections.Counter()
    year_numeric=collections.Counter()
    raw_status=collections.Counter()
    examples=[]
    bad_negative=[]
    source_fingerprint=None
    for sha,line_no,(geo,freq),item in parse_source_zip(archive,expected_sha):
        source_fingerprint=sha
        sid=item["series_id"]
        if sid in seen_series:raise ValueError("Duplicated EIA source series ID")
        seen_series.add(sid)
        if item["f"]!=freq or not isinstance(item["geography"],str) or not item["geography"] or item["units"]!="thousand barrels per day":
            raise ValueError(f"Original EIA series metadata changed at {sid}: f={item.get('f')!r}, geography={item.get('geography')!r}, units={item.get('units')!r}, parsed_geo={geo!r}")
        if "Crude oil including lease condensate production" not in item["name"]:
            raise ValueError(f"Source product definition changed at {sid}")
        if item["source"]!="EIA, U.S. Energy Information Administration":
            raise ValueError("Source publisher doesn't match first-party EIA")
        source_last_updated=item.get("last_updated","")
        first=item.get("start","")
        last=item.get("end","")
        if first not in [d[0] for d in item["data"]] or last not in [d[0] for d in item["data"]]:
            raise ValueError(f"Original source period boundaries differ {sid}")
        series_records.append((SOURCE_ID,sha,sid,freq,geo,item["geography"],item["name"],
            item["units"],first,last,source_last_updated,line_no))
        geo_by_freq[freq].add(geo)
        observed_periods=set()
        for index,(original_period,val) in enumerate(item["data"],1):
            if original_period in observed_periods:raise ValueError(f"Duplicate source observation {sid}/{original_period}")
            observed_periods.add(original_period)
            when=_time(original_period,freq)
            if when<date(1970,1,1) or when>date(2026,11,23):
                raise ValueError("Observation date outside project acquisition horizon")
            min_by_freq[freq]=min(min_by_freq.get(freq,when),when)
            max_by_freq[freq]=max(max_by_freq.get(freq,when),when)
            numeric=isinstance(val,(int,Decimal)) and not isinstance(val,bool)
            if numeric:
                decimal=Decimal(val)
                if not decimal.is_finite():raise ValueError("Nonfinite original EIA source fact")
                text=str(decimal)
                if decimal<0:
                    qa["negative_numeric"]+=1
                    if len(bad_negative)<20:bad_negative.append({"series":sid,"period":original_period,"original":text})
                if decimal==0:qa["zero_numeric"]+=1
                qa["numeric_values"]+=1
                year_numeric[(freq,original_period[:4])]+=1
                rounded=decimal.quantize(NUMERIC_PRECISION,rounding=ROUND_HALF_EVEN)
                lossy=int(rounded!=decimal)
                if lossy:qa["numeric_derived_rounded"]+=1
                derived=format(rounded,"f")
                raw_status["numeric"]+=1
            else:
                if not isinstance(val,str):raise ValueError(f"Non-numeric original EIA value not a string: {sid}:{val!r}")
                text=val
                numeric=False
                lossy=0
                derived=""
                qa["nonnumeric_markers"]+=1
                raw_status[text]+=1
            observation_records.append((SOURCE_ID,sha,sid,freq,geo,when.isoformat(),original_period,text,
              int(numeric),derived,lossy,line_no,index))
            qa["all_source_observation_cells"]+=1
        qa[f"{freq}_series"]+=1
    if strict:
        expected={"M_series":261,"A_series":261,"all_source_observation_cells":117527}
        for k,v in expected.items():
            if qa[k]!=v:raise ValueError(f"Original source vintage incomplete at {k}: {qa[k]} != {v}")
        if min_by_freq.get("M")!=date(1973,1,1) or max_by_freq.get("M")!=date(2026,7,1):
            raise ValueError("Official EIA monthly range differs from verified source")
        if min_by_freq.get("A")!=date(1973,1,1) or max_by_freq.get("A")!=date(2025,1,1):
            raise ValueError("Official EIA annual range differs from verified source")
    if qa["numeric_values"]+qa["nonnumeric_markers"]!=qa["all_source_observation_cells"]:
        raise ValueError("Original EIA source cell census incomplete")
    out.mkdir(parents=True,exist_ok=True)
    gzwrite(out/"eia_crude_production_series_all.csv.gz",S_COLUMNS,series_records)
    gzwrite(out/"eia_crude_production_observations_all.csv.gz",F_COLUMNS,observation_records)
    report={
      "source_id":SOURCE_ID,
      "publisher":"EIA, U.S. Energy Information Administration",
      "original_url":SOURCE_URL,
      "raw_original_name":ORIGINAL_NAME,
      "original_sha256":source_fingerprint,
      "original_bytes":archive.stat().st_size,
      "source_vintage_date":"2026-11-23",
      "source_product":"Crude oil including lease condensate production",
      "not_an_OPEC_official_crude_only_source":True,
      "unit":"thousand barrels per day",
      "full_original_EIA_target_series_included":True,
      "geography_counts":{k:len(v) for k,v in sorted(geo_by_freq.items())},
      "geography_codes":{k:sorted(v) for k,v in sorted(geo_by_freq.items())},
      "first_source_month":str(min_by_freq["M"]),
      "last_source_month":str(max_by_freq["M"]),
      "first_source_annual":str(min_by_freq["A"]),
      "last_source_annual":str(max_by_freq["A"]),
      "count":dict(sorted(qa.items())),
      "missing_markers":dict(sorted(raw_status.items())),
      "source_numeric_observations_by_year":[{"freq":f,"year":y,"count":n} for (f,y),n in sorted(year_numeric.items())],
      "negative_examples":bad_negative,
      "eia_OPEC_aggregate_included":any(x[2]=="INTL.57-1-OPEC-TBPD.M" for x in series_records),
      "source_original_data_changed":False,
      "status":"S06; real SQL required before S09"
    }
    (out/"source_quality.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
    return report

if __name__=="__main__":
    a=argparse.ArgumentParser()
    a.add_argument("--raw",type=Path,default=RAW)
    a.add_argument("--output",type=Path,default=OUT)
    x=a.parse_args()
    q=process(x.raw,x.output)
    print("EIA_FULL_PRODUCTION_SOURCE_QA",json.dumps({k:v for k,v in q.items() if k not in ("source_numeric_observations_by_year","geography_codes")}))
