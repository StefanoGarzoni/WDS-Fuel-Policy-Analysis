#!/usr/bin/env python3
"""S05: lossless anomaly inventory for an original MIMIT archive.

Does NOT repair rows, discard rows, mutate archives or certify a dataset.
Output: compact summary JSON and gzipped JSONL for every invalid source row.
Each record includes original CSV fields and member/line provenance. Uses
bounded memory per TAR member (matching the existing S04 source reader).
"""
from __future__ import annotations

import argparse
import collections
import gzip
import hashlib
import json
from pathlib import Path

from profile_joint_2019q1 import REGISTRY_HEADER, PRICE_HEADER, csv_members


def classify(row: list[str], kind: str) -> str | None:
    """Conservative indicators; a candidate is *never* an approved repair."""
    expected = len(REGISTRY_HEADER if kind == "anagrafica" else PRICE_HEADER)
    if len(row) == expected and row[0].isdigit():
        return None
    if len(row) == expected:
        return "invalid_station_id"
    if kind == "prezzi":
        return "invalid_price_field_count"
    if len(row) < expected:
        return "registry_missing_fields"
    if not row[0].isdigit():
        return "registry_invalid_id_and_extra_fields"
    # No automatic merge: a misplaced extra empty field can shift *every*
    # subsequent column, even when the total width is exactly 11.
    if any(not cell.strip() for cell in row[1:-4]):
        return "registry_extra_fields_with_empty_cell"
    if any("&#039" in cell or "&#39" in cell for cell in row[5:-4]):
        return "registry_possible_html_entity_split"
    return "registry_ambiguous_extra_fields"


def triage(archive: Path, kind: str, summary_path: Path, anomaly_path: Path,
           expected_sha256: str | None = None) -> dict:
    if kind not in ("anagrafica", "prezzi"):
        raise ValueError("Unsupported source feed")
    if summary_path.resolve() == anomaly_path.resolve():
        raise ValueError("Summary and anomaly outputs must differ")
    with archive.open("rb") as source:
        sha256 = hashlib.file_digest(source, "sha256").hexdigest()
    if expected_sha256 and sha256 != expected_sha256.lower():
        raise ValueError("Original SHA-256 mismatch")
    header = REGISTRY_HEADER if kind == "anagrafica" else PRICE_HEADER
    totals = collections.Counter()
    by_class = collections.Counter()
    by_day = collections.Counter()
    zero_byte_by_day = collections.Counter()
    usable_days = {}
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    anomaly_path.parent.mkdir(parents=True, exist_ok=True)
    # No publication of partial outputs when an original member cannot parse.
    tmp = anomaly_path.with_name(anomaly_path.name + ".partial")
    try:
        with gzip.open(tmp, "wt", encoding="utf-8", newline="\n") as out:
            for day, member, rows, _metadata, entry in csv_members(archive, header):
                totals["tar_csv_members"] += 1
                if rows is None:
                    key = ("zero_byte_original_members"
                           if entry["data_status"] == "zero_byte_original_member"
                           else "metadata_only_members")
                    totals[key] += 1
                    if key == "zero_byte_original_members":
                        zero_byte_by_day[day.isoformat()] += 1
                    continue
                # Count each source day once while retaining the archive's full
                # duplicate/member forensic evidence in S04. Two distinct
                # populated members for one day must halt, not be guessed.
                key = day.isoformat()
                if key in usable_days:
                    if usable_days[key] != entry["csv_sha256"]:
                        raise ValueError(f"Conflicting populated source members for {key}")
                    totals["duplicate_identical_usable_members"] += 1
                    continue
                usable_days[key] = entry["csv_sha256"]
                totals["csv_members_with_header"] += 1
                for fields in rows:
                    if not fields:
                        continue
                    totals["nonblank_rows"] += 1
                    category = classify(fields, kind)
                    if category is None:
                        totals["structurally_valid_rows"] += 1
                        continue
                    totals["anomalous_rows"] += 1
                    by_class[category] += 1
                    by_day[day.isoformat()] += 1
                    event = {
                        "source_archive_sha256": sha256,
                        "csv_member_sha256": entry["csv_sha256"],
                        "date": day.isoformat(),
                        "archive_member": member,
                        "tar_entry_index": entry["tar_entry_index"],
                        "csv_line_number": rows.line_num,
                        "original_fields": fields,
                        "field_count": len(fields),
                        "triage_class": category,
                        "disposition": "UNRESOLVED_NO_AUTOMATIC_REPAIR"
                    }
                    out.write(json.dumps(event, ensure_ascii=False) + "\n")
        tmp.replace(anomaly_path)
    finally:
        tmp.unlink(missing_ok=True)
    report = {
        "stage": "S05 TRIAGE ONLY; NO ROW CORRECTIONS OR CERTIFICATION",
        "archive": archive.name,
        "feed": kind,
        "original_archive_sha256": sha256,
        "counts": dict(sorted(totals.items())),
        "anomalies_by_class": dict(sorted(by_class.items())),
        "anomalies_by_date": dict(sorted(by_day.items())),
        "zero_byte_original_members_by_date": dict(sorted(zero_byte_by_day.items())),
        "anomaly_evidence_file": anomaly_path.name,
        "rule": "All malformed records remain unresolved; no reconstructed fields are trusted"
    }
    summary_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--kind", required=True, choices=("prezzi", "anagrafica"))
    parser.add_argument("--summary", type=Path, required=True)
    parser.add_argument("--anomalies", type=Path, required=True)
    parser.add_argument("--expected-sha256", type=str)
    a = parser.parse_args()
    result = triage(a.archive, a.kind, a.summary, a.anomalies, a.expected_sha256)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
