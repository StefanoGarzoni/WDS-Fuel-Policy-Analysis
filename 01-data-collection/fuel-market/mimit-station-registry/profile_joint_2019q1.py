#!/usr/bin/env python3
"""S04: audit an actual MIMIT quarterly registry+prices archive pair together.

One record per daily station-registry snapshot (not a timeless station).
Reads tar members in memory-bounded streams; keeps only daily station ID sets
and last-seen attributes. Reports unmatched prices; NEVER fills missing
registry days or rewrites MIMIT source content.
"""
from __future__ import annotations
import argparse
import collections
import csv
import hashlib
import io
import json
import re
import tarfile
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path

DATE_RE = re.compile(r"(\d{8})\.csv$")
REGISTRY_HEADER = ("idImpianto", "Gestore", "Bandiera", "Tipo Impianto",
                   "Nome Impianto", "Indirizzo", "Comune", "Provincia", "Latitudine", "Longitudine")
PRICE_HEADER = ("idImpianto", "descCarburante", "prezzo", "isSelf", "dtComu")


def fingerprint(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def csv_members(path, header):
    with tarfile.open(path, "r:gz") as tar:
        for tar_index, member in enumerate(tar):
            if not member.isfile() or not member.name.lower().endswith(".csv"):
                continue
            match = DATE_RE.search(member.name)
            if not match:
                raise ValueError(f"Original CSV member missing date: {member.name}")
            day = date.fromisoformat(match.group(1)[:4] + "-" + match.group(1)[4:6]
                                    + "-" + match.group(1)[6:])
            source = tar.extractfile(member)
            if source is None:
                raise ValueError(f"Unreadable TAR source member: {member.name}")
            # Byte fingerprint per daily member permits safe, exact dedup of
            # identical repeated TAR entries (one bounded daily file at a time).
            with source:
                original_bytes = source.read()
            member_digest = hashlib.sha256(original_bytes).hexdigest()
            # A real zero-byte CSV member is an observed source gap, not a
            # parser exception and never an inferred station/price observation.
            if not original_bytes:
                entry = {
                    "tar_entry_index": tar_index,
                    "member": member.name,
                    "uncompressed_bytes": member.size,
                    "tar_data_offset": member.offset_data,
                    "csv_sha256": member_digest,
                    "data_status": "zero_byte_original_member",
                    "csv_delimiter": None,
                }
                yield day, member.name, None, 0, entry
                continue
            with io.TextIOWrapper(io.BytesIO(original_bytes), encoding="utf-8-sig", newline="") as source_text:
                metadata_count = 0
                delimiter = None
                header_present = False
                for _ in range(100000):
                    line = source_text.readline()
                    if not line:
                        break
                    if line.rstrip("\r\n") == f"Estrazione del {day.isoformat()}":
                        metadata_count += 1
                        continue
                    delimiter = "|" if line.count("|") > line.count(";") else ";"
                    columns = next(csv.reader([line], delimiter=delimiter))
                    canon = lambda col: col.strip().casefold().replace("_", "").replace(" ", "")
                    if tuple(map(canon, columns)) == tuple(map(canon, header)):
                        header_present = True
                        break
                    raise ValueError(f"Unrecognized pre-header row at {day}: {line[:160]}")
                else:
                    raise ValueError(f"Excessive repeated source metadata at {day}")
                # Older official files may start directly with the verified header.
                # Absence of extraction metadata is audited (count=0), never invented.
                if metadata_count == 0 and not header_present:
                    raise ValueError(f"Missing metadata and verified CSV header at {day}")
                # Rewind and make CSV line_num refer to the physical source line,
                # not a position relative to the header.
                source_text.seek(0)
                records = csv.reader(source_text, delimiter=delimiter or ";")
                for _ in range(metadata_count + int(header_present)):
                    if next(records, None) is None:
                        raise ValueError(f"Truncated original CSV member at {day}")
                entry = {
                    "tar_entry_index": tar_index,
                    "member": member.name,
                    "uncompressed_bytes": member.size,
                    "tar_data_offset": member.offset_data,
                    "csv_sha256": member_digest,
                    "data_status": "csv_header_present" if header_present else "metadata_only",
                    "csv_delimiter": delimiter,
                }
                yield day, member.name, records if header_present else None, metadata_count, entry


def complete_days(days):
    if not days:
        return []
    first, last = min(days), max(days)
    all_days = {first+timedelta(days=i) for i in range((last-first).days+1)}
    return sorted(d.isoformat() for d in all_days-set(days))


def audit(registry_path: Path, price_path: Path) -> dict:
    registry_by_day = {}
    registry_member_days = set()
    registry_member_entries = collections.defaultdict(list)
    registry_usable_digests = {}
    unparseable_registry_members = {}
    counts = collections.Counter()
    absent = collections.Counter()
    latitude_bounds = [None, None]
    longitude_bounds = [None, None]
    brands = collections.Counter()
    brands_last_seen = {}
    changes = collections.Counter()
    coordinate_anomalies = 0
    missing_coordinate = 0
    registry_firstlast = [None, None]
    nonstandard_registry_preambles = {}
    for day, member, rows, preamble_count, entry in csv_members(registry_path, REGISTRY_HEADER):
        if preamble_count != 1:
            nonstandard_registry_preambles[day.isoformat()] = preamble_count
        registry_member_days.add(day)
        registry_member_entries[day.isoformat()].append(entry)
        counts["registry_tar_csv_members"] += 1
        if rows is None:
            zero_byte = entry["data_status"] == "zero_byte_original_member"
            unparseable_registry_members[day.isoformat()] = {
                "member": member, "repeated_extraction_metadata_lines": preamble_count,
                "csv_sha256": entry["csv_sha256"], "uncompressed_bytes": entry["uncompressed_bytes"],
                "reason": "original member contains zero bytes" if zero_byte
                          else "missing CSV header and data; metadata only"
            }
            counts["registry_zero_byte_original_members" if zero_byte else "registry_metadata_only_files"] += 1
            continue
        if day in registry_by_day:
            if registry_usable_digests[day] != entry["csv_sha256"]:
                raise ValueError(f"Ambiguous duplicate USABLE registry daily CSV at {day}; original contents differ")
            counts["duplicate_identical_registry_source_members"] += 1
            continue
        registry_usable_digests[day] = entry["csv_sha256"]
        ids = set()
        counts["registry_daily_files"] += 1
        registry_firstlast[0] = min(registry_firstlast[0], day) if registry_firstlast[0] else day
        registry_firstlast[1] = max(registry_firstlast[1], day) if registry_firstlast[1] else day
        for row in rows:
            if not row:
                continue
            counts["registry_rows"] += 1
            if len(row) != len(REGISTRY_HEADER):
                counts["malformed_registry_rows"] += 1
                continue
            rec = dict(zip(REGISTRY_HEADER, row))
            for key, value in rec.items():
                if not value.strip():
                    absent[key] += 1
            try:
                station = int(rec["idImpianto"])
            except ValueError:
                counts["invalid_station_id_rows"] += 1
                continue
            if station in ids:
                counts["duplicate_station_per_day"] += 1
            ids.add(station)
            brand = rec["Bandiera"].strip()
            brands[brand] += 1
            current = (rec["Gestore"], brand, rec["Tipo Impianto"], rec["Comune"],
                       rec["Provincia"], rec["Latitudine"], rec["Longitudine"])
            previous = brands_last_seen.get(station)
            if previous is not None and previous != current:
                if previous[0] != current[0]: changes["manager_changes"] += 1
                if previous[1] != current[1]: changes["brand_changes"] += 1
                if previous[4] != current[4]: changes["province_changes"] += 1
                if previous[5:] != current[5:]: changes["coordinate_changes"] += 1
            brands_last_seen[station] = current
            try:
                lat, lon = Decimal(rec["Latitudine"]), Decimal(rec["Longitudine"])
                if not (lat.is_finite() and lon.is_finite()):
                    raise InvalidOperation()
            except (InvalidOperation, ValueError):
                missing_coordinate += 1
                continue
            if not (Decimal("35") <= lat <= Decimal("48.5")
                    and Decimal("6") <= lon <= Decimal("20")):
                coordinate_anomalies += 1
            for bounds, value in ((latitude_bounds, lat), (longitude_bounds, lon)):
                bounds[0] = value if bounds[0] is None else min(bounds[0], value)
                bounds[1] = value if bounds[1] is None else max(bounds[1], value)
        registry_by_day[day] = ids
        counts["registry_unique_station_day_keys"] += len(ids)
    if not registry_by_day:
        raise ValueError("No original station-registry daily records")

    price_firstlast = [None,None]
    nonstandard_price_preambles = {}
    price_dates = set()
    price_member_entries = collections.defaultdict(list)
    price_usable_digests = {}
    price_usable_dates = set()
    unparseable_price_members = {}
    unmatched_stations_by_day = {}
    for day, member, rows, preamble_count, entry in csv_members(price_path, PRICE_HEADER):
        if preamble_count != 1:
            nonstandard_price_preambles[day.isoformat()] = preamble_count
        price_member_entries[day.isoformat()].append(entry)
        counts["price_tar_csv_members"] += 1
        if day not in price_dates:
            price_dates.add(day)
            counts["price_daily_files"] += 1
        price_firstlast[0] = min(price_firstlast[0], day) if price_firstlast[0] else day
        price_firstlast[1] = max(price_firstlast[1], day) if price_firstlast[1] else day
        if rows is None:
            zero_byte = entry["data_status"] == "zero_byte_original_member"
            unparseable_price_members[day.isoformat()] = {
                "member": member, "repeated_extraction_metadata_lines": preamble_count,
                "csv_sha256": entry["csv_sha256"], "uncompressed_bytes": entry["uncompressed_bytes"],
                "reason": "original member contains zero bytes" if zero_byte
                          else "missing CSV header and data; metadata only"
            }
            counts["price_zero_byte_original_members" if zero_byte else "price_metadata_only_files"] += 1
            continue
        if day in price_usable_dates:
            if price_usable_digests[day] != entry["csv_sha256"]:
                raise ValueError(f"Ambiguous duplicate USABLE price daily CSV at {day}; original contents differ")
            counts["duplicate_identical_price_source_members"] += 1
            continue
        price_usable_digests[day] = entry["csv_sha256"]
        price_usable_dates.add(day)
        known = registry_by_day.get(day, set())
        if day not in registry_by_day:
            counts["price_days_without_registry"] += 1
        unmatched_ids = set()
        for row in rows:
            if not row:
                continue
            counts["price_rows"] += 1
            if len(row) != len(PRICE_HEADER):
                counts["malformed_price_rows"] += 1
                continue
            try:
                station = int(row[0])
            except ValueError:
                counts["invalid_price_station_ids"] += 1
                continue
            if station not in known:
                counts["price_rows_without_same_day_registry"] += 1
                unmatched_ids.add(station)
            else:
                counts["price_rows_joinable_same_day"] += 1
        if unmatched_ids:
            unmatched_stations_by_day[day.isoformat()] = len(unmatched_ids)
    output = {
        "scope": "Full original MIMIT price + station-registry quarterly pair; exact-date matching, no imputation",
        "registry_archive_filename": Path(registry_path).name,
        "price_archive_filename": Path(price_path).name,
        "source_archive_sha256": {
            "prices": fingerprint(price_path),
            "anagrafica": fingerprint(registry_path)
        },
        "duplicate_registry_daily_tar_entries": {
            day: entries for day, entries in registry_member_entries.items() if len(entries) > 1
        },
        "duplicate_price_daily_tar_entries": {
            day: entries for day, entries in price_member_entries.items() if len(entries) > 1
        },
        "observed_registry_source_dates": sorted(d.isoformat() for d in registry_member_days),
        "observed_price_source_dates": sorted(d.isoformat() for d in price_dates),
        "nonstandard_registry_header_preambles": nonstandard_registry_preambles,
        "nonstandard_price_header_preambles": nonstandard_price_preambles,
        "registry_header": list(REGISTRY_HEADER),
        "price_header": list(PRICE_HEADER),
        "registry_date_range": [d.isoformat() for d in registry_firstlast],
        "price_date_range": [d.isoformat() for d in price_firstlast],
        "missing_registry_days": complete_days(registry_member_days),
        "unparseable_registry_members": unparseable_registry_members,
        "registry_days_without_usable_records": sorted(d.isoformat() for d in registry_member_days - set(registry_by_day)),
        "missing_price_days_in_range": complete_days(price_dates),
        "unparseable_price_members": unparseable_price_members,
        "price_days_without_usable_records": sorted(d.isoformat() for d in price_dates - price_usable_dates),
        "counts": dict(sorted(counts.items())),
        "empty_registry_fields": dict(sorted(absent.items())),
        "distinct_station_ids_in_registry_quarter": len(brands_last_seen),
        "distinct_brands_in_registry_quarter": len(brands),
        "top_brands_by_station_days": dict(brands.most_common(15)),
        "registry_attribute_changes": dict(changes),
        "invalid_or_missing_coordinate_rows": missing_coordinate,
        "out_of_italian_bounding_box_coordinate_rows": coordinate_anomalies,
        "latitude_min_max": [str(x) for x in latitude_bounds],
        "longitude_min_max": [str(x) for x in longitude_bounds],
        "days_with_unmatched_station_ids": len(unmatched_stations_by_day),
        "unmatched_unique_ids_by_day": unmatched_stations_by_day,
    }
    return output


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--anagrafica", type=Path, required=True)
    p.add_argument("--prezzi", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    out = audit(args.anagrafica, args.prezzi)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("S04_REAL_JOINT_PROFILE", json.dumps({k:v for k,v in out.items() if k not in ("top_brands_by_station_days","unmatched_unique_ids_by_day")},ensure_ascii=False))


if __name__ == "__main__":
    main()
