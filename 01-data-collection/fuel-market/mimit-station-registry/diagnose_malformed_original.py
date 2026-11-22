#!/usr/bin/env python3
"""Investigate invalid original MIMIT CSV records without altering source bytes.

Records at most the first N malformed/invalid-ID examples (with original source
date and CSV line number). Output is S04 quality evidence, not a correction.
Uses the same validated CSV reader and original TAR-member provenance as the
paired price/registry profiler; keeps memory bounded by one daily CSV.
"""
from __future__ import annotations
import argparse
import collections
import hashlib
import json
from pathlib import Path
from profile_joint_2019q1 import csv_members, REGISTRY_HEADER, PRICE_HEADER


def inspect_original(archive: Path, kind: str, sample_limit: int = 12) -> dict:
    if kind not in ("anagrafica", "prezzi"):
        raise ValueError("Only two original MIMIT feed types")
    header = REGISTRY_HEADER if kind == "anagrafica" else PRICE_HEADER
    counts = collections.Counter()
    widths = collections.Counter()
    samples = []
    with Path(archive).open("rb") as fp:
        archive_sha = hashlib.file_digest(fp, "sha256").hexdigest()
    for day, member, rows, metadata_count, entry in csv_members(archive, header):
        counts["csv_member_entries"] += 1
        if rows is None:
            counts["metadata_only_members"] += 1
            continue
        counts["source_members_with_header"] += 1
        for row in rows:
            if not row:
                continue
            counts["nonblank_raw_data_rows"] += 1
            line_number = rows.line_num
            issue = None
            if len(row) != len(header):
                counts["malformed_row_field_count"] += 1
                widths[len(row)] += 1
                issue = "wrong_number_of_fields"
            elif not row[0].isdigit():
                counts["noninteger_station_id"] += 1
                issue = "noninteger_station_id"
            if issue and len(samples) < sample_limit:
                samples.append({
                    "reason": issue,
                    "day": day.isoformat(),
                    "archive_member": member,
                    "tar_entry_index": entry["tar_entry_index"],
                    "csv_line_number": line_number,
                    "observed_field_count": len(row),
                    "fields_preview": [str(v)[:240] for v in row[:16]],
                })
    return {
        "scope": "S04 original-archive parsing forensics only; NO source content changes",
        "archive": Path(archive).name,
        "kind": kind,
        "original_archive_sha256": archive_sha,
        "original_header": list(header),
        "counts": dict(sorted(counts.items())),
        "malformed_observed_field_counts": dict(sorted(widths.items())),
        "examples_first_n": samples,
        "sampling_note": "At most the first N bad lines across the quarter; aggregate counts scan all source rows",
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive", type=Path, required=True)
    p.add_argument("--kind", choices=("prezzi", "anagrafica"), required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    data = inspect_original(args.archive, args.kind)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("MIMIT_MALFORMED_ORIGINAL_ROWS", json.dumps({
        "archive": data["archive"],"kind": data["kind"],
        "sha256": data["original_archive_sha256"],
        "counts": data["counts"],
        "field_widths": data["malformed_observed_field_counts"],
        "first_examples": data["examples_first_n"][:5],
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
