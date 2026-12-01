"""S03: snapshot the Regione Lombardia vehicle-limitation documents (stdlib only).

The seed is the regional "permanent measures" page. Every PDF/PNG it offers is kept,
except the folders on biomass heating, open burning and livestock effluents.
URLs given on the command line (same official host) are fetched instead, without following links.
Existing files in raw/ are never touched: each run writes raw/<UTC stamp>/.
"""
import csv, hashlib, html, re, sys, time, urllib.request
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote, unquote_plus, urljoin, urlsplit

RAW = Path(__file__).parent / "raw"
SITE = "https://www.regione.lombardia.it"
PAGE = SITE + "/ambiente-e-territorio/qualita-dell-aria/misure-permanenti-per-migliorare-la-qualita-dell-aria"
EXTRA = [SITE + "/attivita-istituzionali/comunicazione-istituzionale/policy/note-legali", SITE + "/robots.txt"]
FOLDER = "/red-misure-permanenti-per-migliorare-qualita-aria/"
OUT_OF_SCOPE = ("biomassa-legnosa", "combustione-in-loco", "copertura-stoccaggi")
DOCUMENT = re.compile(r"\.(pdf|png)$", re.I)


def document_links(body):
    """Return (in_scope, excluded) absolute URLs of the page's documents, in page order."""
    found = {}
    for href in re.findall(r'href="([^"]+)"', body):
        url = urljoin(PAGE, html.unescape(href).strip())
        parts = urlsplit(url)
        if parts.netloc == "www.regione.lombardia.it" and FOLDER in parts.path and DOCUMENT.search(parts.path):
            found[SITE + quote(parts.path, safe="/%+")] = not any(k in parts.path for k in OUT_OF_SCOPE)
    return [u for u, keep in found.items() if keep], [u for u, keep in found.items() if not keep]


def fetch(url, out, rows, parent, name):
    row = {"snapshot_file": "", "source_url": url, "linked_from": parent,
           "retrieved_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "sha256": "", "bytes": "", "content_type": "", "last_modified": "", "status": ""}
    rows.append(row)
    data = None
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "research-data-collector"})
        with urllib.request.urlopen(request, timeout=180) as response:
            data, ctype = response.read(), response.headers.get_content_type()
            modified = response.headers.get("Last-Modified", "")
            if urlsplit(response.geturl()).netloc != "www.regione.lombardia.it":
                raise ValueError("redirected off the official host")
        if DOCUMENT.search(urlsplit(url).path):
            if not data.startswith((b"%PDF", b"\x89PNG")):
                raise ValueError("response is not the expected PDF/PNG")
        target = out / name
        with open(target, "xb") as handle:
            handle.write(data)
        row.update(snapshot_file=target.relative_to(RAW).as_posix(), sha256=hashlib.sha256(data).hexdigest(),
                   bytes=len(data), content_type=ctype, last_modified=modified, status="ok")
    except Exception as error:
        row["status"] = f"failed: {error}"[:200]
        data = None
    print(row["status"], url)
    time.sleep(1)
    return data


def safe_name(number, url):
    stem = re.sub(r"[^A-Za-z0-9._-]+", "_", unquote_plus(urlsplit(url).path.rsplit("/", 1)[-1]))
    return f"{number:02d}_{stem[-90:]}"


def main():
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = RAW / stamp
    out.mkdir(parents=True)
    rows = []
    for number, url in enumerate(sys.argv[1:], 1):
        if urlsplit(url).netloc != "www.regione.lombardia.it":
            raise SystemExit("only the official regional host is allowed")
        fetch(url, out, rows, "official URL given on the command line", safe_name(number, url))
    page = None if sys.argv[1:] else fetch(PAGE, out, rows, "", "00_page.html")
    if page is not None:
        wanted, excluded = document_links(page.decode("utf-8", "replace"))
        for number, url in enumerate(wanted, 1):
            fetch(url, out, rows, PAGE, safe_name(number, url))
        rows += [dict.fromkeys(rows[0], "") | {"source_url": u, "linked_from": PAGE,
                 "status": "excluded: not a vehicle-circulation measure folder"} for u in excluded]
    if not sys.argv[1:]:
        fetch(EXTRA[0], out, rows, "", "note_legali.html")
        fetch(EXTRA[1], out, rows, "", "robots.txt")
    with open(RAW / f"SNAPSHOT_MANIFEST_{stamp}.csv", "x", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    failed = sum(r["status"].startswith("failed") for r in rows)
    print(f"{sum(r['status'] == 'ok' for r in rows)} ok, {failed} failed")
    return 1 if failed or not any(r["status"] == "ok" for r in rows) else 0


if __name__ == "__main__":
    sys.exit(main())
