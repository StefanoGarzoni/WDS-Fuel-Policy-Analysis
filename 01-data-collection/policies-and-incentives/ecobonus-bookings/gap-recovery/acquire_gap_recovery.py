"""S03 gap recovery: archive the selected official pages as one new immutable snapshot folder.

Usage: python -I acquire_gap_recovery.py   (refuses to overwrite an existing folder)
Writes raw/<UTC>/NN_<name>.<ext> and raw/SNAPSHOT_MANIFEST_<UTC>.csv. Fails on any non-200 answer.
"""
import csv
import datetime as dt
import hashlib
import sys
import urllib.request
from pathlib import Path

RAW = Path(__file__).resolve().parent.parent / "raw"
UA = "Mozilla/5.0 (compatible; research-archiver/1.0)"  # generic client name, no personal data
PAGES = [  # (file name, URL, role); all paths allowed by the sites' robots.txt read on 2026-12-03
    ("01_R1_mimit_release_20240705.html",
     "https://www.mimit.gov.it/it/notizie-stampa/ecobonus-dopo-un-mese-utilizzate-il-61-delle-risorse-stanziate-l80-delle-prenotazioni-prevede-una-rottamazione",
     "R1"),
    ("02_R2_mimit_release_20240807.html",
     "https://www.mimit.gov.it/it/notizie-stampa/automotive-urso-verso-nuovo-piano-incentivi-programma-sara-pluriennale",
     "R2"),
    ("03_P1_portal_faq.html", "https://ecobonus.mimit.gov.it/domande-frequenti", "P1"),
    ("04_mimit_note_legali.html", "https://www.mimit.gov.it/it/note", "terms"),
    ("05_portal_note_legali.html", "https://ecobonus.mimit.gov.it/note-legali", "terms"),
    ("06_mimit_robots.txt", "https://www.mimit.gov.it/robots.txt", "terms"),
    ("07_portal_robots.txt", "https://ecobonus.mimit.gov.it/robots.txt", "terms"),
]


def main():
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    folder = RAW / stamp
    folder.mkdir()  # raises if it exists: never overwrite a snapshot
    rows = []
    for name, url, role in PAGES:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=60) as r:
            body, status, final = r.read(), r.status, r.geturl()
            ctype = r.headers.get("Content-Type", "")
        if status != 200 or not body:
            sys.exit(f"FAILED {status} {url}")
        retrieved = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        (folder / name).write_bytes(body)
        rows.append({"raw_file_path": f"raw/{stamp}/{name}", "sha256": hashlib.sha256(body).hexdigest(),
                     "size_bytes": len(body), "retrieved_at_utc": retrieved, "http_status": status,
                     "content_type": ctype, "method": "HTTP GET (python urllib)", "role": role,
                     "page_url": url, "final_url": final})
        print(status, len(body), name)
    with open(RAW / f"SNAPSHOT_MANIFEST_{stamp}.csv", "x", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(stamp)


if __name__ == "__main__":
    main()
