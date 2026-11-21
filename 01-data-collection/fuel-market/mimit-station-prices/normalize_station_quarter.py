#!/usr/bin/env python3
"""Reproducible, bounded-memory ETL for a locally retained official MIMIT price quarter.

Input: one immutable MIMIT .tar.gz, not a third-party reconstruction.
Output: a gzip CSV containing ONLY standard Benzina/Gasolio self/served prices,
plus quality report. Do not use for S09 without full historical source coverage.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import json
import os
import re
import tarfile
import tempfile
from collections import Counter
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from probe_archive import select_header

SOURCE_ID = "FUEL_MARKET__MIMIT_STATION_PRICES"
DATE_PATTERN = re.compile(r"prezzo_alle_8-(\d{8})\.csv$", flags=re.IGNORECASE)
STANDARD_FUELS = {"benzina": "petrol", "gasolio": "diesel"}
FIELDS = ("source_id", "source_snapshot_sha256", "archive_member",
          "snapshot_date", "station_id", "source_fuel_label", "fuel_type",
          "price_eur_per_unit", "price_unit", "is_self",
          "last_communicated_at", "price_anomaly")


def canonical(field: str) -> str:
    return field.strip().casefold().replace("_", "").replace(" ", "")


def record(raw: dict, *, snapshot_date: str, member_name: str,
           archive_sha: str) -> dict | None:
    if None in raw:
        raise ValueError(f"Extra CSV cells in {member_name}: {snapshot_date}")
    values = {canonical(key): value.strip() if isinstance(value, str) else value
              for key, value in raw.items()}
    required = ("idimpianto", "desccarburante", "prezzo", "isself", "dtcomu")
    if not all(k in values for k in required):
        raise ValueError(f"Missing MIMIT columns in {member_name}")
    fuel_label = values["desccarburante"]
    fuel_type = STANDARD_FUELS.get(fuel_label.casefold())
    if fuel_type is None:
        return None  # source untouched; other fuels reserved for future extended ETL
    try:
        station_id = int(values["idimpianto"])
        price = Decimal(values["prezzo"])
        if values["isself"] not in ("0", "1"):
            raise ValueError("isSelf must be 0 or 1")
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError(f"Invalid station/price/mode in {member_name}") from exc
    if station_id <= 0 or not price.is_finite() or price < 0 or price > 100:
        raise ValueError(f"Implausible station ID or price in {member_name}")
    if price.as_tuple().exponent < -3:
        raise ValueError(f"Unexpected monetary precision in {member_name}")
    when = values["dtcomu"]
    communicated = ""
    if when:
        try:
            communicated = datetime.strptime(when, "%d/%m/%Y %H:%M:%S").isoformat(sep=" ")
        except ValueError as exc:
            raise ValueError(f"Bad dtComu timestamp {when!r} in {member_name}") from exc
    return dict(zip(FIELDS, (
        SOURCE_ID, archive_sha, member_name, snapshot_date, str(station_id),
        fuel_label, fuel_type, str(price.quantize(Decimal("0.001"))),
        "L", values["isself"], communicated, "1" if price <= Decimal("0.010") else "0"
    )))


def parse_csv_member(member, tar: tarfile.TarFile, archive_sha: str):
    file = tar.extractfile(member)
    if file is None:
        raise ValueError(f"Unreadable member {member.name}")
    with file, io.TextIOWrapper(file, encoding="utf-8-sig", newline="") as stream:
        header = None
        for _ in range(12):
            line = stream.readline()
            if not line:
                break
            try:
                _, delimiter, names = select_header([line])
            except ValueError:
                continue
            header = (delimiter, names)
            break
        if header is None:
            raise ValueError(f"Source header not found in {member.name}")
        delimiter, fields = header
        reader = csv.DictReader(stream, delimiter=delimiter, fieldnames=fields)
        for row in reader:
            yield row


def transform(archive: Path, csv_gz: Path, qa_json: Path) -> dict:
    """Fail closed: output files published only if all inspected rows pass."""
    digest = hashlib.sha256()
    with archive.open("rb") as f:
        while block := f.read(1024 * 1024):
            digest.update(block)
    source_sha = digest.hexdigest()
    seen_members = set()
    counts = Counter()
    failures = []
    day_min = day_max = None
    csv_gz.parent.mkdir(parents=True, exist_ok=True)
    qa_json.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(suffix=".csv.gz", dir=str(csv_gz.parent))
    os.close(fd)
    try:
        with open(temp_name, "wb") as base:
            with gzip.GzipFile(fileobj=base, mode="wb", filename="", mtime=0) as compressed:
                with io.TextIOWrapper(compressed, encoding="utf-8", newline="") as txt:
                    writer = csv.DictWriter(txt, fieldnames=FIELDS, lineterminator="\n")
                    writer.writeheader()
                    with tarfile.open(archive, "r:gz") as container:
                        for member in container:
                            if not member.isfile() or not member.name.casefold().endswith(".csv"):
                                continue
                            m = DATE_PATTERN.search(member.name)
                            if m is None:
                                raise ValueError(f"Unrecognized original snapshot filename: {member.name}")
                            day = datetime.strptime(m.group(1), "%Y%m%d").date().isoformat()
                            if day in seen_members:
                                raise ValueError(f"Duplicate snapshot date in archive: {day}")
                            seen_members.add(day)
                            day_min = min(day_min, day) if day_min else day
                            day_max = max(day_max, day) if day_max else day
                            seen_keys = set()
                            counts["daily_snapshots"] += 1
                            for raw in parse_csv_member(member, container, source_sha):
                                counts["source_rows"] += 1
                                item = record(raw, snapshot_date=day, member_name=member.name,
                                              archive_sha=source_sha)
                                if item is None:
                                    counts["nonstandard_fuel_rows_excluded_from_subset"] += 1
                                    continue
                                key = (item["station_id"], item["source_fuel_label"], item["is_self"])
                                if key in seen_keys:
                                    raise ValueError(f"Duplicate station/fuel/mode in snapshot {day}: {key}")
                                seen_keys.add(key)
                                counts["normalized_rows"] += 1
                                counts[item["fuel_type"]] += 1
                                counts["suspicious_price_rows"] += int(item["price_anomaly"])
                                writer.writerow(item)
        if counts["daily_snapshots"] == 0 or counts["normalized_rows"] == 0:
            raise ValueError("Source contains no usable standard petrol/diesel snapshots")
        report = {
            "archive_filename": archive.name, "archive_sha256": source_sha,
            "snapshot_date_min": day_min, "snapshot_date_max": day_max,
            "source_id": SOURCE_ID, "row_counts": dict(sorted(counts.items())),
            "output_scope": "exact Benzina/Gasolio labels, both service modes; no geographic metadata",
            "notes": ("Original daily snapshot at 08:00 is not dtComu; missing dates are not filled. "
                      "Other labels kept only in original archive. Price <=0.010 EUR/L flagged, not replaced."),
        }
        csv_gz_tmp = Path(temp_name)
        csv_gz_tmp.replace(csv_gz)
        qa_json.write_text(json.dumps(report, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
        return report
    finally:
        Path(temp_name).unlink(missing_ok=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True, help="External output .csv.gz")
    p.add_argument("--report", type=Path, required=True, help="Quality summary JSON")
    args = p.parse_args()
    print(json.dumps(transform(args.archive, args.output, args.report), indent=2))


if __name__ == "__main__":
    main()
