#!/usr/bin/env python3
"""S04 aggregate year-of-original-quarter evidence without inventing missing prices.

Requires independently audited quarter JSONs and verifies each archive SHA
against the authoritative GitHub Releases manifest. This is NOT S09.
"""
from __future__ import annotations
import argparse
import json
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
MANIFEST = HERE.parent / "mimit-station-prices" / "manifest" / "github_release_assets.json"
REPORTS = HERE / "processed"


def summarize(year: int, report_dir: Path = REPORTS, manifest_path: Path = MANIFEST):
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))["assets"]
    quarter_count = 3 if year == 2026 else 4
    if year < 2015 or year > 2026:
        raise ValueError("Historical years limited to 2015–2026")
    total = {"registry_daily_files": 0, "price_daily_files": 0,
             "registry_rows": 0, "price_rows": 0,
             "price_rows_joinable_same_day": 0,
             "price_rows_without_same_day_registry": 0}
    quarters, bad_price_days, calendar_coverage = [], [], []
    geo_missing = geo_out = 0
    quality = {
        "malformed_registry_raw_rows": 0,
        "invalid_registry_station_id_rows": 0,
        "duplicate_registry_station_day_keys": 0,
        "malformed_price_raw_rows": 0,
        "invalid_price_station_id_rows": 0,
    }
    quality_source_keys = {
        "malformed_registry_raw_rows": "malformed_registry_rows",
        "invalid_registry_station_id_rows": "invalid_station_id_rows",
        "duplicate_registry_station_day_keys": "duplicate_station_per_day",
        "malformed_price_raw_rows": "malformed_price_rows",
        "invalid_price_station_id_rows": "invalid_price_station_ids",
    }
    for q in range(1, quarter_count + 1):
        path = report_dir / f"{year}_Q{q}_price_registry_join.json"
        report = json.loads(path.read_text(encoding="utf-8"))
        for kind, key in (("prezzi","prices"),("anagrafica","anagrafica")):
            source = [a for a in manifest if int(a["year"]) == year
                      and int(a["quarter"]) == q and a["kind"] == kind]
            if len(source) != 1 or report["source_archive_sha256"][key] != source[0]["sha256"]:
                raise ValueError(f"Profile source does not match exact archived {year} Q{q} {kind}")
        counts = report["counts"]
        if counts["price_rows"] != (
            counts["price_rows_joinable_same_day"]
            + counts["price_rows_without_same_day_registry"]
            + counts.get("malformed_price_rows", 0)
            + counts.get("invalid_price_station_ids", 0)
        ):
            raise ValueError(f"Original price rows not fully accounted for in {path}")
        if counts["registry_rows"] < (
            counts.get("malformed_registry_rows", 0)
            + counts.get("invalid_station_id_rows", 0)
        ):
            raise ValueError(f"Registry raw rows not fully accounted for in {path}")
        for key in total:
            total[key] += counts.get(key, 0)
        for dest, source in quality_source_keys.items():
            quality[dest] += counts.get(source, 0)
        bad = report.get("price_days_without_usable_records", [])
        if report.get("calendar_quarter_coverage") is not None:
            calendar_coverage.append({"quarter": q, **report["calendar_quarter_coverage"]})
        if len(bad) > counts.get("price_metadata_only_files", 0):
            raise ValueError(f"Unaccounted original metadata-only source days in {path}")
        if not set(bad).issubset(set(report.get("unparseable_price_members", {}))):
            raise ValueError(f"Missing metadata-only source member details in {path}")
        bad_price_days.extend(bad)
        geo_missing += report["invalid_or_missing_coordinate_rows"]
        geo_out += report["out_of_italian_bounding_box_coordinate_rows"]
        quarters.append({
            "quarter": q, "registry_archive_sha256": report["source_archive_sha256"]["anagrafica"],
            "price_archive_sha256": report["source_archive_sha256"]["prices"],
            "registry_days": counts["registry_daily_files"],
            "price_file_days": counts["price_daily_files"],
            "price_usable_days": counts["price_daily_files"] - len(bad),
            "registry_rows": counts["registry_rows"],
            "price_rows": counts["price_rows"],
            "joined_price_rows": counts["price_rows_joinable_same_day"],
            "unmatched_price_rows": counts["price_rows_without_same_day_registry"],
            "metadata_only_price_days": bad,
            "metadata_only_members": report.get("unparseable_price_members", {}),
        })
    result = {
        "year": year,
        "status": "S04 partial historical data profile; not complete QA for all years; no real SQL import",
        "total_quarters_profiled": len(quarters),
        "totals": total,
        "price_days_without_usable_records": sorted(bad_price_days),
        "price_usable_days": total["price_daily_files"] - len(bad_price_days),
        "registry_invalid_or_missing_coordinate_station_days": geo_missing,
        "registry_coordinates_outside_italy_box_station_days": geo_out,
        "exact_day_join_coverage_percent": round(
            100.0 * total["price_rows_joinable_same_day"] / total["price_rows"], 5),
        "quarters": quarters,
    }
    if calendar_coverage:
        if len(calendar_coverage) != quarter_count:
            raise ValueError("Partly missing source calendar evidence across quarters")
        result["calendar_quarter_coverage"] = calendar_coverage
    if any(quality.values()):
        valid_registry = total["registry_rows"] - quality["malformed_registry_raw_rows"] - quality["invalid_registry_station_id_rows"]
        valid_price = total["price_rows"] - quality["malformed_price_raw_rows"] - quality["invalid_price_station_id_rows"]
        if valid_price != total["price_rows_joinable_same_day"] + total["price_rows_without_same_day_registry"]:
            raise ValueError("Expected parsed source prices to equal joined+unmatched observations")
        result["source_row_quality"] = {
            **quality,
            "registry_parseable_station_rows": valid_registry,
            "price_parseable_station_rows": valid_price,
            "same_day_join_coverage_among_parseable_prices_percent": round(
                100 * total["price_rows_joinable_same_day"] / valid_price, 5
            ),
            "scope_note": (
                "Raw row totals include malformed original CSV lines; only parseable "
                "station/price rows may be treated as observations. No inferred repair "
                "or imputation is applied. Consult quarter QA and original forensics."
            )
        }
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--year",type=int,default=2019)
    p.add_argument("--output",type=Path)
    args=p.parse_args()
    doc=summarize(args.year)
    dest=args.output or (REPORTS / f"{args.year}_source_year_summary.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(doc,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print("YEARLY_SOURCE_QA",json.dumps({k:v for k,v in doc.items() if k!="quarters"}))


if __name__=="__main__":
    main()
