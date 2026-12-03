"""Post-S09 P04: one acquisition batch for local-emission-zones gap recovery (stdlib only).

Writes gap-recovery/raw/<UTC stamp>/ and gap-recovery/raw/SNAPSHOT_MANIFEST_<stamp>.csv (exclusive create).
Never touches ../raw/: the certified v1 regression asserts exactly 47 files there.
Each row records URL, final URL, HTTP status, UTC retrieval time, SHA-256, size, content type and Last-Modified.
"""
import csv, hashlib, sys, time, urllib.error, urllib.request
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

RAW = Path(__file__).resolve().parent / "raw"
RL = "https://www.regione.lombardia.it"
BZ = "https://baranzate-api.municipiumapp.it/s3/501/allegati/ufficio-tecnico/"
# (file name or "" = record only, URL, how it was found, expected magic)
BATCH = [
    ("01_dgr-4843_2025-e-allegati.pdf", BZ + "dgr-4843_2025-e-allegati.pdf",
     "web search Q1; copy of DGR 4843/2025 with annexes republished by Comune di Baranzate", b"%PDF"),
    ("02_rl_rlaoot1_2025_2662.pdf", BZ + "rl_rlaoot1_2025_2662.pdf",
     "web search Q1; Regione Lombardia DG Ambiente e Clima letter to Fascia 1 municipalities, republished by Comune di Baranzate", b"%PDF"),
    ("03_FAQ_aggiornamento_28_luglio_2025.pdf", RL + "/content/dam/rl/canali-tematici-servizi/06-ambiente-e-territorio/"
     "20-qualita-dell-aria/red-misure-permanenti-per-migliorare-qualita-aria/allegati/1_FAQ+aggiornamento+28+luglio+2025.pdf",
     "web search Q3; official regional host", b"%PDF"),
    ("", RL + "/wps/wcm/connect/4282e8f2-786b-4385-832e-d52506347332/Allegato+1+DGR+4843+del+28-07-2025.pdf"
     "?MOD=AJPERES&CACHEID=ROOTWORKSPACE-4282e8f2-786b-4385-832e-d52506347332-pxlfj27",
     "official Annex 1 URL of LEZ-002, re-checked; expected to fail (moved to 404)", b"%PDF"),
    ("04_baranzate_robots.txt", "https://baranzate-api.municipiumapp.it/robots.txt", "access evidence of the municipal host", b""),
]
HOSTS = {"www.regione.lombardia.it", "baranzate-api.municipiumapp.it"}
FIELDS = ["snapshot_file", "source_url", "final_url", "found_via", "retrieved_at_utc", "http_status", "sha256", "bytes",
          "content_type", "last_modified", "status"]


def fetch(name, url, found, magic, out):
    row = dict.fromkeys(FIELDS, "") | {"source_url": url, "found_via": found,
                                       "retrieved_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "research-data-collector"})
        try:
            resp = urllib.request.urlopen(req, timeout=180)
        except urllib.error.HTTPError as e:  # keep the status of error answers (e.g. robots.txt 404)
            resp = e
        with resp:
            data = resp.read()
            row.update(final_url=resp.geturl(), http_status=resp.status, content_type=resp.headers.get_content_type(),
                       last_modified=resp.headers.get("Last-Modified", ""), bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
        if urlsplit(row["final_url"]).netloc not in HOSTS:
            raise ValueError("redirected off the expected host")
        if magic and not data.startswith(magic):
            raise ValueError(f"not the expected document (final URL {row['final_url']})")
        if not name:
            raise ValueError("record-only URL unexpectedly answered with the document; not stored")
        with open(out / name, "xb") as handle:
            handle.write(data)
        row.update(snapshot_file=f"{out.name}/{name}", status="ok")
    except Exception as error:
        row["status"] = f"failed: {error}"[:200]
    print(row["status"], row["http_status"], url)
    time.sleep(1)
    return row


def main():
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = RAW / stamp
    out.mkdir(parents=True)
    rows = [fetch(*item, out) for item in BATCH]
    with open(RAW / f"SNAPSHOT_MANIFEST_{stamp}.csv", "x", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    stored = sum(r["status"] == "ok" for r in rows)
    print(f"{stamp}: {stored} stored, {len(rows) - stored} not stored")
    # The record-only URL is expected to fail; every other item must be stored.
    return 0 if stored == len([b for b in BATCH if b[0]]) else 1


if __name__ == "__main__":
    sys.exit(main())
