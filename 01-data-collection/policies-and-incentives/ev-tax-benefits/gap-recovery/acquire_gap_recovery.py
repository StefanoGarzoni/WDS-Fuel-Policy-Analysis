"""P04: one bounded batch of official originals into a NEW gap-recovery/raw/<UTC stamp>/ folder (stdlib only).

Run: python -I gap-recovery/acquire_gap_recovery.py
Writes gap-recovery/raw/<UTC>/<name>.<ext> and gap-recovery/raw/SNAPSHOT_MANIFEST_<UTC>.csv
(SHA-256, bytes, source URL, final URL, UTC retrieval time, HTTP status, content type).
Not ../raw/: the certified v2 test pins that folder to its two snapshots. Existing files are never touched.
A file whose HTTP status differs from the expected one stops the run; known access blocks are requested once
and recorded without saving a body, never bypassed.
"""
import csv, hashlib, sys, time, urllib.error, urllib.request
from datetime import datetime, timezone
from pathlib import Path

RAW = Path(__file__).resolve().parent / "raw"
UA = {"User-Agent": "research-data-collector"}
ARIANNA = "http://arianna.cr.piemonte.it/iterlegcoordweb/dettaglioLegge.do?urnLegge=urn:nir:regione.piemonte:legge:"
CAMPANIA = "https://www.regione.campania.it/normativa/userFile/documents/attachments/"
FILES = [  # (name, url, expected HTTP status)
    ("pie_lr9_2004_act", ARIANNA + "2004-05-14;9", 200),
    ("pie_lr18_2017_act", ARIANNA + "2017-11-22;18", 200),
    ("pie_lr33_2023_act", ARIANNA + "2023-11-30;33", 200),
    ("pie_tax_page_electric", "https://www.regione.piemonte.it/web/temi/tributi/tassa-automobilistica-bollo-auto/"
     "esenzioni-per-autoveicoli-elettrici-quelli-alimentati-gas-metano-gas-propano-liquido-gpl", 200),
    ("cam_lr36_2020_storico", CAMPANIA + "1906_36_2020LRStorico.pdf", 200),
    ("cam_lr36_2020_vigente", CAMPANIA + "1906_36_2020Vigente.pdf", 200),
    ("cam_lr24_2023_vigente", CAMPANIA + "2050_24_2023Alla20_2024.pdf", 200),
    ("cam_lr5_2021_vigente", "https://servizi-digitali.regione.campania.it/doc/ContributiEditoriaBibliotecheEd2026/"
     "3.%20Legge%20Regionale%2029%20giugno%202021,%20n.%205.pdf", 200),
    ("terms_campania", "https://www.regione.campania.it/note-legali", 200),
    ("terms_campania_robots", "https://www.regione.campania.it/robots.txt", 200),
    ("terms_servizi_digitali_robots", "https://servizi-digitali.regione.campania.it/robots.txt", 404),
    ("terms_piemonte_robots", "https://www.regione.piemonte.it/robots.txt", 200),
]
BLOCKED = [
    ("fr_legifrance_cibs_l421", "https://www.legifrance.gouv.fr/codes/section_lc/LEGITEXT000044595989/LEGISCTA000044598810/"),
    ("it_lom_normelombardia_lr10_2003", "https://normelombardia.consiglio.regione.lombardia.it/NormeLombardia/Accessibile/main.aspx?view=showdoc&iddoc=lr002003071400010"),
    ("de_bgbl_2025_342", "https://www.recht.bund.de/bgbl/1/2025/342/VO.html"),
]
SUFFIX = {"text/html": ".html", "application/pdf": ".pdf", "text/plain": ".txt"}
FIELDS = ["snapshot_file", "source_url", "final_url", "retrieved_at_utc", "http_status", "sha256", "bytes",
          "content_type", "status"]


def fetch(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
            return r.status, r.geturl(), r.headers.get_content_type(), r.read()
    except urllib.error.HTTPError as e:
        return e.code, url, e.headers.get_content_type() if e.headers else "", e.read()


def main():
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = RAW / stamp
    out.mkdir(parents=True)  # fails if the folder exists
    rows = []
    for name, url, expected in FILES:
        when = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        status, final, ctype, body = fetch(url)
        if status != expected:
            sys.exit(f"{name}: HTTP {status}, expected {expected}; run stopped, folder {out} incomplete")
        if name.startswith("pie_lr"):  # Arianna answers 200 with an error page
            assert b"B.U." in body, name
        if ctype == "application/pdf":
            assert body.startswith(b"%PDF"), name
        rel = f"{stamp}/{name}{SUFFIX.get(ctype, '.bin')}"
        (RAW / rel).write_bytes(body)
        rows.append(dict(snapshot_file=rel, source_url=url, final_url=final, retrieved_at_utc=when, http_status=status,
                         sha256=hashlib.sha256(body).hexdigest(), bytes=len(body), content_type=ctype, status="ok"))
        time.sleep(1)
    for name, url in BLOCKED:
        when = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        try:
            status, _, _, body = fetch(url)
            note = f"blocked: HTTP {status}" if status != 200 else (
                "blocked: rejected or empty response" if len(body) < 1000 else "reachable: not saved (re-check only)")
        except Exception as e:  # timeouts and resets are recorded as the block they are
            status, note = "", f"blocked: {type(e).__name__}"
        rows.append(dict(snapshot_file="", source_url=url, final_url="", retrieved_at_utc=when, http_status=status,
                         sha256="", bytes="", content_type="", status=note))
        time.sleep(1)
    with open(RAW / f"SNAPSHOT_MANIFEST_{stamp}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(stamp, sum(r["status"] == "ok" for r in rows), "saved;", [r["status"] for r in rows if r["status"] != "ok"])


if __name__ == "__main__":
    main()
