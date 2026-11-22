#!/usr/bin/env python3
"""Full-source immutable Brent daily series (EIA as distributed by FRED).

All verifiably available FRED observations from 1970 or the provider's later
start to the last published quote. Missing FRED '.' observations are audited
and NEVER converted to a price, interpolated, or forward-filled.
"""
from __future__ import annotations

import argparse
import collections
import csv
import hashlib
import io
import json
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "fred_DCOILBRENTEU_2026-11-22.csv"
PROCESSED = HERE / "processed"
SOURCE_URL = (
    "https://fred.stlouisfed.org/graph/fredgraph.csv"
    "?id=DCOILBRENTEU&cosd=1970-01-01&coed=2026-11-22"
)
SOURCE_CATALOG_URL = "https://fred.stlouisfed.org/series/DCOILBRENTEU"
SOURCE_ID = "FUEL_MARKET__BRENT_CRUDE"
SERIES_ID = "DCOILBRENTEU"
COMMODITY = "BRENT_EUROPE"
CURRENCY = "USD"
UNIT = "USD/BBL"
LOWER_BOUND = date(1970, 1, 1)
SOURCE_FIRST_DATE = date(1987, 5, 20)
FIELDS = (
    "source_id", "source_snapshot_sha256", "price_date", "commodity_code",
    "quote_currency", "price_unit", "source_quote_text",
    "price_usd_per_barrel"
)
QUANT = Decimal("0.00001")


def analyze(original: bytes, *, today: date | None = None) -> tuple[list[tuple], dict]:
    today = today or date.today()
    if not 10000 < len(original) < 3_000_000:
        raise ValueError("Unexpected original FRED daily CSV byte size")
    digest = hashlib.sha256(original).hexdigest()
    try:
        text = original.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("FRED original must be a UTF-8 CSV") from exc
    parser = csv.DictReader(io.StringIO(text, newline=""))
    cols = parser.fieldnames
    if not cols or len(cols) != 2:
        raise ValueError(f"Unexpected FRED daily header: {cols}")
    date_col = cols[0]
    if date_col not in ("observation_date", "DATE") or cols[1] != SERIES_ID:
        raise ValueError(f"Incorrect Brent daily series/column header: {cols}")
    observations: list[tuple] = []
    missing: list[str] = []
    seen: set[date] = set()
    count = 0
    last = None
    for line in parser:
        if not line or not any(x for x in line.values() if x):
            continue
        count += 1
        if None in line and any(str(x).strip() for x in line[None]):
            raise ValueError(f"Unexpected CSV columns at source line {parser.line_num}")
        day_str = (line.get(date_col) or "").strip()
        try:
            day = date.fromisoformat(day_str)
        except ValueError as exc:
            raise ValueError(f"Invalid FRED date: {day_str!r}") from exc
        if day in seen:
            raise ValueError(f"Duplicate source date: {day}")
        seen.add(day)
        if day > today or day < LOWER_BOUND:
            raise ValueError(f"Source date outside requested historical period: {day}")
        if last is not None and day <= last:
            raise ValueError("FRED original rows must be chronologically ordered")
        last = day
        source_value = (line.get(SERIES_ID) or "").strip()
        if source_value in ("", "."):
            missing.append(day.isoformat())
            continue
        try:
            number = Decimal(source_value)
        except InvalidOperation as exc:
            raise ValueError(f"Invalid Brent original rate {source_value!r} on {day}") from exc
        if not number.is_finite() or not (Decimal("0") < number < Decimal("1000")):
            raise ValueError(f"Invalid Brent USD/barrel value {number} on {day}")
        if number != number.quantize(QUANT):
            raise ValueError(f"Unexpected Brent precision at {day}: {source_value}")
        observations.append((
            SOURCE_ID, digest, day.isoformat(), COMMODITY, CURRENCY, UNIT,
            source_value, format(number, ".5f")
        ))
    if count < 8000 or len(observations) < 8000:
        raise ValueError("Original historical daily Brent dataset unexpectedly sparse")
    if not SOURCE_FIRST_DATE <= date.fromisoformat(observations[0][2]) <= date(1987, 6, 1):
        raise ValueError("FRED Brent history must begin with the known 1987 series")
    if (today - date.fromisoformat(observations[-1][2])).days > 45:
        raise ValueError("Original FRED daily Brent file too stale for current snapshot")
    first_day, last_day = observations[0][2], observations[-1][2]
    report = {
        "stage": "S06 original-to-normalized; actual SQL certification separately tested",
        "provider": "EIA via Federal Reserve Bank of St. Louis FRED",
        "source_id": SOURCE_ID,
        "series_id": SERIES_ID,
        "source_url": SOURCE_URL,
        "original_filename": RAW.name,
        "source_sha256": digest,
        "requested_lower_bound": LOWER_BOUND.isoformat(),
        "provider_begins_after_lower_bound": True,
        "first_price_date": first_day,
        "last_price_date": last_day,
        "original_csv_rows": count,
        "valid_quotes": len(observations),
        "explicit_missing_value_rows": len(missing),
        "explicit_missing_dates": missing,
        "counts_by_year": dict(sorted(collections.Counter(x[2][:4] for x in observations).items())),
        "unit_source": "USD per barrel; EIA Brent Europe spot price FOB",
        "reconstructed_pre_provider_rows": 0,
        "imputed_calendar_days": 0,
        "adjusted_source_values": 0,
        "original_quote_representations_preserved": True,
        "as_of_warning": "A FRED observation date is not its release timestamp; avoid forecasting lookahead."
    }
    if report["valid_quotes"] + report["explicit_missing_value_rows"] != report["original_csv_rows"]:
        raise ValueError("Unaccounted source rows")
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
