#!/usr/bin/env python3
"""Normalize and validate the original MASE JSON without modifying source files.

Outputs:
  processed/fuel_prices_monthly_all.csv
  processed/fuel_prices_monthly_2019_2025.csv
  processed/validation_report.json
  processed/validation_report.md

Only calendar months (1-12) and fuel codes 1 (petrol) / 2 (diesel)
are exported. All other source rows are audited but remain in raw JSON.
Requires Python 3.10+; no third-party dependencies or SQL Server.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_SOURCE = HERE / "raw" / "prezzi_carburanti_mensili_dati_completi_dal_1996_a_20261118.json"
DEFAULT_OUTPUT = HERE / "processed"
DEFAULT_CORRECTIONS = HERE / "corrections.json"
CODES = {1: ("petrol", "Benzina"), 2: ("diesel", "Gasolio auto")}
AMOUNT_FIELDS = ("PREZZO", "NETTO", "IVA", "ACCISA")
REQUIRED = {"ANNO", "CODICE_MESE", "NOME_MESE", "CODICE_PRODOTTO", "NOME_PRODOTTO", *AMOUNT_FIELDS}
SCALE = Decimal("1000")  # MASE values: EUR per 1,000 litres
TOLERANCE = Decimal("0.05")  # original units, EUR / 1,000 L
COLUMNS = [
    "date", "country_code", "frequency", "fuel_type", "product_code",
    "service_mode", "retail_price_eur_l", "net_price_eur_l",
    "vat_eur_l", "excise_eur_l", "source_id",
]


def parse_amount(value: object, field: str, key: str) -> Decimal:
    try:
        number = Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"{key}: invalid {field}={value!r}") from exc
    if not number.is_finite() or number < 0:
        raise ValueError(f"{key}: negative or non-finite {field}={value!r}")
    return number


def converted(value: Decimal) -> str:
    # Use strings, not floating-point, to avoid rounding drift.
    return str((value / SCALE).quantize(Decimal("0.00001")))


def load_corrections(path: Path) -> dict[tuple[int, int, int], dict]:
    """Load only independently verified corrections, rejecting ambiguous entries."""
    payload = json.loads(path.read_text(encoding="utf-8"))
    corrections = {}
    for item in payload.get("corrections", []):
        if item["status"] != "verified_external_source" or not item.get("evidence_url"):
            raise ValueError(f"Correction not verified: {item.get('id')}")
        k = item["key"]
        key = int(k["year"]), int(k["month"]), int(k["product_code"])
        if key in corrections:
            raise ValueError(f"Duplicate correction: {key}")
        if item["field"] not in AMOUNT_FIELDS:
            raise ValueError(f"Invalid correction field: {item['field']}")
        corrections[key] = item
    return corrections


def analyze(
    source: Path, start_year: int, end_year: int,
    corrections_path: Path = DEFAULT_CORRECTIONS,
) -> tuple[list[dict], list[dict], dict]:
    if start_year > end_year:
        raise ValueError("Study start year must not exceed end year")
    raw_bytes = source.read_bytes()
    records = json.loads(raw_bytes)
    if not isinstance(records, list):
        raise ValueError("Expected a JSON list of source records")

    verified = load_corrections(corrections_path)
    applied: list[dict] = []
    all_keys: set[tuple[int, int, int]] = set()
    monthly_keys: set[tuple[int, int, int]] = set()
    all_rows: list[dict] = []
    anomalies: list[dict] = []
    summary_counts = Counter()
    ignored = Counter()

    for index, rec in enumerate(records):
        if not isinstance(rec, dict) or REQUIRED - rec.keys():
            raise ValueError(f"Row {index}: missing required fields {sorted(REQUIRED - rec.keys()) if isinstance(rec, dict) else 'not a dict'}")

        year = int(rec["ANNO"])
        month = int(rec["CODICE_MESE"])
        product = int(rec["CODICE_PRODOTTO"])
        key = (year, month, product)
        if year < 1900 or not 1 <= month <= 17:
            raise ValueError(f"Row {index}: invalid period {key}")
        if key in all_keys:
            raise ValueError(f"Row {index}: duplicate source key {key}")
        all_keys.add(key)

        amounts = {col: parse_amount(rec[col], col, str(key)) for col in AMOUNT_FIELDS}
        delta = amounts["PREZZO"] - amounts["NETTO"] - amounts["IVA"] - amounts["ACCISA"]
        if abs(delta) > TOLERANCE:
            anomalies.append({
                "year": year, "period_code": month, "product_code": product,
                "product_name": rec["NOME_PRODOTTO"],
                "difference_original_eur_per_1000l": str(delta),
            })

        if key in verified:
            correction = verified[key]
            field = correction["field"]
            expected = Decimal(correction["original_value"])
            replacement = Decimal(correction["corrected_value"])
            if amounts[field] != expected:
                raise ValueError(f"Correction refused for {key}: expected {expected}, got {amounts[field]}")
            amounts[field] = replacement
            delta_after = (
                amounts["PREZZO"] - amounts["NETTO"] -
                amounts["IVA"] - amounts["ACCISA"]
            )
            if abs(delta_after) > TOLERANCE:
                raise ValueError(f"Corrected row {key} still fails component arithmetic")
            applied.append({
                "id": correction["id"], "key": list(key),
                "field": field, "original": str(expected),
                "corrected": str(replacement), "evidence_url": correction["evidence_url"]
            })

        summary_counts[str(product) + ": " + str(rec["NOME_PRODOTTO"])] += 1
        if month > 12:
            ignored["annual_or_quarterly_summaries"] += 1
            continue
        if product not in CODES:
            ignored["other_products_monthly"] += 1
            continue

        if rec["NOME_PRODOTTO"] != CODES[product][1]:
            raise ValueError(f"Row {index}: product label mismatch {key}")
        if key in monthly_keys:
            raise ValueError(f"Duplicate exported monthly record {key}")
        monthly_keys.add(key)

        all_rows.append({
            "date": date(year, month, 1).isoformat(),
            "country_code": "IT",
            "frequency": "month",
            "fuel_type": CODES[product][0],
            "product_code": str(product),
            "service_mode": "self_service",
            "retail_price_eur_l": converted(amounts["PREZZO"]),
            "net_price_eur_l": converted(amounts["NETTO"]),
            "vat_eur_l": converted(amounts["IVA"]),
            "excise_eur_l": converted(amounts["ACCISA"]),
            "source_id": "MASE_MONTHLY_FUEL_PRICES",
        })

    all_rows.sort(key=lambda row: (row["date"], int(row["product_code"])))
    study = [r for r in all_rows if start_year <= int(r["date"][:4]) <= end_year]
    missing = [
        {"year": y, "month": m, "fuel_type": fuel}
        for y in range(start_year, end_year + 1)
        for m in range(1, 13)
        for fuel in CODES
        if (y, m, fuel) not in monthly_keys
    ]
    corrected_keys = {tuple(item["key"]) for item in applied}
    unresolved = [
        a for a in anomalies
        if (a["year"], a["period_code"], a["product_code"]) not in corrected_keys
    ]
    study_anomalies = [
        a for a in unresolved
        if start_year <= a["year"] <= end_year
        and a["period_code"] <= 12 and a["product_code"] in CODES
    ]
    if missing or study_anomalies:
        raise ValueError(
            f"Study-window validation failed: {len(missing)} missing months, "
            f"{len(study_anomalies)} price decomposition anomalies. "
            f"Missing examples={missing[:5]}, anomaly examples={study_anomalies[:5]}"
        )

    year_fuel_counts = defaultdict(lambda: Counter())
    for r in all_rows:
        year_fuel_counts[r["date"][:4]][r["fuel_type"]] += 1
    counts = {
        year: dict(sorted(vals.items())) for year, vals in sorted(year_fuel_counts.items())
    }
    report = {
        "status": "study_window_validated_with_historical_warnings" if anomalies else "validated",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_file": source.name,
        "source_sha256": hashlib.sha256(raw_bytes).hexdigest(),
        "source_row_count": len(records),
        "source_product_counts": dict(sorted(summary_counts.items())),
        "exported_monthly_petrol_diesel_rows": len(all_rows),
        "excluded_from_export": dict(ignored),
        "study_window": {
            "start_year": start_year, "end_year": end_year,
            "expected_rows": (end_year - start_year + 1) * 12 * len(CODES),
            "actual_rows": len(study),
            "missing_months": missing,
            "arithmetic_anomalies": study_anomalies,
        },
        "monthly_rows_by_year_and_fuel": counts,
        "whole_source_arithmetic_tolerance_eur_per_1000l": str(TOLERANCE),
        "whole_source_arithmetic_anomalies": anomalies,
        "applied_verified_corrections": applied,
        "unresolved_source_discrepancies": unresolved,
        "correction_manifest_name": corrections_path.name,
        "notes": [
            "Raw source is preserved; only independently verified manifest corrections are applied to derived exports.",
            "MASE original numeric values are divided by 1000 to obtain EUR/litre.",
            "Source month codes 13-17 are summaries, excluded from monthly exports.",
            "2026 is partial; only the completed 2019-2025 window is used for the core study.",
            "Monthly values must not be mixed with weekly observations as if independent.",
            "No SQL database writes occur in this pipeline.",
        ],
    }
    return all_rows, study, report


def write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def markdown_report(report: dict) -> str:
    window = report["study_window"]
    lines = [
        "# MASE Monthly Fuel Prices — Data Quality Report",
        "",
        f"- Status: **{report['status']}**",
        f"- Source SHA-256: `{report['source_sha256']}`",
        f"- Source records: **{report['source_row_count']}**",
        f"- Monthly petrol/diesel records: **{report['exported_monthly_petrol_diesel_rows']}**",
        f"- Study window: **{window['start_year']}–{window['end_year']}**, "
        f"**{window['actual_rows']} / {window['expected_rows']}** expected rows",
        f"- Missing study-window months: **{len(window['missing_months'])}**",
        f"- Study-window arithmetic anomalies: **{len(window['arithmetic_anomalies'])}**",
        f"- Whole-source arithmetic anomalies: **{len(report['whole_source_arithmetic_anomalies'])}**",
        "",
        "## Monthly coverage (petrol / diesel)",
        "",
        "| Year | Petrol | Diesel |",
        "| --- | ---: | ---: |",
    ]
    for year, fuels in report["monthly_rows_by_year_and_fuel"].items():
        lines.append(f"| {year} | {fuels.get('petrol', 0)} | {fuels.get('diesel', 0)} |")
    lines.extend(["", "## Source arithmetic discrepancies", "",
                  "Tolerance: 0.05 in original EUR/1,000 L units.",
                  "", "| Year | Period code | Product | Delta (EUR/1,000 L) |",
                  "| --- | ---: | --- | ---: |"])
    for a in report["whole_source_arithmetic_anomalies"]:
        lines.append(f"| {a['year']} | {a['period_code']} | {a['product_name']} "
                     f"| {a['difference_original_eur_per_1000l']} |")
    if not report["whole_source_arithmetic_anomalies"]:
        lines.append("| None | — | — | — |")
    lines.extend(["", "## Corrections and open issues", "",
                  f"Verified corrections applied: **{len(report['applied_verified_corrections'])}**",
                  f"Source discrepancies still unresolved: **{len(report['unresolved_source_discrepancies'])}**",
                  "See DISCREPANCIES.md for verification and source URLs.",
                  "", "## Interpretation", "",
                  "The study window passes structural completeness and decomposition checks.",
                  "The entire historical source contains the discrepancies above; none were silently corrected.",
                  "For forecasting, retain only information published at or before each forecast origin.",
                  ""])
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--start-year", type=int, default=2019)
    parser.add_argument("--end-year", type=int, default=2025)
    parser.add_argument("--corrections", type=Path, default=DEFAULT_CORRECTIONS)
    args = parser.parse_args()

    all_rows, study_rows, report = analyze(args.input, args.start_year, args.end_year, args.corrections)
    args.output.mkdir(parents=True, exist_ok=True)
    write_csv(args.output / "fuel_prices_monthly_all.csv", all_rows)
    write_csv(args.output / f"fuel_prices_monthly_{args.start_year}_{args.end_year}.csv", study_rows)
    (args.output / "validation_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (args.output / "validation_report.md").write_text(markdown_report(report), encoding="utf-8")
    print(
        f"OK — {len(all_rows)} monthly rows total; {len(study_rows)} study rows; "
        f"{len(report['whole_source_arithmetic_anomalies'])} historical warnings. "
        f"Outputs: {args.output}"
    )


if __name__ == "__main__":
    main()
