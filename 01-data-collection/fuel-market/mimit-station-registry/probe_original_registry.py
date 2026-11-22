#!/usr/bin/env python3
"""Profile exact original MIMIT station REGISTRY archives without extracting tar paths.

This S04 *source schema* probe observes every daily member's CSV heading and
a few example rows; full statistical QA belongs to a separate step.
No synthetic data is ever represented as an actual archive observation.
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
from datetime import datetime
from pathlib import Path

DATE_IN_NAME = re.compile(r"(20\d{6})")
CANONICAL = lambda s: re.sub(r"[\s_]+", "", s.strip().casefold())


def probe(path: Path, sample_rows: int = 3) -> dict:
    path = Path(path)
    with path.open("rb") as fp:
        sha = hashlib.file_digest(fp, "sha256").hexdigest()
    output = {
        "archive_filename": path.name, "archive_size_bytes": path.stat().st_size,
        "archive_sha256": sha, "daily_csv_members": 0,
        "members_without_date": [], "observed_dates": [],
        "header_variants": {}, "delimiter_counts": {},
        "sampled_row_count": 0, "malformed_sample_rows": 0,
        "field_nonempty_counts_in_sample": {}, "first_members": [],
    }
    fields = collections.Counter()
    with tarfile.open(path, "r:gz") as t:
        for member in t:
            if not member.isfile() or not member.name.lower().endswith(".csv"):
                continue
            output["daily_csv_members"] += 1
            match = DATE_IN_NAME.search(member.name)
            day = None
            if match:
                try:
                    day = datetime.strptime(match.group(1), "%Y%m%d").date().isoformat()
                    output["observed_dates"].append(day)
                except ValueError:
                    pass
            if day is None:
                output["members_without_date"].append(member.name)
            file = t.extractfile(member)
            if file is None:
                raise ValueError("Cannot open source member " + member.name)
            with file, io.TextIOWrapper(file, encoding="utf-8-sig", errors="replace", newline="") as stream:
                lookahead = [stream.readline().rstrip("\r\n") for _ in range(15)]
                header_info = None
                for i, line in enumerate(lookahead):
                    delim = ";" if line.count(";") > line.count("|") else "|"
                    tokens = next(csv.reader([line], delimiter=delim))
                    norm = [CANONICAL(v) for v in tokens]
                    if "idimpianto" in norm and len(tokens) >= 3:
                        header_info = (i, delim, tokens)
                        break
                if not header_info:
                    raise ValueError("Missing station ID in original registry header: " + member.name)
                idx, delim, columns = header_info
                key = delim.join(columns)
                output["header_variants"][key] = output["header_variants"].get(key, 0) + 1
                output["delimiter_counts"][delim] = output["delimiter_counts"].get(delim, 0) + 1
                observations = []
                for line in lookahead[idx + 1:]:
                    if line:
                        observations.append(line)
                for _ in range(max(0, sample_rows - len(observations))):
                    nxt = stream.readline()
                    if nxt:
                        observations.append(nxt.rstrip("\r\n"))
                if len(output["first_members"]) < 3:
                    output["first_members"].append({
                        "name": member.name, "date": day, "metadata_lines": lookahead[:idx],
                        "columns": columns, "delimiter": delim,
                        "sample_records": [
                            list(csv.reader([line], delimiter=delim))[0]
                            for line in observations[:2]
                        ],
                    })
                for line in observations[:sample_rows]:
                    values = next(csv.reader([line], delimiter=delim))
                    output["sampled_row_count"] += 1
                    if len(values) != len(columns):
                        output["malformed_sample_rows"] += 1
                    for c, value in zip(columns, values):
                        if value.strip():
                            fields[c] += 1
    if not output["daily_csv_members"]:
        raise ValueError("No station registry CSV members in original archive")
    output["field_nonempty_counts_in_sample"] = dict(fields)
    output["unique_observed_dates"] = len(set(output["observed_dates"]))
    output["first_observed_date"] = min(output["observed_dates"]) if output["observed_dates"] else None
    output["last_observed_date"] = max(output["observed_dates"]) if output["observed_dates"] else None
    return output


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    info = probe(args.archive)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(info, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in info.items() if k not in ("first_members", "field_nonempty_counts_in_sample", "observed_dates")}, ensure_ascii=False, indent=2))
    for x in info["first_members"][:2]:
        print("REGISTRY_FIELDS", x["date"], x["columns"])
        print("REGISTRY_SAMPLE", x["sample_records"][:1])


if __name__ == "__main__":
    main()
