#!/usr/bin/env python3
"""Inspect an original MIMIT historical quarter without storing multi-GB archives in Git.

Downloads one official price archive to a temporary file; validates gzip/tar
container, discovers CSV headers, observes data types and samples records.
No external Python dependencies. Never extracts arbitrary tar member paths.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import tarfile
import tempfile
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

OFFICIAL_ARCHIVE = "https://opendatacarburanti.mise.gov.it/categorized/prezzo_alle_8/2019/2019_1_tr.tar.gz"
DATE_IN_NAME = re.compile(r"(20\d{6})")
HEADER_ALIASES = {"idimpianto", "id impianto", "id_impianto"}
REQUIRED = {"desccarburante", "prezzo", "isself", "dtcomu"}
MAX_ARCHIVE_BYTES = 130_000_000


def select_header(lines: list[str]) -> tuple[int, str, list[str]]:
    """Find actual header after 'Estrazione del' metadata; reject ambiguous data."""
    for i, line in enumerate(lines[:12]):
        if "idimpianto" not in line.casefold().replace(" ", "").replace("_", ""):
            continue
        delimiter = ";" if line.count(";") > line.count("|") else "|"
        headers = next(csv.reader([line], delimiter=delimiter))
        normalized = [x.strip().casefold() for x in headers]
        station = {x.replace(" ", "").replace("_", "") for x in normalized}
        if "idimpianto" in station and REQUIRED.issubset(set(normalized)):
            return i, delimiter, [x.strip() for x in headers]
    raise ValueError("Cannot locate a complete MIMIT price CSV header")


def sample_member(stream: io.BufferedReader, max_rows: int = 300) -> dict:
    content = io.TextIOWrapper(stream, encoding="utf-8-sig", errors="replace", newline="")
    lines = [content.readline().rstrip("\r\n") for _ in range(12)]
    idx, delimiter, fields = select_header(lines)
    prefix = lines[idx + 1:]
    def full_lines():
        yield from (x + "\n" for x in prefix if x)
        yield from content
    reader = csv.DictReader(full_lines(), delimiter=delimiter, fieldnames=fields)
    values = Counter()
    invalid = 0
    read = 0
    for row in reader:
        if read >= max_rows:
            break
        canonical = {str(k).strip().casefold().replace("_", "").replace(" ", ""): v
                     for k, v in row.items() if k is not None}
        if None in row or not canonical.get("prezzo") or not canonical.get("idimpianto"):
            invalid += 1
        values[str(canonical.get("desccarburante", ""))] += 1
        read += 1
    return {"fields": fields, "delimiter": delimiter, "sampled_rows": read,
            "malformed_sample_rows": invalid, "fuel_names_in_sample": dict(values.most_common(12))}


def inspect(archive: Path, *, url: str = OFFICIAL_ARCHIVE, sample_files: int = 3) -> dict:
    sha = hashlib.sha256()
    with archive.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            sha.update(chunk)
    result = {"url": url, "archive_name": archive.name, "archive_bytes": archive.stat().st_size,
              "archive_sha256": sha.hexdigest(), "csv_files": 0, "date_min": None,
              "date_max": None, "file_samples": [], "non_csv_members": 0}
    dates = []
    with tarfile.open(archive, mode="r:gz") as tar:
        for member in tar:
            if not member.isfile():
                continue
            if not member.name.casefold().endswith(".csv"):
                result["non_csv_members"] += 1
                continue
            result["csv_files"] += 1
            match = DATE_IN_NAME.search(member.name)
            if match:
                try:
                    dates.append(datetime.strptime(match.group(1), "%Y%m%d").date().isoformat())
                except ValueError:
                    raise ValueError(f"Invalid daily snapshot date in {member.name}")
            if len(result["file_samples"]) < sample_files:
                f = tar.extractfile(member)
                if f is None:
                    raise ValueError("Cannot read tariff CSV member")
                with f:
                    record = sample_member(f)
                record["member_name"] = member.name
                record["uncompressed_bytes"] = member.size
                result["file_samples"].append(record)
    result["date_min"] = min(dates) if dates else None
    result["date_max"] = max(dates) if dates else None
    result["dated_members"] = len(dates)
    if not result["csv_files"] or not result["file_samples"]:
        raise ValueError("No valid price snapshot CSVs found")
    if any(x["malformed_sample_rows"] for x in result["file_samples"]):
        raise ValueError("Malformed source sample rows detected")
    return result


def download(url: str, dst: Path) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": "WDS-Polimi-Research/1.0"})
    with urllib.request.urlopen(req, timeout=20) as src, dst.open("wb") as out:
        total = 0
        while chunk := src.read(1024 * 1024):
            total += len(chunk)
            if total > MAX_ARCHIVE_BYTES:
                raise ValueError("Archive exceeds configured probe safety limit")
            out.write(chunk)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--url", default=OFFICIAL_ARCHIVE)
    p.add_argument("--archive", type=Path, help="Use an already-downloaded original archive")
    p.add_argument("--report", type=Path, default=Path("/tmp/mimit_station_probe.json"))
    args = p.parse_args()
    if args.archive:
        info = inspect(args.archive, url=args.url)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            downloaded = Path(tmp) / Path(args.url).name
            download(args.url, downloaded)
            info = inspect(downloaded, url=args.url)
    info["inspected_at_utc"] = datetime.now(timezone.utc).isoformat()
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(info, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(info, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
