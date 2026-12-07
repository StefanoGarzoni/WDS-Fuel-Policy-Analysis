#!/usr/bin/env python3
"""ECB EUR/USD full-source processing. Raw official ZIP preserved byte-for-byte.

The common project lower boundary is 1970-01-01; official EUR reference rates
start in 1999. No artificial pre-source values, weekends, or holidays are made.
The immutable raw snapshot is downloaded by the dedicated acquisition workflow.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import zipfile
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_EVEN
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "ecb_eurofxref_hist_2026-11-22.zip"
OUT = HERE / "processed"
SOURCE_ID = "FUEL_MARKET__ECB_FX"
SOURCE_URL = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.zip"
START_BOUND = date(1970, 1, 1)
FROZEN_SNAPSHOT_DATE = date(2026, 11, 22)
FROZEN_SNAPSHOT_SHA256 = "e9eb14dc6b891d182675809374bcc34f2afb3418d1142a3e05fa0bd13637804e"
RATE_QUANT = Decimal("0.0000000001")
INVERSE_QUANT = Decimal("0.00000000000001")
FIELDS = ["source_id", "source_snapshot_sha256", "quote_date",
          "base_currency", "quote_currency", "usd_per_eur", "eur_per_usd"]


def parse_zip(original: bytes, *, today: date | None = None) -> tuple[list[tuple], dict]:
    """Read one official CSV inside ZIP; reject ambiguity/invalid USD rate."""
    if len(original) > 12_000_000 or not original:
        raise ValueError("ECB original ZIP invalid size")
    digest = hashlib.sha256(original).hexdigest()
    # The certified immutable vintage must replay against acquisition day.
    # Unrecognized inputs retain the current-day freshness guard.
    if today is None:
        today = FROZEN_SNAPSHOT_DATE if digest == FROZEN_SNAPSHOT_SHA256 else date.today()
    with zipfile.ZipFile(io.BytesIO(original)) as zipf:
        members = [m for m in zipf.infolist() if m.filename.lower().endswith(".csv") and not m.is_dir()]
        if len(members) != 1:
            raise ValueError(f"Expected one original ECB CSV, found {len(members)}")
        if members[0].file_size > 32_000_000:
            raise ValueError("ECB uncompressed CSV exceeds safety cap")
        with zipf.open(members[0]) as source:
            content = source.read(32_000_001)
    if len(content) > 32_000_000:
        raise ValueError("ECB CSV too large")
    stream = io.StringIO(content.decode("utf-8-sig"), newline="")
    reader = csv.DictReader(stream, skipinitialspace=True)
    if not reader.fieldnames:
        raise ValueError("Missing ECB source header")
    header = [str(col).strip() for col in reader.fieldnames]
    if "Date" not in header or "USD" not in header:
        raise ValueError(f"Missing Date or USD ECB source column: {header[:8]}")
    if len(header) != len(set(header)):
        raise ValueError("Ambiguous duplicate ECB CSV columns")
    parsed = []
    seen = set()
    raw_rows = 0
    for row in reader:
        if not row or not any((v or "").strip() for v in row.values() if isinstance(v, str)):
            continue
        raw_rows += 1
        if None in row and any((x or "").strip() for x in row[None]):
            raise ValueError(f"Unexpected nonempty trailing CSV values at line {reader.line_num}")
        values = {str(k).strip(): (v or "").strip() for k, v in row.items() if k is not None}
        try:
            day = date.fromisoformat(values["Date"])
        except (KeyError, ValueError) as e:
            raise ValueError(f"Invalid ECB reference date on source line {reader.line_num}") from e
        if day in seen:
            raise ValueError(f"Duplicate ECB quote date: {day}")
        seen.add(day)
        if day > today:
            raise ValueError("Future ECB quote date in raw source")
        if day < START_BOUND:
            continue
        rate_s = values.get("USD", "")
        if rate_s.upper() in {"N/A", "NA", ""}:
            raise ValueError(f"Missing USD reference rate on ECB date {day}")
        try:
            amount = Decimal(rate_s)
        except InvalidOperation as e:
            raise ValueError(f"Invalid ECB USD value {rate_s!r} on {day}") from e
        if not amount.is_finite() or not (Decimal("0.1") < amount < Decimal("10")):
            raise ValueError(f"Implausible ECB USD per EUR on {day}: {amount}")
        rate = amount.quantize(RATE_QUANT)
        if amount != rate:
            raise ValueError(f"ECB precision exceeds canonical rate precision: {day}")
        inverse = (Decimal(1) / amount).quantize(INVERSE_QUANT, rounding=ROUND_HALF_EVEN)
        parsed.append((day, rate, inverse))
    parsed.sort(key=lambda x: x[0])
    if len(parsed) < 6000:
        raise ValueError("ECB original history unexpectedly short")
    if not date(1999, 1, 4) <= parsed[0][0] <= date(1999, 1, 15):
        raise ValueError("ECB historical start does not match documented Euro-era coverage")
    if (today - parsed[-1][0]).days > 10:
        raise ValueError("ECB original snapshot stale relative to download date")
    records = [(SOURCE_ID, digest, d.isoformat(), "EUR", "USD",
                format(a, ".10f"), format(b, ".14f")) for d, a, b in parsed]
    summary = {
        "status": "source_verified_normalized; SQL and certification are separate",
        "source_file": RAW.name,
        "source_url": SOURCE_URL,
        "source_sha256": digest,
        "original_csv_member": members[0].filename,
        "original_csv_rows": raw_rows,
        "normalized_rows": len(records),
        "quote_start": parsed[0][0].isoformat(),
        "quote_end": parsed[-1][0].isoformat(),
        "research_lower_bound": START_BOUND.isoformat(),
        "source_limited_before_first_quote": True,
        "missing_calendar_days_are_not_imputed": True,
        "quote_direction": "1 EUR equals USD amount; EUR per USD is a derived inverse",
        "raw_no_corrections": True,
        "year_counts": {str(y): count for y, count in sorted(__import__("collections").Counter(d.year for d, _, _ in parsed).items())}
    }
    return records, summary


def run(raw: Path = RAW, output: Path = OUT, *, today: date | None = None) -> dict:
    source = raw.read_bytes()
    records, summary = parse_zip(source, today=today)
    output.mkdir(parents=True, exist_ok=True)
    target = output / "ecb_usd_eur_daily_all.csv"
    with target.open("w", encoding="utf-8", newline="") as fp:
        writer = csv.writer(fp, lineterminator="\n")
        writer.writerow(FIELDS)
        writer.writerows(records)
    (output / "validation_report.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=RAW)
    parser.add_argument("--output", type=Path, default=OUT)
    args = parser.parse_args()
    print(json.dumps(run(args.raw, args.output), indent=2))
