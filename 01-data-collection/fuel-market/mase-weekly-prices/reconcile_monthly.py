#!/usr/bin/env python3
"""Reconcile MASE weekly observed prices against calendar-day-weighted official monthly data.

Never fills absent weekly observations, never changes either official source.
Standard-library only. Run from any working directory.
"""
from __future__ import annotations

import argparse
import calendar
import csv
import json
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

HERE = Path(__file__).resolve().parent
MONTHLY = HERE.parent / "mase-monthly-prices" / "processed" / "fuel_prices_monthly_2019_2025.csv"
WEEKLY = HERE / "processed" / "fuel_prices_weekly_all.csv"
OUTPUT = HERE / "processed" / "monthly_reconciliation.json"
TOLERANCE = Decimal("0.00003")


def read_rows(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def compare(weekly_path: Path = WEEKLY, monthly_path: Path = MONTHLY) -> dict:
    weeks = {}
    for row in read_rows(weekly_path):
        key = (row["date"], row["fuel_type"])
        if key in weeks:
            raise ValueError(f"Duplicate weekly key: {key}")
        weeks[key] = Decimal(row["retail_price_eur_l"])

    comparisons = []
    for row in read_rows(monthly_path):
        start = date.fromisoformat(row["date"])
        days_in_month = calendar.monthrange(start.year, start.month)[1]
        fuel = row["fuel_type"]
        observed = Decimal(row["retail_price_eur_l"])
        prices = []
        missing = set()
        for day in range(1, days_in_month + 1):
            current = date(start.year, start.month, day)
            monday = current - timedelta(days=current.weekday())
            week_label = monday.isoformat()
            value = weeks.get((week_label, fuel))
            if value is None:
                missing.add(week_label)
            else:
                prices.append(value)
        derived = None
        diff = None
        if not missing:
            derived = (sum(prices) / Decimal(days_in_month)).quantize(
                Decimal("0.00001"), rounding=ROUND_HALF_UP
            )
            diff = derived - observed
        comparisons.append({
            "month": start.isoformat(), "fuel_type": fuel,
            "official_monthly_eur_l": str(observed),
            "weekly_day_weighted_eur_l": str(derived) if derived is not None else None,
            "difference_eur_l": str(diff) if diff is not None else None,
            "missing_reference_weeks": sorted(missing),
            "within_tolerance": abs(diff) <= TOLERANCE if diff is not None else None,
        })
    all_comp = [x for x in comparisons if x["within_tolerance"] is not None]
    problems = [x for x in all_comp if not x["within_tolerance"]]
    incompletes = [x for x in comparisons if x["within_tolerance"] is None]
    report = {
        "method": "Calendar-day weighted weekly prices (Mon–Sun) versus published monthly retail price, no imputation",
        "tolerance_eur_l": str(TOLERANCE),
        "monthly_pairs": len(comparisons),
        "comparable_pairs": len(all_comp),
        "within_tolerance_pairs": len(all_comp) - len(problems),
        "methodological_differences": problems,
        "not_comparable_missing_weeks": incompletes,
    }
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, default=OUTPUT)
    p.add_argument("--verify-known-pattern", action="store_true")
    args = p.parse_args()
    rep = compare()
    if args.verify_known_pattern:
        months = {(x["month"], x["fuel_type"]) for x in rep["methodological_differences"]}
        expected = {("2023-01-01", "petrol"), ("2023-01-01", "diesel"),
                    ("2025-12-01", "petrol"), ("2025-12-01", "diesel")}
        if (rep["comparable_pairs"] != 166 or rep["within_tolerance_pairs"] != 162
                or months != expected or len(rep["not_comparable_missing_weeks"]) != 2):
            raise ValueError("Monthly comparison exceptions changed: investigate before publication")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(rep, ensure_ascii=False, indent=2)+"\n",
                           encoding="utf-8")
    print("Reconciliation:", rep["within_tolerance_pairs"], "/", rep["comparable_pairs"],
          "comparable monthly pairs within tolerance;",
          len(rep["not_comparable_missing_weeks"]), "pairs blocked by source missing weeks")


if __name__ == "__main__":
    main()
