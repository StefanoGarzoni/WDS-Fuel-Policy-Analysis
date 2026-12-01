"""Gap recovery S03: one bounded batch of official originals into a NEW raw/<UTC stamp>/ folder.

Never touches existing raw files. Gazzetta Ufficiale issues are fetched by ELI path and must be
complete (Content-Length equal, readable by pdftotext); a failure is recorded in the manifest,
never retried silently into a different source. Normattiva pages (non-authentic) support in-force dates only.
"""
import csv, hashlib, html, http.cookiejar, re, subprocess, sys, tempfile, time, urllib.request
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin

RAW = Path(__file__).resolve().parents[1] / "raw"
GU = "https://www.gazzettaufficiale.it/eli/gu/"
ISSUES = [  # (path, why)
    ("2012/06/26/147/so/129", "DL 83/2012 as first published"),
    ("2012/08/11/187/so/171", "L 134/2012: arts 17-bis..17-terdecies inserted"),
    ("2012/12/29/302/so/212", "L 228/2012 c. 559"),
    ("2013/02/12/36", "DM 11 gennaio 2013"),
    ("2014/11/11/262/so/85", "L 164/2014 art. 39"),
    ("2014/12/29/300/so/99", "L 190/2014 (17-undecies note)"),
    ("2007/12/28/300/so/285", "L 244/2007 (2008 budget): assessed"),
    ("2009/02/11/34", "DL 5/2009: assessed"),
    ("2009/04/11/85/so/49", "L 33/2009: assessed"),
    ("2010/03/26/71", "DL 40/2010: assessed"),
    ("2010/05/25/120", "L 73/2010: assessed"),
    ("2024/10/01/230", "GU notice of the DD 23 settembre 2024 (EVI-017)"),
    ("2026/07/07/155", "GU notice of the DPCM 10 giugno 2026 (EVI-003)"),
]
PAGES = ["https://www.gazzettaufficiale.it/eli/id/2024/10/01/24A05100/sg",
         "https://www.gazzettaufficiale.it/eli/id/2026/07/07/26A03342/sg"]
ACT = "https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legge:2012-06-22;83~art17-decies"
HEAD = {"User-Agent": "research-data-collector"}


def pdf_ok(data):
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "x.pdf"; p.write_bytes(data)
        r = subprocess.run(["pdftotext", str(p), "-"], capture_output=True)
        return data[:5] == b"%PDF-" and r.returncode == 0 and r.stderr.strip() == b"" and len(r.stdout) > 1000


def fetch(opener, url, referer=None, timeout=600):
    headers = dict(HEAD, **({"Referer": referer} if referer else {}))
    with opener.open(urllib.request.Request(url, headers=headers), timeout=timeout) as r:
        data, ctype = r.read(), r.headers.get_content_type()
        want = r.headers.get("Content-Length")
    if want and int(want) != len(data):
        raise ValueError(f"truncated download {len(data)} of {want} bytes")
    if b"Request Rejected" in data[:2000] or b"Normattiva - Errore" in data[:5000]:
        raise ValueError("request rejected or error page")
    if ctype == "application/pdf" and not pdf_ok(data):
        raise ValueError("pdf not readable by pdftotext")
    return data, ctype


def main():
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = RAW / stamp
    out.mkdir(parents=True)
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    # `--normattiva-only` repeats just the Normattiva part (used after the link pattern was fixed; same folder rule).
    full = "--normattiva-only" not in sys.argv
    queue = ([(GU + p + "/sg/pdf", why, "") for p, why in ISSUES] + [(u, "GU act page", "") for u in PAGES] if full else [])         + [(ACT, "Normattiva act page", "")]
    rows, seen = [], set()
    while queue:
        url, why, parent = queue.pop(0)
        if url in seen:
            continue
        seen.add(url)
        row = {"snapshot_file": "", "source_url": url, "linked_from": parent, "purpose": why,
               "retrieved_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
               "sha256": "", "bytes": "", "content_type": "", "status": ""}
        try:
            data, ctype = fetch(opener, url, referer=parent or None)
        except Exception as error:  # a blocked or damaged document is recorded, never bypassed
            row["status"] = f"failed: {error}"; rows.append(row); continue
        name = f"{len(rows):03d}_{hashlib.sha256(url.encode()).hexdigest()[:12]}" + (".pdf" if ctype == "application/pdf" else ".html")
        (out / name).write_bytes(data)
        row.update(snapshot_file=f"{stamp}/{name}", sha256=hashlib.sha256(data).hexdigest(), bytes=len(data), content_type=ctype, status="ok")
        rows.append(row)
        if url == ACT:  # every version of arts 17-bis..17-terdecies (idArticolo=17, idSottoArticolo 2..13)
            page = data.decode("utf-8", "replace")
            found = {}
            for href in re.findall(r"showArticle\('(/atto/caricaArticolo\?[^']+)'", page):
                href = html.unescape(href)
                m = re.search(r"art\.versione=(\d+)&.*art\.idArticolo=17&art\.idSottoArticolo=(\d+)&", href)
                if m and 2 <= int(m[2]) <= 13:
                    found.setdefault((int(m[2]), int(m[1])), urljoin("https://www.normattiva.it/atto/", re.sub(r"(art\.progressivo=0).*", r"\1", href)))
            queue += [(u, f"Normattiva art. 17 sub {k[0]} version {k[1]}", ACT) for k, u in sorted(found.items())]
        time.sleep(1)
    manifest = RAW / f"SNAPSHOT_MANIFEST_{stamp}.csv"
    with manifest.open("x", newline="", encoding="utf-8") as h:
        w = csv.DictWriter(h, fieldnames=rows[0]); w.writeheader(); w.writerows(rows)
    bad = [r for r in rows if r["status"] != "ok"]
    print(f"{manifest.name}: {len(rows) - len(bad)} saved, {len(bad)} failed")
    for r in bad:
        print(r["status"], r["source_url"])


if __name__ == "__main__":
    sys.exit(main())
