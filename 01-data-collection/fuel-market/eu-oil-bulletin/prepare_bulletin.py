#!/usr/bin/env python3
"""Source-faithful normalization of the EC Weekly Oil Bulletin price matrices.

Official XLSX contains seven sheets. This source dataset certifies the two
weekly consumer-price sheets, all countries/aggregates, six products, both
tax regimes, all available dates 2005-to-vintage; separately preserves every
source FX rate reference from those sheets. Additional VAT, excise, and annual
consumption sheets remain in the immutable raw workbook for their respective
future source datasets, not silently treated as price observations.
"""
from __future__ import annotations

import argparse
import collections
import csv
import hashlib
import io
import json
import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "ec_weekly_oil_bulletin_history_2026-11-22.xlsx"
OUT = HERE / "processed"
SOURCE_URL = ("https://energy.ec.europa.eu/document/download/"
              "906e60ca-8b6a-44e7-8589-652854d2fd3f_en"
              "?filename=Weekly_Oil_Bulletin_Prices_History_maticni_4web.xlsx")
SOURCE_PAGE = "https://energy.ec.europa.eu/data-and-analysis/weekly-oil-bulletin_en"
SOURCE_ID = "FUEL_MARKET__EU_OIL_BULLETIN"
VINTAGE_DATE = date(2026, 11, 22)
MIN_REQUESTED = date(1970, 1, 1)
FIRST_EXPECTED = date(2005, 1, 3)
PRICE_SHEETS = {
    "Prices with taxes": "with_tax",
    "Prices wo taxes": "without_tax"
}
EXTRA_SHEETS = ("Consumption", "VAT", "Excise duties",
                "Excise duties - components", "Other Indirect Taxes")
PRODUCTS = ("euro95", "diesel", "heating_oil", "fuel_oil_1", "fuel_oil_2", "LPG")
SOURCE_UNITS = {
    "euro95": "EUR_PER_1000_L", "diesel": "EUR_PER_1000_L",
    "heating_oil": "EUR_PER_1000_L", "fuel_oil_1": "EUR_PER_TONNE",
    "fuel_oil_2": "EUR_PER_TONNE", "LPG": "EUR_PER_1000_L"
}
PRICE_FIELDS = (
    "source_id", "source_snapshot_sha256", "period_start", "geography_code",
    "product_code", "tax_status", "original_unit", "original_price_text",
    "price_per_original_unit", "source_header", "original_excel_row",
    "quality_status"
)
FX_FIELDS = (
    "source_id", "source_snapshot_sha256", "period_start", "geography_code",
    "source_price_sheet", "original_exchange_rate_text",
    "source_header", "original_excel_row"
)
HEADER_RE = re.compile(r"^([A-Z]{2,3})_price_(with_tax|wo_tax)_(euro95|diesel|heating_oil|fuel_oil_1|fuel_oil_2|LPG)$")
FX_RE = re.compile(r"^([A-Z]{2,3})_exchange_rate$")


def original_decimal(value: object, *, context: str) -> str:
    if isinstance(value, bool) or not isinstance(value, (float, int)):
        raise ValueError(f"Expected numeric Excel source value: {context} -> {value!r}")
    # str(float) is the shortest lossless decimal reconstruction of the
    # original IEEE-754 cell, avoiding an invented precision from Decimal(float).
    num = Decimal(str(value))
    if not num.is_finite() or num < 0 or num > Decimal("1000000"):
        raise ValueError(f"Invalid original price / FX value at {context}: {value!r}")
    if abs(num.as_tuple().exponent) > 24:
        raise ValueError(f"Original numeric cell exceeds canonical 24 decimal places: {context}")
    return format(num, "f")


def parse_header(sheet, tax_status: str, *, strict: bool):
    iterator = sheet.iter_rows(values_only=True)
    labels = next(iterator)
    descriptive = next(iterator)
    units = next(iterator)
    target_tag = "with_tax" if tax_status == "with_tax" else "wo_tax"
    if ("Consumer prices of petroleum products" not in str(labels[0])
            or str(labels[1]) != "CTR" or labels[0] == descriptive[0]):
        raise ValueError(f"Invalid source sheet {sheet.title} titles")
    prices = []
    fx_columns = []
    country_markers = []
    for idx, val in enumerate(labels):
        if idx == 0 or val is None:
            continue
        if val == "CTR":
            country_markers.append(idx)
            continue
        name = str(val)
        match = HEADER_RE.fullmatch(name)
        if match:
            geo, tag, product = match.groups()
            if tag != target_tag or str(descriptive[idx]).strip() == "":
                raise ValueError(f"Inconsistent original source column: {name}")
            unit = str(units[idx]).strip()
            expected = "1000 l" if SOURCE_UNITS[product]=="EUR_PER_1000_L" else "t"
            if unit != expected:
                raise ValueError(f"Unexpected source measurement unit {name}: {unit!r}")
            prices.append((idx, geo, product, SOURCE_UNITS[product], name))
        else:
            fx = FX_RE.fullmatch(name)
            if fx:
                fx_columns.append((idx, fx.group(1), name))
            else:
                raise ValueError(f"Unknown source header in {sheet.title}: {name}")
    if strict and (len(prices) != 180 or len(country_markers) != 30
                   or len(fx_columns) != 15):
        raise ValueError(f"Source country/product/FX matrix changed: {sheet.title}, "
                         f"{len(prices)} prices, {len(country_markers)} countries, {len(fx_columns)} FX")
    groups = collections.defaultdict(list)
    for idx, geo, product, unit, name in prices:
        groups[geo].append(product)
        if idx < 1 or not any(j < idx <= j + 7 for j in country_markers):
            raise ValueError("Source price column outside country group")
    for country, products in groups.items():
        if tuple(products) != PRODUCTS:
            raise ValueError(f"Unordered/incomplete source products for {country}: {products}")
    if len(groups) != len(country_markers):
        raise ValueError("Country source header count mismatch")
    return iterator, prices, fx_columns, sorted(groups)


def audit_workbook(raw: bytes, *, strict: bool = True):
    from openpyxl import load_workbook
    minimum_bytes = 100000 if strict else 3000
    if not raw.startswith(b"PK") or not minimum_bytes < len(raw) < 12000000:
        raise ValueError("Source original should be a complete official XLSX")
    sha = hashlib.sha256(raw).hexdigest()
    book = load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
    expected = list(PRICE_SHEETS)+list(EXTRA_SHEETS)
    if strict and book.sheetnames != expected:
        raise ValueError(f"Official 7-sheet price workbook structure changed: {book.sheetnames}")
    prices = []
    fx_refs = []
    day_by_sheet = {}
    country_by_sheet = {}
    price_counts = collections.Counter()
    country_counts = collections.Counter()
    quality = collections.Counter()
    missing_by_type = collections.Counter()
    source_rate_count = collections.Counter()
    sheet_count = collections.Counter()
    source_key_map = {}
    for sheet_name,tax in PRICE_SHEETS.items():
        sheet = book[sheet_name]
        iterator, price_columns, rate_columns, countries = parse_header(sheet, tax, strict=strict)
        country_by_sheet[sheet_name] = countries
        previous_day = None
        source_days = []
        for original_row, row in enumerate(iterator, 4):
            value = row[0]
            if not isinstance(value, (date, datetime)):
                if isinstance(value,str) and value.strip():
                    if "Disclaimer" not in value and "Note" not in value:
                        raise ValueError(f"Unexpected nondate source row {sheet_name}:{original_row}: {value[:90]}")
                continue
            day = value.date() if isinstance(value, datetime) else value
            if day < MIN_REQUESTED or day > VINTAGE_DATE:
                raise ValueError(f"Original weekly date outside requested 1970-to-vintage period: {day}")
            if previous_day is not None and day >= previous_day:
                raise ValueError(f"Duplicate/reversed price sheet date {sheet_name} {day}")
            previous_day = day
            if day.weekday() != 0:
                raise ValueError(f"Non-Monday European Commission weekly source date: {day}")
            source_days.append(day.isoformat())
            for col, geo, product, source_unit, header in price_columns:
                value = row[col]
                if value is None or (isinstance(value, str) and not value.strip()):
                    missing_by_type[(tax,geo,product)] += 1
                    continue
                amt = original_decimal(value, context=f"{sheet_name}!{original_row}:{header}")
                status = "observed_zero" if Decimal(amt)==0 else "observed_positive"
                quality[status]+=1
                prices.append((
                    SOURCE_ID,sha,day.isoformat(),geo,product,tax,source_unit,
                    amt,amt,header,str(original_row),status
                ))
                price_counts[(tax, product)] += 1
                country_counts[geo]+=1
                source_key_map[(tax,geo,product,day.isoformat())] = Decimal(amt)
                sheet_count[tax]+=1
            for col, geo, header in rate_columns:
                value = row[col]
                if value is None or (isinstance(value,str) and not value.strip()):
                    continue
                amt = original_decimal(value, context=f"{sheet_name}!{original_row}:{header}")
                if Decimal(amt) <= 0:
                    raise ValueError(f"Non-positive source exchange-rate column at {sheet_name}!{original_row}")
                fx_refs.append((SOURCE_ID,sha,day.isoformat(),geo,tax,amt,header,str(original_row)))
                source_rate_count[geo]+=1
        if strict and len(source_days) < 1000:
            raise ValueError(f"Price source history unexpectedly short: {sheet_name}")
        day_by_sheet[sheet_name] = source_days
    if day_by_sheet["Prices with taxes"] != day_by_sheet["Prices wo taxes"]:
        raise ValueError("Tax-inclusive and tax-exclusive source calendar differ")
    if country_by_sheet["Prices with taxes"] != country_by_sheet["Prices wo taxes"]:
        raise ValueError("Different countries between original price matrices")
    valid_days = [date.fromisoformat(x) for x in day_by_sheet["Prices with taxes"]]
    chronological = sorted(valid_days)
    if strict and (chronological[0] != FIRST_EXPECTED or
                   (VINTAGE_DATE-chronological[-1]).days>14):
        raise ValueError(f"Unexpected official price historical date coverage: {chronological[0]}–{chronological[-1]}")
    gaps=[]
    for before,after in zip(chronological,chronological[1:]):
        if (after-before).days>7:
            gaps.append({"previous":before.isoformat(),"next":after.isoformat(),
                         "missing_weeks":(after-before).days//7-1})
    original_keys = set()
    for r in prices:
        key=(r[2],r[3],r[4],r[5])
        if key in original_keys:
            raise ValueError(f"Duplicate exact source price key: {key}")
        original_keys.add(key)
    fx_keys = set()
    for r in fx_refs:
        key=(r[2],r[3],r[4])
        if key in fx_keys:
            raise ValueError(f"Duplicate exact source exchange reference key: {key}")
        fx_keys.add(key)
    # No guessed repairs: prices quoted with taxes below the tax-free value
    # remain original and must be explicitly characterized.
    negative_tax_spreads=[]
    pair_count=0
    for key,value in source_key_map.items():
        tax,geo,product,day=key
        if tax!="with_tax":
            continue
        no_tax=source_key_map.get(("without_tax",geo,product,day))
        if no_tax is None:
            continue
        pair_count+=1
        if value<no_tax:
            negative_tax_spreads.append({"date":day,"geography":geo,"product":product,
                                         "with_tax":str(value),"without_tax":str(no_tax)})
    suspect_price_pairs = {
        (a["date"], a["geography"], a["product"])
        for a in negative_tax_spreads
    }
    flagged=[]
    for r in prices:
        date_iso, geo, product = r[2], r[3], r[4]
        if (date_iso, geo, product) in suspect_price_pairs and r[-1]=="observed_positive":
            flagged.append((*r[:-1], "suspect_tax_inversion"))
        else:
            flagged.append(r)
    prices=flagged
    assert len(prices)==len(original_keys)
    suspect_rows=sum(r[-1]=="suspect_tax_inversion" for r in prices)
    report={
        "stage":"S06 source normalization, S07–S09 require real SQL verification",
        "source_id":SOURCE_ID,
        "official_source_page":SOURCE_PAGE,
        "original_download_url":SOURCE_URL,
        "original_filename":RAW.name,
        "snapshot_acquired_on":VINTAGE_DATE.isoformat(),
        "source_sha256":sha,
        "research_lower_bound":MIN_REQUESTED.isoformat(),
        "original_workbook_sheets":book.sheetnames,
        "additional_sheets_retained_unprocessed_for_other_logical_datasets":list(EXTRA_SHEETS),
        "price_sheets_normalized":list(PRICE_SHEETS),
        "country_or_aggregate_codes":country_by_sheet["Prices with taxes"],
        "price_products":list(PRODUCTS),
        "first_price_date":chronological[0].isoformat(),
        "last_price_date":chronological[-1].isoformat(),
        "weeks_observed":len(chronological),
        "missing_week_intervals":gaps,
        "missing_weeks_total":sum(x["missing_weeks"] for x in gaps),
        "source_price_rows_normalized":len(prices),
        "source_fx_reference_rows_normalized":len(fx_refs),
        "price_rows_by_tax_status":dict(sorted(sheet_count.items())),
        "price_rows_by_product_tax":[{"tax":t,"product":p,"rows":c} for (t,p),c in sorted(price_counts.items())],
        "price_rows_by_geography":dict(sorted(country_counts.items())),
        "source_rate_rows_by_geography":dict(sorted(source_rate_count.items())),
        "missing_price_cells_count":sum(missing_by_type.values()),
        "missing_price_cells_by_geography_tax_product":[{"tax":t,"geography":g,"product":p,"missing":v}
                                                        for (t,g,p),v in sorted(missing_by_type.items())],
        "zero_price_cells":quality["observed_zero"],
        "positive_price_cells":quality["observed_positive"],
        "paired_taxed_and_untaxed_observations":pair_count,
        "unexpected_negative_tax_spread_count":len(negative_tax_spreads),
        "anomaly_price_rows_flagged_and_excluded_from_derived_tax_spreads":suspect_rows,
        "unexpected_negative_tax_spreads_all":negative_tax_spreads,
        "preserved_original_price_precision":True,
        "source_values_changed":False,
        "imputed_periods":0,
        "unit_rule":"EUR per original 1000 litres or EUR per tonne. Do NOT mix units; derived EUR/l only for volume products.",
        "exchange_rate_semantics":"Source FX columns retained verbatim without inferring quote direction",
        "time_availability_warning":"Observation week start not necessarily actual public availability; source bulletin delivered Thursdays"
    }
    if strict and len(prices)<200000:
        raise ValueError("Source original workbook price facts unexpectedly sparse")
    return prices,fx_refs,report


def process(raw_file: Path=RAW, output: Path=OUT, *, strict=True):
    prices,rates,report=audit_workbook(raw_file.read_bytes(),strict=strict)
    output.mkdir(parents=True,exist_ok=True)
    for name,fields,rows in (
        ("eu_oil_bulletin_prices_all.csv",PRICE_FIELDS,prices),
        ("eu_oil_bulletin_exchange_rates_all.csv",FX_FIELDS,rates)
    ):
        with (output/name).open("w",newline="",encoding="utf-8") as out:
            writer=csv.writer(out,lineterminator="\n")
            writer.writerow(fields)
            writer.writerows(rows)
    (output/"validation_report.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw",type=Path,default=RAW)
    parser.add_argument("--output",type=Path,default=OUT)
    args=parser.parse_args()
    data=process(args.raw,args.output)
    print(json.dumps({k:data[k] for k in (
        "source_sha256","first_price_date","last_price_date","weeks_observed",
        "source_price_rows_normalized","source_fx_reference_rows_normalized",
        "missing_price_cells_count","unexpected_negative_tax_spread_count",
        "zero_price_cells")},indent=2))
