#!/usr/bin/env python3
"""Audit original complete official Eurostat wide monthly TSV gzip datasets.

Strictly no imputation and no rounding. Original codes, missing-value markers,
qualifiers, series combinations and all source periods are treated as data.
"""
from __future__ import annotations

import argparse
import collections
import gzip
import hashlib
import json
import re
from datetime import date
from pathlib import Path

SOURCE_CODES=("nrg_stk_oilm","nrg_ti_oilm")
EXPECTED={
  "nrg_stk_oilm":("freq","stk_flow","siec","unit","geo"),
  "nrg_ti_oilm":("freq","siec","partner","unit","geo")
}
TIME_RE=re.compile(r"^(\d{4})-(0[1-9]|1[0-2])$")
NUMBER=re.compile(r"^[+-]?(?:\d+(?:\.\d+)?|\.\d+)$")
MINIMUM=date(1970,1,1)
VINTAGE=date(2026,11,22)


def inspect(path:Path,source_code:str, *, sample_limit=10) -> dict:
    if source_code not in EXPECTED:raise ValueError("Unexpected Eurostat dataset code")
    original_hash=hashlib.sha256(path.read_bytes()).hexdigest()
    with gzip.open(path,"rt",encoding="utf-8-sig",newline="") as f:
        header=f.readline().rstrip("\n\r").split("\t")
        key_names, sep, time_axis_name=header[0].partition("\\")
        if sep!="\\" or time_axis_name!="TIME_PERIOD" or tuple(key_names.split(","))!=EXPECTED[source_code]:
            raise ValueError(f"Eurostat original DSD dimension order changed {header[0]!r}")
        time_codes=[x.strip() for x in header[1:]]
        if len(set(time_codes)) != len(time_codes) or not all(TIME_RE.fullmatch(x) for x in time_codes):
            raise ValueError("Invalid/nonunique month columns")
        times=[date(int(x[:4]),int(x[5:7]),1) for x in time_codes]
        if any(a>=b for a,b in zip(times,times[1:])):
            raise ValueError("Eurostat dates out of order")
        if min(times)<MINIMUM or max(times)>VINTAGE:
            raise ValueError("Unexpected date outside 1970-to-vintage acquisition horizon")
        dimensions=EXPECTED[source_code]
        series_keys=set()
        geos=collections.Counter()
        partners=collections.Counter()
        product_codes=collections.Counter()
        unit_codes=collections.Counter()
        flows=collections.Counter()
        qualifier_counts=collections.Counter()
        missing_qualifiers=collections.Counter()
        observed_by_year=collections.Counter()
        observed_by_geo=collections.Counter()
        samples=[]
        first_date=None
        last_date=None
        observed=missing=zero=negative=total=0
        for line_number,line in enumerate(f,2):
            if not line.strip():raise ValueError(f"Blank source series at {line_number}")
            cells=line.rstrip("\r\n").split("\t")
            if len(cells)!=len(header):
                raise ValueError(f"Wrong Eurostat original cell count at {source_code}:{line_number}: {len(cells)}")
            codes=cells[0].split(",")
            if len(codes)!=len(dimensions) or any(not x for x in codes):
                raise ValueError(f"Invalid original series dimensions at {line_number}: {cells[0]!r}")
            if codes[0]!="M":raise ValueError("Unexpected non-monthly data")
            key=tuple(codes)
            if key in series_keys:raise ValueError(f"Duplicate Eurostat source series {key}")
            series_keys.add(key)
            dim=dict(zip(dimensions,codes))
            geos[dim["geo"]]+=1
            product_codes[dim["siec"]]+=1
            unit_codes[dim["unit"]]+=1
            if "partner" in dim:partners[dim["partner"]]+=1
            if "stk_flow" in dim:flows[dim["stk_flow"]]+=1
            for col,month in zip(cells[1:],time_codes):
                total+=1
                value=col.strip()
                if not value:raise ValueError(f"Empty unmarked Eurostat cell at {line_number} {month}")
                if value.startswith(":"):
                    missing+=1
                    missing_qualifiers[value[1:].strip()]+=1
                    continue
                parts=value.split(maxsplit=1)
                if not NUMBER.fullmatch(parts[0]):
                    raise ValueError(f"Unrecognized Eurostat number at {source_code}:{line_number} {month}: {value!r}")
                from decimal import Decimal
                decimal=Decimal(parts[0])
                if not decimal.is_finite():raise ValueError("Non-finite Eurostat original numeric fact")
                if abs(decimal)>1000000000000:raise ValueError("Excessive source quantity, metadata review needed")
                if decimal==0:zero+=1
                if decimal<0:negative+=1
                flag=parts[1] if len(parts)>1 else ""
                qualifier_counts[flag]+=1
                observed+=1
                observed_by_year[month[:4]]+=1
                observed_by_geo[dim["geo"]]+=1
                if first_date is None or month<first_date:first_date=month
                if last_date is None or month>last_date:last_date=month
                if len(samples)<sample_limit and ("IT"==dim["geo"] or len(samples)<3):
                    samples.append({"source_row":line_number,"dimensions":dim,"period":month,"source_value":value})
        if observed+missing!=total:raise ValueError("Original completeness accounting error")
        return {
            "dataset":source_code,
            "original_sha256":original_hash,
            "original_compressed_bytes":path.stat().st_size,
            "all_original_series":len(series_keys),
            "source_wide_month_columns":len(time_codes),
            "first_source_month_column":time_codes[0],
            "last_source_month_column":time_codes[-1],
            "first_actual_observed_month":first_date,
            "last_actual_observed_month":last_date,
            "observed_numeric_cells":observed,
            "missing_cells":missing,
            "all_series_month_cells":total,
            "zero_numeric_cells":zero,
            "negative_numeric_cells":negative,
            "geography_series_count":dict(sorted(geos.items())),
            "observed_by_geography":dict(sorted(observed_by_geo.items())),
            "observed_by_year":dict(sorted(observed_by_year.items())),
            "products":dict(sorted(product_codes.items())),
            "units":dict(sorted(unit_codes.items())),
            "stock_flows":dict(sorted(flows.items())),
            "partner_series":dict(sorted(partners.items())),
            "numeric_qualifiers":dict(sorted(qualifier_counts.items())),
            "missing_qualifiers":dict(sorted(missing_qualifiers.items())),
            "first_sample_source_rows":samples
        }


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--folder",type=Path,default=Path("/tmp/eurostat"))
    parser.add_argument("--out",type=Path)
    args=parser.parse_args()
    result={}
    for code in SOURCE_CODES:
        result[code]=inspect(args.folder/(code+".source"),code)
        q=result[code]
        print("VERIFIED",code,"series",q["all_original_series"],
              "original months",q["first_source_month_column"],q["last_source_month_column"],
              "actual observed",q["first_actual_observed_month"],q["last_actual_observed_month"],
              "numeric",q["observed_numeric_cells"],"missing",q["missing_cells"],
              "zero",q["zero_numeric_cells"],"negative",q["negative_numeric_cells"],
              "Italy",q["observed_by_geography"].get("IT",0))
        print("DIMS",code,"units",q["units"],"qualifiers",q["numeric_qualifiers"],"missing qualifiers",q["missing_qualifiers"])
    if args.out:
        args.out.parent.mkdir(parents=True,exist_ok=True)
        args.out.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
