#!/usr/bin/env python3
"""Full, byte-preserving profile of an original MIMIT quarterly PRICE tar.gz.

Uses bounded memory: only one daily CSV at a time. Unlike synthetic parser
fixtures, this reports observed fuel labels, duplicate station/fuel/mode
keys, daily coverage and anomalous prices. Never silently drops raw records.
"""
import argparse
import collections
import datetime as dt
import hashlib
import json
import re
import tarfile
from pathlib import Path

EXPECTED_HEADER = b"idImpianto;descCarburante;prezzo;isSelf;dtComu"
DATE_RE = re.compile(r"prezzo_alle_8-(\d{8})\.csv$")
STANDARD = (b"Benzina", b"Gasolio")


def profile(archive):
    archive = Path(archive)
    with archive.open("rb") as inp:
        fingerprint = hashlib.file_digest(inp, "sha256").hexdigest()
    result = {
        "source_file": archive.name,
        "source_sha256": fingerprint,
        "archive_bytes": archive.stat().st_size,
        "file_count": 0, "original_rows": 0, "fuel_counts": collections.Counter(),
        "service_mode_counts": collections.Counter(), "bad_lines": 0,
        "bad_standard_fuel_prices": 0, "suspicious_standard_prices_le_0_010": 0,
        "duplicate_standard_station_fuel_mode_keys": 0,
        "first_member_date": None, "last_member_date": None,
        "missing_daily_snapshots": [], "daily_row_min": None, "daily_row_max": None,
        "standard_price_min": None, "standard_price_max": None,
        "source_header": EXPECTED_HEADER.decode(),
    }
    dates = set()
    with tarfile.open(archive, "r:gz") as source:
        for member in source:
            if not member.isfile():
                continue
            name = DATE_RE.search(member.name)
            if name is None:
                raise ValueError("Unexpected daily CSV name: " + member.name)
            dated = dt.datetime.strptime(name.group(1), "%Y%m%d").date()
            if dated in dates:
                raise ValueError("Repeated source date: " + dated.isoformat())
            dates.add(dated)
            raw = source.extractfile(member).read()
            lines = raw.splitlines()
            if len(lines) < 2 or lines[1] != EXPECTED_HEADER:
                raise ValueError("Unexpected source CSV header: " + member.name)
            if lines[0].decode("utf-8") != "Estrazione del " + dated.isoformat():
                raise ValueError("Source CSV metadata/date mismatch: " + member.name)
            day_count = 0
            keys = set()
            for line in lines[2:]:
                if not line:
                    continue
                cells = line.split(b";")
                if len(cells) != 5:
                    result["bad_lines"] += 1
                    continue
                station, fuel, price, service, communicated = cells
                day_count += 1
                result["original_rows"] += 1
                result["fuel_counts"][fuel.decode("utf-8", errors="replace")] += 1
                result["service_mode_counts"][service.decode("utf-8", errors="replace")] += 1
                if fuel not in STANDARD:
                    continue
                key = (station, fuel, service)
                if key in keys:
                    result["duplicate_standard_station_fuel_mode_keys"] += 1
                keys.add(key)
                try:
                    value = float(price)
                    if not (0 <= value <= 100):
                        raise ValueError("Implausible price")
                    result["standard_price_min"] = (
                        value if result["standard_price_min"] is None
                        else min(value, result["standard_price_min"])
                    )
                    result["standard_price_max"] = (
                        value if result["standard_price_max"] is None
                        else max(value, result["standard_price_max"])
                    )
                    if value <= 0.010:
                        result["suspicious_standard_prices_le_0_010"] += 1
                except ValueError:
                    result["bad_standard_fuel_prices"] += 1
            result["file_count"] += 1
            if result["daily_row_min"] is None:
                result["daily_row_min"] = day_count
                result["daily_row_max"] = day_count
            result["daily_row_min"] = min(result["daily_row_min"], day_count)
            result["daily_row_max"] = max(result["daily_row_max"], day_count)
    if not dates:
        raise ValueError("No dated original CSV members")
    first, last = min(dates), max(dates)
    result["first_member_date"], result["last_member_date"] = first.isoformat(), last.isoformat()
    result["missing_daily_snapshots"] = [
        (first + dt.timedelta(days=i)).isoformat()
        for i in range((last-first).days+1)
        if (first + dt.timedelta(days=i)) not in dates
    ]
    result["fuel_counts"] = dict(sorted(result["fuel_counts"].items(), key=lambda x:-x[1]))
    result["service_mode_counts"] = dict(result["service_mode_counts"])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = profile(args.archive)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Profiled {result['file_count']} original CSVs; "
          f"{result['original_rows']} source rows, "
          f"{len(result['fuel_counts'])} distinct labels")


if __name__ == "__main__":
    main()
