"""S03: download official Ecobonus documents into new immutable snapshots (stdlib only).

Seeds are the MIMIT updates list and the Ecobonus portal legislation list; every
official act/press page they link, and the documents those pages attach, are kept.
Existing files in raw/ are never touched: each run writes raw/<UTC stamp>/.
"""
import csv, hashlib, html, http.cookiejar, re, sys, time, urllib.request
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote, urljoin, urlsplit

RAW = Path(__file__).parent / "raw"
MIMIT = "https://www.mimit.gov.it"
INDEXES = [MIMIT + "/it/ecobonus-aggiornamenti?limit=0", "https://ecobonus.mimit.gov.it/normativa"]
EXTRA = ["https://www.gazzettaufficiale.it/eli/gu/2024/05/25/121/sg/pdf",
         MIMIT + "/it/note", "https://ecobonus.mimit.gov.it/note-legali"]
HOSTS = {"www.mimit.gov.it", "ecobonus.mimit.gov.it", "www.gazzettaufficiale.it"}
DOCUMENT = re.compile(r"\.(pdf|docx|xlsx|zip)$", re.I)


def clean(url):
    parts = urlsplit(url)
    path = quote(parts.path.replace("/index.php/", "/"), safe="/%")
    return f"https://{parts.netloc}{path}" + (f"?{parts.query}" if parts.query else "")


def links(body, base):
    # Restrict to the page content so menus and footers are not crawled.
    main = re.search(r"<main\b.*?</main>", body, re.S)
    for href in re.findall(r'href="([^"]+)"', main[0] if main else body):
        url = urljoin(base, html.unescape(href).strip())
        if urlsplit(url).netloc in HOSTS:
            yield url


def wanted(url):
    parts = urlsplit(url)
    path = parts.path.replace("/index.php/", "/")
    if DOCUMENT.search(path):
        return True
    if parts.netloc == "www.gazzettaufficiale.it":
        return path.startswith(("/eli/id/", "/atto/vediMenuHTML"))
    return (parts.netloc == "www.mimit.gov.it"
            and path.startswith(("/it/normativa/", "/it/notizie-stampa/"))
            and not path.endswith("/notifiche-e-avvisi")
            and re.search("ecobonus|incentiv", path, re.I) is not None)


def main():
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = RAW / stamp
    out.mkdir(parents=True)
    # (url, depth, parent): index=0, act/press page=1, its links=2. Depth 2 pages are not expanded.
    # URLs given on the command line are fetched as they are, without following links.
    queue = ([(u, 2, "") for u in sys.argv[1:]] if sys.argv[1:] else
             [(u, 0, "") for u in INDEXES] + [(u, 2, "") for u in EXTRA])
    seen, rows = set(), []
    # Normattiva serves article versions only inside a session, after the act page was opened.
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    act_page = ""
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
            headers = {"User-Agent": "research-data-collector"}
            if "/atto/caricaArticolo" in url:
                headers["Referer"] = act_page
            elif "/uri-res/" in url:
                act_page = url
            with opener.open(urllib.request.Request(url, headers=headers), timeout=180) as response:
                data, ctype = response.read(), response.headers.get_content_type()
            if b"Request Rejected" in data[:2000]:
                raise ValueError("request rejected by the site")
            if DOCUMENT.search(urlsplit(url).path) and ctype == "text/html":
                raise ValueError("expected a document, received HTML")
        except Exception as error:  # a blocked or missing document is recorded, never bypassed
            row["status"] = f"failed: {error}"
            rows.append(row)
            continue
        suffix = {"text/html": ".html", "application/pdf": ".pdf"}.get(ctype) or Path(urlsplit(url).path).suffix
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
