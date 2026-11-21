#!/usr/bin/env python3
"""Acquire/normalize the official MASE national weekly retail-price report.

No third-party dependencies. Immutable raw JSON, exact SHA-256, strict product
selection, ISO-week coverage and deterministic CSV output. Does not use SQL.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import urllib.request
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE_URL = "https://sisen.mase.gov.it/dgsaie/api/v1/weekly-prices/report/export?format=JSON&lang=it"
RAW_NAME = "raw/mase_weekly_prices_2026-11-21.json"
RAW_FILE = HERE / RAW_NAME
OUT = HERE / "processed"
SOURCE_ID = "FUEL_MARKET__MASE_WEEKLY_PRICES"
FUELS = (("BENZINA", "petrol", 1), ("GASOLIO_AUTO", "diesel", 2))
FIELDS = ["date", "report_date", "country_code", "frequency", "fuel_type",
          "product_code", "service_mode", "retail_price_eur_l",
          "net_price_eur_l", "vat_eur_l", "excise_eur_l", "source_id"]
THOUSAND = Decimal(1000)


def to_date(value: object) -> date:
    if not isinstance(value, str):
        raise ValueError("DATA_RILEVAZIONE is not a string")
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return date.fromisoformat(value)
    if re.fullmatch(r"\d{2}/\d{2}/\d{4}", value):
        return datetime.strptime(value, "%d/%m/%Y").date()
    raise ValueError(f"Unsupported weekly date: {value!r}")


def to_price(value: object, source_key: str) -> str:
    if value is None or value == "":
        raise ValueError(f"Missing reported price at {source_key}")
    try:
        n = Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"Invalid reported price at {source_key}: {value!r}") from exc
    if not n.is_finite() or not Decimal("300") < n < Decimal("4000"):
        raise ValueError(f"Out-of-range reported price at {source_key}: {value!r}")
    return str((n / THOUSAND).quantize(Decimal("0.00001")))


def analyze(raw_bytes: bytes, *, study_start: int = 2019,
            study_end: int = 2025, strict_study: bool = False) -> tuple[list[dict], list[dict], dict]:
    if study_start > study_end:
        raise ValueError("Invalid study period")
    original = json.loads(raw_bytes)
    if not isinstance(original, list) or not original:
        raise ValueError("Expected nonempty list of weekly report records")

    results: list[dict] = []
    seen = set()
    report_dates = set()
    calendar_weeks = set()
    original_by_week = {}
    duplicate_reports = []
    source_fields = set()
    date_gaps = []
    dates = []
    for i, item in enumerate(original):
        if not isinstance(item, dict):
            raise ValueError(f"Expected JSON object at row {i}")
        source_fields.update(item)
        if not all(k in item for k in ("DATA_RILEVAZIONE", "BENZINA", "GASOLIO_AUTO")):
            raise ValueError(f"Missing price/date field at source row {i}")
        rd = to_date(item["DATA_RILEVAZIONE"])
        if rd in report_dates:
            raise ValueError(f"Duplicate source report date: {rd}")
        report_dates.add(rd)
        dates.append(rd)
        # The regular reporting day is Monday: prices describe the previous week.
        # A 2006 holiday produced a redundant Tuesday report. The single
        # 2023-01-01 Sunday row labels a week END rather than its next Monday
        # report date; map it to 2022-12-26. No raw date/value is altered.
        if rd.weekday() in (0, 1):
            week_start = rd - timedelta(days=rd.weekday() + 7)
        elif rd.isoformat() == "2023-01-01":
            week_start = rd - timedelta(days=6)
        else:
            raise ValueError(f"Unreviewed nonstandard weekly reporting date: {rd}")
        if week_start in calendar_weeks:
            previous = original_by_week[week_start]
            same_fuels = all(
                str(item[f]) == str(previous[f]) for f, _, _ in FUELS
            )
            if not same_fuels:
                raise ValueError(f"Conflicting duplicate effective reference week: {week_start}")
            duplicate_reports.append({
                "effective_week_start": week_start.isoformat(),
                "first_report_date": previous["DATA_RILEVAZIONE"],
                "duplicate_report_date": rd.isoformat(),
                "prices_equal_for_petrol_diesel": True,
                "all_source_fields_equal": all(
                    item.get(k) == previous.get(k)
                    for k in set(item) | set(previous) if k != "DATA_RILEVAZIONE"
                ),
            })
            continue
        calendar_weeks.add(week_start)
        original_by_week[week_start] = item
        for source_field, fuel, code in FUELS:
            key = (rd.isoformat(), fuel)
            if key in seen:
                raise ValueError(f"Duplicate source row: {key}")
            seen.add(key)
            price = to_price(item[source_field], f"{rd}:{source_field}")
            results.append({
                "date": week_start.isoformat(),
                "report_date": rd.isoformat(),
                "country_code": "IT",
                "frequency": "week",
                "fuel_type": fuel,
                "product_code": str(code),
                "service_mode": "self_service",
                "retail_price_eur_l": price,
                "net_price_eur_l": "",
                "vat_eur_l": "",
                "excise_eur_l": "",
                "source_id": SOURCE_ID,
            })

    if strict_study and (min(dates).year > 2005 or max(dates).year < study_end):
        raise ValueError("Insufficient historical/reporting date coverage")
    if len(dates) < 1000 and strict_study:
        raise ValueError(f"Short official history: {len(dates)} weeks")
    for a, b in zip(sorted(calendar_weeks), sorted(calendar_weeks)[1:]):
        if (b - a).days != 7:
            date_gaps.append({"after_report_date": a.isoformat(), "before_report_date": b.isoformat(),
                              "gap_days": (b-a).days})

    results.sort(key=lambda r: (r["date"], r["product_code"]))
    study = [r for r in results if study_start <= int(r["date"][:4]) <= study_end]
    expected_dates = set()
    cursor = date(study_start, 1, 1)
    cursor += timedelta(days=(7-cursor.weekday()) % 7)
    stop = date(study_end, 12, 31)
    while cursor <= stop:
        expected_dates.add(cursor.isoformat())
        cursor += timedelta(days=7)
    actual_date_set = {r["date"] for r in study if r["fuel_type"] == "petrol"}
    missing_study = sorted(expected_dates-actual_date_set)
    if strict_study and missing_study:
        raise ValueError(f"Missing {len(missing_study)} study weeks: {missing_study[:8]}")

    report = {
        "source_url": SOURCE_URL, "source_file": Path(RAW_NAME).name,
        "source_sha256": hashlib.sha256(raw_bytes).hexdigest(),
        "source_row_count": len(original),
        "original_field_names": sorted(source_fields),
        "source_reporting_period": {"first": min(dates).isoformat(), "last": max(dates).isoformat()},
        "report_weekdays": dict(sorted(Counter(d.strftime("%A") for d in dates).items())),
        "nonstandard_report_dates": [d.isoformat() for d in dates if d.weekday() != 0],
        "normalized_week_period": {"first": results[0]["date"], "last": results[-1]["date"]},
        "normalized_rows": len(results),
        "study_window": {"start_year": study_start, "end_year": study_end,
                         "expected_weeks": len(expected_dates),
                         "actual_weeks": len(actual_date_set),
                         "expected_rows": len(expected_dates)*2,
                         "actual_rows": len(study),
                         "missing_weeks": missing_study},
        "nonweekly_gaps": date_gaps,
        "duplicate_effective_week_reports": duplicate_reports,
        "price_components": "gross prices only; net/VAT/excise not in report export",
        "note": ("Regular DATA_RILEVAZIONE is Monday for the previous Mon-Sun price; "
                 "the duplicate 2006-05-02 holiday report is excluded from derived rows, "
                 "and the source's 2023-01-01 Sunday date denotes a week ending Sunday. "
                 "Missing source weeks remain NULL/missing, never imputed. "
                 "Do not treat this as a known-at-week-start covariate.")
    }
    return results, study, report


def fetch() -> bytes:
    request = urllib.request.Request(
        SOURCE_URL, headers={"Accept": "application/json", "User-Agent": "WDS-POLIMI-Research/1.0"}
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        if response.status != 200:
            raise ValueError(f"MASE endpoint HTTP {response.status}")
        return response.read()


def write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--fetch", action="store_true", help="Acquire official JSON and save snapshot")
    p.add_argument("--raw", type=Path, default=RAW_FILE)
    p.add_argument("--output", type=Path, default=OUT)
    p.add_argument("--strict-study", action="store_true", help="Require every 2019-2025 Monday week to exist")
    args = p.parse_args()
    raw_bytes = fetch() if args.fetch else args.raw.read_bytes()
    all_rows, study_rows, report = analyze(raw_bytes, strict_study=args.strict_study)
    if args.fetch:
        args.raw.parent.mkdir(parents=True, exist_ok=True)
        args.raw.write_bytes(raw_bytes)
    args.output.mkdir(parents=True, exist_ok=True)
    write_csv(args.output / "fuel_prices_weekly_all.csv", all_rows)
    write_csv(args.output / "fuel_prices_weekly_2019_2025.csv", study_rows)
    report["generated_at_utc"] = datetime.now(timezone.utc).isoformat()
    (args.output / "validation_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Weekly MASE OK: {len(all_rows)} rows; study={len(study_rows)} "
          f"({report['study_window']['actual_weeks']} weeks); source "
          f"{report['source_reporting_period']['first']}–{report['source_reporting_period']['last']}")
    print("SHA-256", report["source_sha256"], "gaps", len(report["nonweekly_gaps"]))
    print("FIELDS", ",".join(report["original_field_names"]))
    print("WARNINGS", "missing study weeks:",len(report["study_window"]["missing_weeks"]),
          "duplicate effective week reports:",len(report["duplicate_effective_week_reports"]))


if __name__ == "__main__":
    main()
