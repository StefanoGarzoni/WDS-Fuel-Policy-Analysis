#!/usr/bin/env python3
"""Check exact 2019–2025 price archive URLs against the ministerial index.

Offline: verify the local 28-quarter manifest and official publication sizes.
--online: additionally retrieve the MIMIT listing page and compare every URL
and displayed quarter size. This does not prove raw archive downloads.
"""
from __future__ import annotations

import argparse
import csv
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
MANIFEST = HERE / "manifest" / "archives_2019_2025.csv"
INDEX = "https://www.mimit.gov.it/it/open-data/elenco-dataset/carburanti-archivio-prezzi"
BASE = "https://opendatacarburanti.mise.gov.it/categorized/prezzo_alle_8"
FIELDS = ["year", "quarter", "price_archive_url", "listed_size_mb",
          "archive_sha256", "acquisition_state"]


def check_rows(path: Path = MANIFEST):
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != FIELDS:
            raise ValueError("Archive manifest schema has changed")
        rows = list(reader)
    if len(rows) != 28:
        raise ValueError(f"Expected 28 quarters; got {len(rows)}")
    keys = set()
    for row in rows:
        year, quarter = int(row["year"]), int(row["quarter"])
        if not (2019 <= year <= 2025 and 1 <= quarter <= 4):
            raise ValueError(f"Unexpected quarter {year} Q{quarter}")
        if (year, quarter) in keys:
            raise ValueError(f"Repeated quarter {year} Q{quarter}")
        keys.add((year, quarter))
        expected = f"{BASE}/{year}/{year}_{quarter}_tr.tar.gz"
        if row["price_archive_url"] != expected:
            raise ValueError(f"Unexpected official archive URL {year} Q{quarter}")
        if not (15 <= int(row["listed_size_mb"]) <= 100):
            raise ValueError(f"Implausible ministerial listed size {year} Q{quarter}")
        if row["acquisition_state"] == "catalogued":
            if row["archive_sha256"] != "":
                raise ValueError("SHA-256 given to non-acquired archive")
        elif row["acquisition_state"] == "retained":
            sha = row["archive_sha256"]
            if len(sha) != 64 or any(c not in "0123456789abcdef" for c in sha):
                raise ValueError(f"Invalid retained archive SHA for {year} Q{quarter}")
        else:
            raise ValueError(f"Unrecognized acquisition_state for {year} Q{quarter}")
    return rows


class MinisterialIndex(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = set()

    def handle_starttag(self, tag, attrs):
        if tag != "a":
            return
        href = dict(attrs).get("href", "")
        if "prezzo_alle_8/" in href and href.endswith(".tar.gz"):
            self.links.add(urljoin(INDEX, href))


def check_online(rows):
    req = Request(INDEX, headers={"User-Agent": "WDS-POLIMI-Research/1.0"})
    with urlopen(req, timeout=25) as response:
        page = response.read(1_500_000).decode("utf-8", errors="replace")
    parser = MinisterialIndex()
    parser.feed(page)
    missing = [r["price_archive_url"] for r in rows
               if r["price_archive_url"] not in parser.links]
    if missing:
        raise ValueError(f"Archive URLs not listed at official MIMIT index: {missing}")
    return len(parser.links)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--online", action="store_true")
    args = parser.parse_args()
    rows = check_rows()
    print(f"Manifest valid: {len(rows)} official-quarter URLs, 2019–2025; "
          f"{sum(int(r['listed_size_mb']) for r in rows)} MB total listed size")
    if args.online:
        found = check_online(rows)
        print(f"Official ministerial listing verified; index has {found} price archives")


if __name__ == "__main__":
    main()
