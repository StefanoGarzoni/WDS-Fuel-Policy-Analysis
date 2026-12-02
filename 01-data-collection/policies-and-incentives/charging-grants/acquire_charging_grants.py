"""S03: download official charging-grant documents into new immutable snapshots (stdlib only).

Seeds: the two MIMIT domestic charger bonus pages (2022-2024 and 2026-2030 editions) and the
MASE PNRR Investment 4.3 page. Act/notice/FAQ pages they link (depth 1) and the documents those
pages attach (depth 2) are kept. Each run writes raw/<UTC stamp>/ and its own manifest; existing
raw files are never touched. URLs given on the command line are fetched as they are.
"""
import csv, hashlib, html, re, sys, time, urllib.request
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote, urljoin, urlsplit

RAW = Path(__file__).parent / "raw"
MIMIT, MASE = "https://www.mimit.gov.it", "https://www.mase.gov.it"
INDEXES = [MIMIT + "/it/incentivi/bonus-colonnine-domestiche-2022",
           MIMIT + "/it/incentivi/bonus-colonnine-domestiche",
           MASE + "/pagina/investimento-4-3-installazione-di-infrastrutture-di-ricarica-elettrica-0"]
EXTRA = ["https://www.gazzettaufficiale.it/eli/id/2022/10/04/22A05633/sg",
         MIMIT + "/it/note", MASE + "/portale/note-legali-e-informativa-privacy"]
HOSTS = {"www.mimit.gov.it", "www.mase.gov.it", "www.gazzettaufficiale.it"}
DOCUMENT = re.compile(r"\.(pdf|docx|xlsx|zip|rar|7z)$", re.I)


def clean(url):
    parts = urlsplit(url)
    path = quote(parts.path.replace("/index.php/", "/"), safe="/%")
    return f"https://{parts.netloc}{path}" + (f"?{parts.query}" if parts.query else "")


def is_document(url):
    parts = urlsplit(url)
    return bool(DOCUMENT.search(parts.path)) or parts.path.startswith("/portale/documents/d/guest/")


def links(body, base):
    # Page content only, so menus and footers are not crawled.
    main = re.search(r"<main\b.*?</main>", body, re.S) or re.search(r"journal-content-article.*", body, re.S)
    for href in re.findall(r'href="([^"]+)"', main[0] if main else body):
        url = urljoin(base, html.unescape(href).strip())
        if urlsplit(url).netloc in HOSTS:
            yield url


def wanted(url):
    parts = urlsplit(url)
    if is_document(url):
        return "favicon" not in parts.path
    if parts.netloc == "www.gazzettaufficiale.it":
        return parts.path.startswith("/eli/id/")
    return (parts.netloc == "www.mimit.gov.it"
            and parts.path.startswith(("/it/normativa/", "/it/notizie-stampa/", "/it/assistenza/domande-frequenti/"))
            and re.search("colonnin|ricarica|automotive", parts.path, re.I) is not None)


def main():
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = RAW / stamp
    out.mkdir(parents=True)
    queue = ([(u, 2, "") for u in sys.argv[1:]] if sys.argv[1:] else
             [(u, 0, "") for u in INDEXES] + [(u, 2, "") for u in EXTRA])
    seen, rows = set(), []
    while queue:
        url, depth, parent = queue.pop(0)
        url = clean(url)
        if url in seen:
            continue
        seen.add(url)
        row = {"snapshot_file": "", "source_url": url, "linked_from": parent,
               "retrieved_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
               "sha256": "", "bytes": "", "content_type": "", "status": ""}
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 research-data-collector"})
            with urllib.request.urlopen(request, timeout=300) as response:
                data, ctype = response.read(), response.headers.get_content_type()
            if b"Request Rejected" in data[:2000]:
                raise ValueError("request rejected by the site")
            if is_document(url) and ctype == "text/html":
                raise ValueError("expected a document, received HTML")
        except Exception as error:  # a blocked or missing document is recorded, never bypassed
            row["status"] = f"failed: {error}"
            rows.append(row)
            continue
        suffix = ({"text/html": ".html", "application/pdf": ".pdf", "application/zip": ".zip"}.get(ctype)
                  or Path(urlsplit(url).path).suffix or "." + urlsplit(url).path.rsplit("-", 1)[-1][:4])
        name = f"{len(rows):03d}_{hashlib.sha256(url.encode()).hexdigest()[:12]}{suffix}"
        (out / name).write_bytes(data)
        row.update(snapshot_file=f"{stamp}/{name}", sha256=hashlib.sha256(data).hexdigest(),
                   bytes=len(data), content_type=ctype, status="ok")
        rows.append(row)
        if ctype == "text/html" and depth < 2:
            queue += [(u, depth + 1, url) for u in links(data.decode("utf-8", "replace"), url)
                      if wanted(clean(u))]
        time.sleep(1)
    manifest = RAW / f"SNAPSHOT_MANIFEST_{stamp}.csv"
    with manifest.open("x", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    failed = [r for r in rows if r["status"] != "ok"]
    print(f"{manifest.name}: {len(rows) - len(failed)} saved, {len(failed)} failed")
    for r in failed:
        print(r["status"], r["source_url"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
