#!/usr/bin/env python3
"""Acquire public UNRAE originals and preserve evidence; no parsing or SQL claims."""
import argparse, datetime as dt, hashlib, json, re, time, zipfile
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, parse_qs, unquote, urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

BASE = "https://www.unrae.it"
INDEX = BASE + "/pubblicazioni/sintesi-statistica/5108/dati-storici"
LISTS = [
    BASE + "/dati-statistici/immatricolazioni/tag/2026",
    BASE + "/dati-statistici/dati-storici",
    BASE + "/pubblicazioni/sintesi-statistica",
    BASE + "/pubblicazioni/book-statistiche-annuali",
]
SEED_ARTICLES = [
    BASE + "/dati-statistici/immatricolazioni/7855/struttura-del-mercato-ottobre-2026",
    BASE + "/dati-statistici/immatricolazioni/3044/struttura-del-mercato-gennaio-2015",
    BASE + "/pubblicazioni/sintesi-statistica/7679/lauto-2025-sintesi-statistica-unrae",
    BASE + "/dati-statistici/dati-storici/2770/lauto-2012-2003-2012",
]
SEED_PDFS = [
    BASE + "/files/Book_UNRAE_2012.pdf",
    BASE + "/files/Book_UNRAE_2013_1.pdf",
    BASE + "/files/Book%20UNRAE%202016_588726509d8a9.pdf",
    BASE + "/files/Book_UNRAE_2025_69a1881ec0b09.pdf",
    BASE + "/files/auto%202009_5387365138c81.pdf",
    BASE + "/files/mercatoit_6ae8c2c8ed6cf.pdf",
    BASE + "/files/04%20Struttura%20del%20mercato%20Ottobre%202026_6ae8b92f925a8.pdf",
]
ARTICLE = re.compile(r"/(\d+)/([^/]+)$")
MONTHS = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()

def sha(b):
    return hashlib.sha256(b).hexdigest()

def allowed(url):
    u = urlsplit(url)
    return u.scheme == "https" and u.hostname in {"www.unrae.it", "unrae.it", "gw173.unrae.it", "mobile.unrae.it"}

class Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links = []
        self.anchor = None
    def handle_starttag(self, tag, attrs):
        if tag == "a":
            href = dict(attrs).get("href")
            self.anchor = [href, []] if href else None
    def handle_data(self, data):
        if self.anchor:
            self.anchor[1].append(data)
    def handle_endtag(self, tag):
        if tag == "a" and self.anchor:
            self.links.append((self.anchor[0], " ".join("".join(self.anchor[1]).split())))
            self.anchor = None

def links(data, base):
    p = Links()
    p.feed(data.decode("utf-8-sig", errors="replace"))
    for href, title in p.links:
        url = urljoin(base, href).split("#", 1)[0].replace(" ", "%20")
        if allowed(url):
            yield url, title

def article_match(url, title):
    m = ARTICLE.search(unquote(urlsplit(url).path).rstrip("/"))
    if not m:
        return None
    slug = m[2].lower()
    t = title.lower()
    if "struttura-del-mercato" in slug or re.search(r"\bstruttura\s+del\s+mercato\b", t):
        if any(s in slug for s in ("autocarri", "commerciali", "industriali", "motocicli")):
            return None
        return m[1], "monthly_structure"
    if re.search(r"(?:lauto|l-auto|auto-)\d{4}", slug) or re.search(r"l[’']auto\s+\d{4}", t):
        return m[1], "annual_summary"
    if ("book" in slug and re.search(r"20\d{2}", slug)) or ("book" in t and re.search(r"20\d{2}", t)):
        return m[1], "annual_book"
    return None

def month_key(url, title):
    s = unquote(urlsplit(url).path) + " " + title
    m = re.search(r"(" + "|".join(MONTHS) + r")[\s\-_/]+(20\d{2})", s, re.I)
    return f"{m[2]}-{MONTHS.index(m[1].lower())+1:02d}" if m else None

def self_test():
    sample = b'<a href="/dati-statistici/immatricolazioni/3044/struttura-del-mercato-gennaio-2015">Struttura del mercato</a><a href="/files/test%20file.pdf">PDF</a>'
    ll = list(links(sample, BASE))
    assert article_match(*ll[0]) == ("3044", "monthly_structure")
    assert month_key(*ll[0]) == "2015-01"
    assert ll[1][0].endswith("test%20file.pdf")
    assert article_match(BASE+"/x/23/struttura-del-mercato-autocarri-2026", "") is None
    assert not allowed("https://example.com/files/test.pdf")
    print("SELF_TEST_PASS")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    self_test()
    if args.self_test:
        return
    if not args.out:
        ap.error("--out is required")
    root = args.out.resolve()
    root.mkdir(parents=True, exist_ok=False)
    (root/"html").mkdir()
    (root/"pdf").mkdir()
    manifest = {"schema": 1, "started_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
                "scope": "UNRAE public passenger-car market structure, annual statistical summaries and historical total-market books",
                "indexes": [], "articles": [], "attachments": [], "failures": [], "limitations": []}
    articles, attachments, index_seen = {}, {}, set()

    def get(url):
        if not allowed(url):
            raise ValueError("non-UNRAE URL")
        for attempt in range(3):
            time.sleep(0.5)
            try:
                with urlopen(Request(url, headers={"User-Agent": "WDS academic source acquisition/1.0", "Accept": "*/*"}), timeout=45) as res:
                    final = res.geturl()
                    if not allowed(final):
                        raise ValueError("non-UNRAE redirect: "+final)
                    return res.read(), final
            except HTTPError as exc:
                if exc.code not in (408, 429, 500, 502, 503, 504) or attempt == 2:
                    raise
            except (URLError, TimeoutError):
                if attempt == 2:
                    raise
            time.sleep(2**attempt)
        raise RuntimeError("unreachable")

    def failure(stage, url, exc):
        manifest["failures"].append({"stage": stage, "url": url, "error": str(exc)})
        print("FAILED", stage, url, str(exc), flush=True)

    def save_html(data, url):
        name = "html/"+sha(data)+".html"
        (root/name).write_bytes(data)
        return {"path": name, "sha256": sha(data), "bytes": len(data), "final_url": url}

    def add_article(url, title, discovered):
        matched = article_match(url, title)
        if not matched:
            return
        id_, kind = matched
        if id_ not in articles:
            articles[id_] = {"id": id_, "kind": kind, "url": url, "title": title,
                             "month_hint": month_key(url, title) if kind == "monthly_structure" else None,
                             "discovered_on": []}
        if discovered not in articles[id_]["discovered_on"]:
            articles[id_]["discovered_on"].append(discovered)

    def add_pdf(url, article_id=None, title=""):
        if not allowed(url):
            return
        if url not in attachments:
            attachments[url] = {"url": url, "article_ids": [], "titles": []}
        a = attachments[url]
        if article_id and article_id not in a["article_ids"]:
            a["article_ids"].append(article_id)
        if title and title not in a["titles"]:
            a["titles"].append(title)

    def index(url):
        if url in index_seen:
            return []
        index_seen.add(url)
        try:
            data, final = get(url)
            ll = list(links(data, final))
            if not ll:
                raise ValueError("no links parsed")
            rec = {"url": url, **save_html(data, final), "links": len(ll)}
            manifest["indexes"].append(rec)
            for u, t in ll:
                add_article(u, t, url)
            print("INDEX", len(ll), "links", len(articles), "target articles", url, flush=True)
            return ll
        except Exception as exc:
            failure("index", url, exc)
            return []

    index(INDEX)
    for listing in LISTS:
        # Follow actual same-list pagination links; no guessed article IDs.
        queue = [listing]
        processed = set()
        while queue and len(processed) < 40:
            url = queue.pop(0)
            if url in processed:
                continue
            processed.add(url)
            for u, t in index(url):
                up, lp = urlsplit(u), urlsplit(listing)
                if up.path.rstrip("/") == lp.path.rstrip("/") and "page" in parse_qs(up.query) and u not in processed and u not in queue:
                    queue.append(u)
        if queue:
            manifest["limitations"].append("Pagination cap reached: "+listing)
    for u in SEED_ARTICLES:
        add_article(u, "", "verified_seed")
    for u in SEED_PDFS:
        add_pdf(u, title="verified_seed")
    # Article pages may contain a related-publication list. Preserve the HTML
    # and collect only their attachment links, not related article downloads.
    ordered = sorted(articles.values(), key=lambda a: (a["kind"], a["month_hint"] or "", a["id"]))
    for i, a in enumerate(ordered, 1):
        try:
            data, final = get(a["url"])
            a.update(save_html(data, final))
            candidates = [(u,t) for u,t in links(data, final)
                          if "/files/" in urlsplit(u).path and urlsplit(u).path.lower().endswith(".pdf")]
            # Main attachment is normally the first PDF. Keep relevant attachments
            # as well; exclude global footer/privacy downloads.
            matches = [(u,t) for u,t in candidates if not re.search(
                r"privacy|informativa|regolamento|statuto|codice.etico|npi_elenco", unquote(u), re.I)]
            if not matches:
                raise ValueError("no PDF attachment found")
            # Archive all non-footer PDF links on this targeted article; QA will
            # determine whether each is the actual report or a related artifact.
            for u,t in dict(matches).items():
                add_pdf(u, a["id"], t)
            a["attachment_urls"] = sorted(set(u for u,t in matches))
            print(f"ARTICLE {i}/{len(ordered)} {a['id']} {a['kind']} PDFs={len(a['attachment_urls'])}", flush=True)
        except Exception as exc:
            failure("article", a["url"], exc)
        manifest["articles"].append(a)

    for i, a in enumerate(sorted(attachments.values(), key=lambda a:a["url"]), 1):
        try:
            data, final = get(a["url"])
            if not data.startswith(b"%PDF-") or b"%%EOF" not in data[-4096:]:
                raise ValueError("response is not a complete PDF")
            digest = sha(data)
            name = "pdf/"+digest+".pdf"
            (root/name).write_bytes(data)
            a.update({"path": name, "sha256": digest, "bytes": len(data), "final_url": final,
                      "retrieved_utc": dt.datetime.now(dt.timezone.utc).isoformat()})
            print(f"PDF {i}/{len(attachments)} {len(data)} bytes {digest[:12]}", flush=True)
        except Exception as exc:
            failure("pdf", a["url"], exc)
        manifest["attachments"].append(a)

    expected = {f"{y}-{m:02d}" for y in range(2012, 2027) for m in range(1,13)
                if (y,m) >= (2012,12) and (y,m) <= (2026,10)}
    discovered = {a["month_hint"] for a in ordered if a["kind"]=="monthly_structure" and a["month_hint"]}
    manifest["monthly_discovery"] = {"expected_reference_window": "2012-12–2026-10",
        "month_hints": sorted(discovered), "undiscovered_month_hints": sorted(expected-discovered),
        "warning": "Title-derived hints are not verified PDF period coverage; joint-month reports and revisions need profiling."}
    ok = [a for a in manifest["attachments"] if "sha256" in a]
    manifest["finished_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
    manifest["summary"] = {"index_pages":len(manifest["indexes"]), "articles":len(ordered),
        "pdf_urls_ok":len(ok), "unique_pdf_files":len({a["sha256"] for a in ok}),
        "failures":len(manifest["failures"]), "monthly_hints":len(discovered)}
    (root/"manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
    bundle = root.with_suffix(".zip")
    with zipfile.ZipFile(bundle, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=3, allowZip64=True) as z:
        for f in sorted(root.rglob("*")):
            if f.is_file():
                z.write(f, f.relative_to(root))
    with zipfile.ZipFile(bundle) as z:
        if z.testzip() is not None:
            raise RuntimeError("ZIP CRC failed")
    print("UNRAE_ACQUISITION_RESULT", json.dumps(manifest["summary"]), flush=True)
    print("ZIP", bundle, flush=True)
    print("SHA256", sha(bundle.read_bytes()), flush=True)
    print("ACQUISITION_COMPLETE_WITH_LIMITS" if manifest["failures"] or manifest["limitations"] else "ACQUISITION_RUN_COMPLETE", flush=True)

if __name__ == "__main__":
    main()
