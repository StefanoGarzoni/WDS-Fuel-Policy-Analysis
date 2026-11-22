#!/usr/bin/env python3
"""Reconcile authenticated 2019-2025 MIMIT quarterly QA for the core study period.

Source profiles and archive SHA-256 identities have already been verified.
This check independently replays seven annual reports against quarter evidence.
S04 source QA, NOT S05 correction / S07 real SQL loading / S09 certification.
"""
from __future__ import annotations
import argparse
import json
from datetime import date
from pathlib import Path
from summarize_profiled_year import REPORTS, summarize


def research_summary(first=2019, last=2025):
    if (first, last) != (2019, 2025):
        raise ValueError("Approved core research window is 2019–2025")
    totals = dict.fromkeys((
        "calendar_days", "physical_price_file_days", "usable_price_days",
        "physical_registry_file_days", "usable_registry_days",
        "raw_price_csv_rows", "parseable_price_rows",
        "same_day_price_registry_matches", "unmatched_price_rows",
        "raw_registry_csv_rows", "parseable_registry_rows",
        "malformed_registry_csv_rows", "malformed_price_csv_rows",
        "invalid_price_station_id_rows"), 0)
    years, missing_price_dates, duplicate_member_dates = [], [], []
    for year in range(first, last+1):
        saved = json.loads((REPORTS / f"{year}_source_year_summary.json").read_text(encoding="utf-8"))
        doc = summarize(year)
        if saved != doc:
            raise ValueError(f"Checked-in {year} summary differs from quarter-source replay")
        c, quality = doc["totals"], doc.get("source_row_quality", {})
        valid_price = quality.get("price_parseable_station_rows", c["price_rows"])
        valid_registry = quality.get("registry_parseable_station_rows", c["registry_rows"])
        if valid_price != c["price_rows_joinable_same_day"] + c["price_rows_without_same_day_registry"]:
            raise ValueError(f"Unconserved parseable price records: {year}")
        if valid_registry != c["registry_rows"] - quality.get("malformed_registry_raw_rows",0) - quality.get("invalid_registry_station_id_rows",0):
            raise ValueError(f"Unconserved registry observations: {year}")
        days = (date(year+1,1,1)-date(year,1,1)).days
        calendars = doc.get("calendar_quarter_coverage", [])
        absent, dupes = [], []
        if calendars:
            if len(calendars) != 4:
                raise ValueError(f"Not all quarter calendars verified: {year}")
            for q in calendars:
                absent += q["price_dates_absent_from_archive"]
                for kind, name in (("prezzi","price_duplicate_raw_member_dates"),
                                   ("anagrafica","registry_duplicate_raw_member_dates")):
                    dupes += [{"date":x,"kind":kind,"quarter":q["quarter"]}
                              for x in q[name]]
            reg_file_days = sum(q["registry_source_file_days"] for q in calendars)
        else:
            # Only 2019 predates calendar_coverage fields; 365 physical
            # source members and dates were independently audited in its QA.
            if year != 2019 or c["price_daily_files"] != days or c["registry_daily_files"] != days:
                raise ValueError(f"Calendar source coverage unsupported: {year}")
            reg_file_days = c["registry_daily_files"]
        metadata_only = doc["price_days_without_usable_records"]
        if (days - len(absent) != c["price_daily_files"] or
            days - len(absent) - len(metadata_only) != doc["price_usable_days"]):
            raise ValueError(f"Original source missing/metadata-only dates not reconciled: {year}")
        for d in absent:
            missing_price_dates.append({"date":d,"reason":"original_csv_missing"})
        for d in metadata_only:
            missing_price_dates.append({"date":d,"reason":"original_csv_metadata_only"})
        duplicate_member_dates += [{"year":year,**x} for x in dupes]
        values = {
            "calendar_days": days,
            "physical_price_file_days": c["price_daily_files"],
            "usable_price_days": doc["price_usable_days"],
            "physical_registry_file_days": reg_file_days,
            "usable_registry_days": c["registry_daily_files"],
            "raw_price_csv_rows": c["price_rows"],
            "parseable_price_rows": valid_price,
            "same_day_price_registry_matches": c["price_rows_joinable_same_day"],
            "unmatched_price_rows": c["price_rows_without_same_day_registry"],
            "raw_registry_csv_rows": c["registry_rows"],
            "parseable_registry_rows": valid_registry,
            "malformed_registry_csv_rows": quality.get("malformed_registry_raw_rows",0),
            "malformed_price_csv_rows": quality.get("malformed_price_raw_rows",0),
            "invalid_price_station_id_rows": quality.get("invalid_price_station_id_rows",0),
        }
        for k,v in values.items():
            totals[k] += v
        years.append({"year":year,"annual_report":f"{year}_source_year_summary.json",
                      **values,
                      "usable_price_join_percent":round(100*c["price_rows_joinable_same_day"]/valid_price,5)})
    if (totals["parseable_price_rows"] != totals["same_day_price_registry_matches"]
            + totals["unmatched_price_rows"]):
        raise ValueError("Research window has unaccounted parseable price rows")
    totals["same_day_join_coverage_percent"] = round(
        100*totals["same_day_price_registry_matches"]/totals["parseable_price_rows"],5)
    return {
        "research_window":{"first_year":first,"last_year":last},
        "lifecycle":"S04 source profiling complete for study period; S05-S09 not certified",
        "quarter_pairs_profiled":28,
        "original_archives_profiled":56,
        "archived_out_of_scope_quarter_pairs_not_profiled":19,
        "totals":totals,
        "price_days_without_usable_source":sorted(missing_price_dates,key=lambda x:x["date"]),
        "duplicate_daily_tar_member_dates":sorted(
            duplicate_member_dates,key=lambda x:(x["date"],x["kind"])),
        "annual_profiles":years,
        "methodological_note":(
            "Historical source snapshots by station and date, NOT independent stations "
            "or observed new price announcements. Invalid original raw CSV rows remain "
            "unrepaired, original archives are immutable, unmatched price facts retained "
            "by same-day station LEFT JOIN, and no production SQL import is claimed."),
    }


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    out=research_summary()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(out,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print("RESEARCH_WINDOW_SOURCE_QA",json.dumps({
        "quarter_pairs":out["quarter_pairs_profiled"],
        "totals":out["totals"],
        "days_without_price_observations":out["price_days_without_usable_source"]
    },ensure_ascii=False))


if __name__=="__main__":
    main()
