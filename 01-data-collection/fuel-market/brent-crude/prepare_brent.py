#!/usr/bin/env python3
"""S04–S06: audit and normalize the complete official EIA Brent daily .xls.

The complete original EIA RBRTEd.xls workbook remains immutable. Every valid
source-observed date gets a Brent USD/barrel fact. Nontrading/missing dates
are not interpolated. Common requested floor: 1970, subject to provider's
actual 1987 start. xlrd reads BIFF8 .xls original, never rewrites the file.
"""
from __future__ import annotations

import argparse
import collections
import csv
import hashlib
import json
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "eia_RBRTEd_2026-11-22.xls"
PROCESSED = HERE / "processed"
SOURCE_URL = "https://www.eia.gov/dnav/pet/hist_xls/RBRTEd.xls"
SOURCE_CATALOG_URL = "https://www.eia.gov/dnav/pet/hist/rbrted.htm"
SOURCE_ID = "FUEL_MARKET__BRENT_CRUDE"
SERIES_ID = "RBRTE"
COMMODITY = "BRENT_EUROPE"
CURRENCY = "USD"
UNIT = "USD/BBL"
LOWER_BOUND = date(1970, 1, 1)
SOURCE_FIRST_DATE = date(1987, 5, 20)
SOURCE_SNAPSHOT_DATE = date(2026, 11, 22)
SOURCE_SHEET = "Data 1"
OLE_SIGNATURE = bytes.fromhex("D0CF11E0A1B11AE1")
FIELDS = (
    "source_id", "source_snapshot_sha256", "price_date", "commodity_code",
    "quote_currency", "price_unit", "source_quote_text",
    "price_usd_per_barrel"
)
QUANT = Decimal("0.00001")


def analyze(original: bytes, *, today: date | None = None) -> tuple[list[tuple], dict]:
    """Audit the authentic Excel source fields/units before outputting any facts."""
    try:
        import xlrd
    except ImportError as exc:
        raise RuntimeError("Install xlrd==2.0.1 to read the immutable EIA .xls") from exc
    today = today or date.today()
    if not original.startswith(OLE_SIGNATURE) or not 50000 < len(original) < 4_000_000:
        raise ValueError("Original EIA legacy XLS signature/byte size unexpected")
    digest = hashlib.sha256(original).hexdigest()
    book = xlrd.open_workbook(file_contents=original)
    if SOURCE_SHEET not in book.sheet_names():
        raise ValueError(f"Missing original EIA sheet {SOURCE_SHEET!r}")
    sheet = book.sheet_by_name(SOURCE_SHEET)
    if sheet.ncols != 2 or sheet.nrows < 9000:
        raise ValueError("Source EIA daily sheet unexpectedly small / changed columns")
    expected_title = "Europe Brent Spot Price FOB (Dollars per Barrel)"
    if (sheet.cell_value(0,1) != "Data 1: "+expected_title
            or sheet.row_values(1) != ["Sourcekey", SERIES_ID]
            or sheet.row_values(2) != ["Date", expected_title]):
        raise ValueError("EIA source headers, RBRTE series, or original units changed")
    if "Contents" in book.sheet_names():
        index = book.sheet_by_name("Contents")
        if (index.nrows < 7 or
                index.cell_value(2,1) != expected_title or
                index.cell_value(6,1) != SOURCE_SHEET):
            raise ValueError("EIA workbook contents contradict source identity")
    observations = []
    missing = []
    seen = set()
    last_day = None
    for i in range(3, sheet.nrows):
        raw_day = sheet.cell(i, 0)
        raw_price = sheet.cell(i, 1)
        if raw_day.ctype not in (xlrd.XL_CELL_DATE, xlrd.XL_CELL_NUMBER):
            raise ValueError(f"Invalid EIA source date cell at Excel row {i+1}")
        try:
            day = xlrd.xldate_as_datetime(raw_day.value, book.datemode).date()
        except (ValueError, TypeError) as exc:
            raise ValueError(f"Unreadable original EIA date at row {i+1}") from exc
        if day in seen:
            raise ValueError(f"Duplicate EIA original date: {day}")
        seen.add(day)
        if day < LOWER_BOUND or day > today:
            raise ValueError(f"Source date outside 1970-current period: {day}")
        if last_day and day <= last_day:
            raise ValueError("EIA original price dates must be strictly increasing")
        last_day = day
        if raw_price.ctype in (xlrd.XL_CELL_EMPTY, xlrd.XL_CELL_BLANK):
            missing.append(day.isoformat())
            continue
        if raw_price.ctype != xlrd.XL_CELL_NUMBER:
            raise ValueError(f"Non-numeric EIA Brent price at original Excel row {i+1}")
        source_text = str(raw_price.value)
        try:
            price = Decimal(source_text)
        except InvalidOperation as exc:
            raise ValueError(f"Uninterpretable EIA Brent cell: {day}") from exc
        if not price.is_finite() or not Decimal("0") < price < Decimal("1000"):
            raise ValueError(f"Invalid EIA Brent USD/barrel price at {day}: {price}")
        if price != price.quantize(QUANT):
            raise ValueError(f"Unexpected original source cell precision at {day}")
        observations.append((
            SOURCE_ID, digest, day.isoformat(), COMMODITY, CURRENCY, UNIT,
            source_text, format(price, ".5f")
        ))
    if len(observations) < 9000:
        raise ValueError("EIA original Brent history unexpectedly sparse")
    first, last = date.fromisoformat(observations[0][2]), date.fromisoformat(observations[-1][2])
    if not SOURCE_FIRST_DATE <= first <= date(1987, 6, 1):
        raise ValueError(f"Unexpected original Brent history start: {first}")
    # Freshness is judged relative to the IMMUTABLE vintage's acquisition date.
    # Comparing to today's date would break historical reproducibility in 2027+.
    snapshot_lag = (SOURCE_SNAPSHOT_DATE - last).days
    if snapshot_lag < 0 or snapshot_lag > 45:
        raise ValueError("Original EIA latest price is incompatible with its dated snapshot")
    counts = collections.Counter(r[2][:4] for r in observations)
    missing_years = set(range(1987, last.year + 1)) - {int(x) for x in counts}
    if missing_years:
        raise ValueError(f"Unexpectedly absent published EIA Brent years: {sorted(missing_years)}")
    report = {
        "stage": "S06 original-to-normalized; SQL certification recorded separately",
        "provider": "United States Energy Information Administration (EIA), primary original XLS",
        "source_id": SOURCE_ID,
        "series_id": SERIES_ID,
        "source_url": SOURCE_URL,
        "source_catalog_url": SOURCE_CATALOG_URL,
        "original_filename": RAW.name,
        "source_sha256": digest,
        "original_format": "BIFF8 XLS; original never modified",
        "original_sheet": SOURCE_SHEET,
        "requested_lower_bound": LOWER_BOUND.isoformat(),
        "snapshot_acquired_on": SOURCE_SNAPSHOT_DATE.isoformat(),
        "source_lag_at_acquisition_days": snapshot_lag,
        "provider_begins_after_lower_bound": True,
        "first_price_date": first.isoformat(),
        "last_price_date": last.isoformat(),
        "original_data_sheet_rows": sheet.nrows - 3,
        "valid_quotes": len(observations),
        "explicit_missing_value_rows": len(missing),
        "explicit_missing_dates": missing,
        "counts_by_year": dict(sorted(counts.items())),
        "unit_source": "USD per barrel; EIA Europe Brent Spot Price FOB",
        "reconstructed_pre_provider_rows": 0,
        "imputed_calendar_days": 0,
        "adjusted_source_values": 0,
        "source_numeric_cell_text_preserved": True,
        "as_of_warning": "An EIA observation date is not its exact release timestamp; avoid forecasting lookahead."
    }
    if len(observations) + len(missing) != sheet.nrows - 3:
        raise ValueError("Not all original EIA sheet rows were accounted for")
    return observations, report


def process(original: Path = RAW, output: Path = PROCESSED,
            *, today: date | None = None) -> dict:
    records, report = analyze(original.read_bytes(), today=today)
    output.mkdir(parents=True, exist_ok=True)
    with (output / "brent_usd_barrel_daily_all.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(FIELDS)
        writer.writerows(records)
    (output / "validation_report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=RAW)
    parser.add_argument("--output", type=Path, default=PROCESSED)
    args = parser.parse_args()
    print(json.dumps(process(args.raw, args.output), indent=2, ensure_ascii=False))
