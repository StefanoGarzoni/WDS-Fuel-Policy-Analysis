#!/usr/bin/env python3
"""Complete original-source Eurostat oil stocks & imports normalization.

Preserves every source numeric observation (including zero and negative
revisions), month, country, product, partner/stock flow, original units and
statistical flags. ~29 million exact zeros are run-length encoded per
original source series for SQL/storage efficiency WITHOUT any missing-value
imputation, deletion, or rounding. Run length remains fully expandable by
the official original series month calendar. Full compressed originals
and all timestamp/qualifier data stay immutable in raw/.
"""
from __future__ import annotations
import argparse
import collections
import contextlib
import csv
import gzip
import hashlib
import io
import json
import re
from datetime import date
from decimal import Decimal
from pathlib import Path

HERE=Path(__file__).resolve().parent
RAW=HERE/"raw"
PROCESSED=HERE/"processed"
SOURCE_ID="FUEL_MARKET__OIL_IMPORTS_STOCKS"
SOURCE_DATE="2026-11-22"
SOURCE_FILES={
 "nrg_stk_oilm": "eurostat_nrg_stk_oilm_2026-11-22.tsv.gz",
 "nrg_ti_oilm": "eurostat_nrg_ti_oilm_2026-11-22.tsv.gz"
}
SOURCE_HASHES={
 "nrg_stk_oilm":"8dac7006fe8b52946dafe1dc94822949d01b7d2ac5d6b131b42b47ac5e419e19",
 "nrg_ti_oilm":"c517110aa35957707b66b714f24ffc138976099938bc2c425a8d731e030adf41"
}
ENDPOINT="https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/{dataset}?format=TSV&compressed=true"
DIM_NAMES={
 "nrg_stk_oilm":("freq","stk_flow","siec","unit","geo"),
 "nrg_ti_oilm":("freq","siec","partner","unit","geo")
}
NONZERO_FIELDS=("source_id","source_snapshot_sha256","dataset_code","original_series_key",
 "period_start","geo_code","product_code","unit_code","stock_flow_code",
 "partner_code","quantity_thousand_tonnes","original_numeric_text","original_flag",
 "original_tsv_row")
ZERO_FIELDS=("source_id","source_snapshot_sha256","dataset_code","original_series_key",
 "first_period","last_period","number_of_months","geo_code","product_code",
 "unit_code","stock_flow_code","partner_code","original_numeric_text",
 "original_flag","original_tsv_row")
NUM_RE=re.compile(r"^[+-]?(?:\d+(?:\.\d*)?|\.\d+)$")
MONTH_RE=re.compile(r"^(\d{4})-(0[1-9]|1[0-2])$")

def sha256(path:Path):
    d=hashlib.sha256()
    with path.open("rb") as f:
        for x in iter(lambda:f.read(1024*1024),b""):
            d.update(x)
    return d.hexdigest()

@contextlib.contextmanager
def deterministic_gzip_writer(path:Path):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("wb") as raw:
        with gzip.GzipFile(filename="",fileobj=raw,mode="wb",compresslevel=6,mtime=0) as z:
            with io.TextIOWrapper(z,encoding="utf-8",newline="") as out:
                yield csv.writer(out,lineterminator="\n")

def parse_number(cell:str):
    text=cell.strip()
    if not text:raise ValueError("Unmarked empty source cell")
    if text.startswith(":"):
        return None,text[1:].strip(),"missing"
    parts=text.split(maxsplit=1)
    if not NUM_RE.fullmatch(parts[0]):raise ValueError(f"Unrecognized Eurostat source value {cell!r}")
    n=Decimal(parts[0])
    if not n.is_finite() or abs(n)>=Decimal("1000000000000"):
        raise ValueError("Nonfinite or exaggerated Eurostat source quantity")
    if n.as_tuple().exponent < -6:
        raise ValueError(f"More than six decimal places in original Eurostat numeric cell: {parts[0]}")
    return n,(parts[1] if len(parts)>1 else ""),parts[0]

def next_month(iso:str):
    y,m=map(int,iso.split("-"))
    return f"{y+1:04d}-01" if m==12 else f"{y:04d}-{m+1:02d}"

def prepare_one(code:str,raw_dir:Path=RAW,out_dir:Path=PROCESSED,*,strict=True):
    if code not in SOURCE_FILES:raise ValueError("Unexpected Eurostat source dataset")
    raw_path=raw_dir/SOURCE_FILES[code]
    fingerprint=sha256(raw_path)
    if strict and fingerprint!=SOURCE_HASHES[code]:
        raise ValueError(f"Original {code} compressed source checksum changed; acquire a separate certified vintage. Got {fingerprint}")
    if strict and raw_path.stat().st_size<1000000:raise ValueError("Source gzip unexpectedly small")
    non_path=out_dir/f"{code}_nonzero_all.csv.gz"
    zero_path=out_dir/f"{code}_zero_runs_all.csv.gz"
    observed=zero=missing=negative=provisional=0
    source_series=0
    zero_runs=0
    missing_flags=collections.Counter()
    numeric_flags=collections.Counter()
    observed_years=collections.Counter()
    observed_geos=collections.Counter()
    zero_geos=collections.Counter()
    category_counts=collections.Counter()
    first_value_period=None
    last_value_period=None
    min_time=max_time=None
    first_missing=[]
    negative_examples=[]
    with gzip.open(raw_path,"rt",encoding="utf-8-sig",newline="") as source, \
         deterministic_gzip_writer(non_path) as non_writer, \
         deterministic_gzip_writer(zero_path) as zero_writer:
        non_writer.writerow(NONZERO_FIELDS)
        zero_writer.writerow(ZERO_FIELDS)
        header=source.readline().rstrip("\r\n").split("\t")
        dimensions,marker,axis=header[0].partition("\\")
        if marker!="\\" or axis!="TIME_PERIOD" or tuple(dimensions.split(","))!=DIM_NAMES[code]:
            raise ValueError("Incorrect official source dataset DSD/column order")
        months=tuple(x.strip() for x in header[1:])
        if len(set(months))!=len(months) or not all(MONTH_RE.fullmatch(x) for x in months):
            raise ValueError("Duplicate/unknown month labels")
        if any(next_month(a)!=b for a,b in zip(months,months[1:])):
            raise ValueError("Missing/reordered month columns in complete Eurostat original")
        min_time,max_time=months[0],months[-1]
        if min_time<"1970-01" or max_time>SOURCE_DATE[:7]:
            raise ValueError("Original monthly source dates outside 1970-to-acquisition period")
        if strict and code=="nrg_stk_oilm" and min_time!="2013-01":raise ValueError("Eurostat stock provider start unexpectedly changed")
        if strict and code=="nrg_ti_oilm" and min_time!="2008-01":raise ValueError("Eurostat import provider start unexpectedly changed")
        seen_series=set()
        for line_no,line in enumerate(source,2):
            values=line.rstrip("\r\n").split("\t")
            if len(values)!=len(header):
                raise ValueError(f"Source length mismatch at {code} original TSV line {line_no}")
            series_key=values[0]
            dimensions_tuple=series_key.split(",")
            if len(dimensions_tuple)!=len(DIM_NAMES[code]) or any(not x for x in dimensions_tuple):
                raise ValueError(f"Bad source dimensions {code}:{line_no}")
            if dimensions_tuple[0]!="M" or series_key in seen_series:
                raise ValueError(f"Unexpected duplicate/nonmonthly Eurostat series {code}:{line_no}")
            seen_series.add(series_key)
            d=dict(zip(DIM_NAMES[code],dimensions_tuple))
            if d["unit"]!="THS_T":raise ValueError(f"Unexpected units {d['unit']}")
            source_series+=1
            stock=d.get("stk_flow","")
            partner=d.get("partner","")
            geo=d["geo"]
            product=d["siec"]
            base=(SOURCE_ID,fingerprint,code,series_key)
            # Source order remains the official TSV order; month values are ascending.
            run=None
            def flush():
                nonlocal run,zero_runs
                if run:
                    first,last,count,numeric,flag=run
                    zero_writer.writerow((*base,first+"-01",last+"-01",count,geo,product,
                       d["unit"],stock,partner,numeric,flag,line_no))
                    zero_runs+=1
                    run=None
            for month,cell in zip(months,values[1:]):
                n,flag,original=parse_number(cell)
                if n is None:
                    flush()
                    missing+=1
                    missing_flags[flag]+=1
                    if len(first_missing)<15 and geo=="IT":
                        first_missing.append({"dataset":code,"period":month,"series":series_key,
                                              "source_missing_marker":cell.strip()})
                    continue
                observed+=1
                observed_years[month[:4]]+=1
                observed_geos[geo]+=1
                numeric_flags[flag]+=1
                if flag=="p":provisional+=1
                if first_value_period is None or month<first_value_period:first_value_period=month
                if last_value_period is None or month>last_value_period:last_value_period=month
                if n==0:
                    zero+=1
                    zero_geos[geo]+=1
                    if run and next_month(run[1])==month and run[3]==original and run[4]==flag:
                        run[1]=month;run[2]+=1
                    else:
                        flush()
                        run=[month,month,1,original,flag]
                    continue
                flush()
                if n<0:
                    negative+=1
                    if len(negative_examples)<20:
                        negative_examples.append({"line":line_no,"period":month,
                                                  "series":series_key,"original":original,"qualifier":flag})
                non_writer.writerow((*base,month+"-01",geo,product,d["unit"],stock,
                   partner,original,original,flag,line_no))
        # Flush happens per series; no run may span different original source keys.
        # (already flushed on missing/observed nonzero)
            flush()
        if len(seen_series)!=source_series:raise ValueError("Original series cardinality invalid")
    if observed!=zero+(observed-zero) or observed+missing != source_series*len(months):
        raise ValueError("Eurostat original matrix accounting mismatch")
    if strict and (source_series<50000 or observed<1000000):
        raise ValueError("Eurostat complete original input unexpectedly shortened")
    expected=(65394,7934613,6042597) if code=="nrg_stk_oilm" else (207171,24385642,23339049)
    if strict and (source_series,observed,zero)!=expected:
        raise ValueError(f"Official original {code} source vintage unexpectedly differs: {(source_series,observed,zero)}")
    info={
       "source_id":SOURCE_ID,"source_dataset_code":code,"snapshot_date":SOURCE_DATE,
       "source_url":ENDPOINT.format(dataset=code),"original_relative_path":str((RAW/SOURCE_FILES[code]).relative_to(HERE.parents[2])),
       "original_sha256":fingerprint,"original_compressed_bytes":raw_path.stat().st_size,
       "original_series":source_series,"first_month_column":min_time,
       "last_month_column":max_time,"source_month_columns":len(months),
       "first_actual_observation":first_value_period,"last_actual_observation":last_value_period,
       "original_numeric_cells":observed,"original_zero_cells":zero,
       "original_nonzero_cells":observed-zero,"compressed_zero_runs":zero_runs,
       "source_negative_nonzero_cells":negative,"source_provisional_cells":provisional,
       "source_missing_cells":missing,"observed_year_counts":dict(sorted(observed_years.items())),
       "observed_geo_counts":dict(sorted(observed_geos.items())),
       "original_zero_geo_counts":dict(sorted(zero_geos.items())),
       "numeric_qualifiers":dict(sorted(numeric_flags.items())),
       "missing_qualifiers":dict(sorted(missing_flags.items())),
       "first_missing_it_examples":first_missing,
       "first_negative_examples":negative_examples,
       "all_missing_values_unfilled":True,
       "zero_runs_losslessly_expandable":True,
       "numeric_values_unrounded":True,
       "original_units":"THS_T = thousands of tonnes (not tonne or barrel)",
       "scope":"Full original Eurostat dataset: every country/geo, product, stock flow or partner, and published month, including numeric source zeros and flags.",
       "status":"S06 prepared. S07–S09 require real SQL integration."
    }
    return info

def prepare_all(raw_dir=RAW,out_dir=PROCESSED,*,strict=True):
    out_dir.mkdir(parents=True,exist_ok=True)
    report={x:prepare_one(x,raw_dir,out_dir,strict=strict) for x in SOURCE_FILES}
    (out_dir/"source_quality.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--raw",type=Path,default=RAW)
    p.add_argument("--output",type=Path,default=PROCESSED)
    args=p.parse_args()
    q=prepare_all(args.raw,args.output)
    for code,s in q.items():
        print("EUROSTAT_NORMALIZED",code,json.dumps({k:s[k] for k in
         ("original_sha256","original_numeric_cells","original_nonzero_cells",
         "original_zero_cells","compressed_zero_runs","source_missing_cells",
         "source_negative_nonzero_cells","first_actual_observation","last_actual_observation")}))
