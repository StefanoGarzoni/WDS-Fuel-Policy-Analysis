"""S03: acquire (or verify offline) the MIMIT press archive /it/notizie-stampa (decisions D3, D8, D9, D10).

usage:
  python acquire_official_press.py acquire [--listings-only]   # NEW snapshot raw/<UTC stamp>/ (network); never overwrites raw/
  python acquire_official_press.py complete <stamp>   # NEW snapshot with only the items of <stamp>'s stored listings not ok there
  python acquire_official_press.py verify    # offline: re-hash every manifest row, no missing or unlisted files; only SUPERSEDED_ORPHANS may lack a manifest
  python acquire_official_press.py selftest   # offline: parser and challenge-detection checks

Method (README "Acquisition (S03)"): plain HTTP, user agent research-data-collector, 1 s between requests, no
credentials, no proxy, mirror or web archive. robots.txt is stored first and every URL is checked against it.
Retries only on HTTP 5xx and network errors. The run stops at the first refusal (HTTP 403/409/429 or a WAF /
bot-challenge page, EUS-002 lesson), recorded as "blocked". Whole archive, no topical filter (D10). Images, video
and attachments are not downloaded (S01 exclusions); attachment links of item pages are recorded as manifest rows
of kind attachment_link with status "not downloaded (S01 exclusion)". Listings are fetched first; items are
fetched only if the archive matches the S02 read (about 90 pages x 20 items), otherwise the run stops for review.
"""
import csv, hashlib, re, sys, time, urllib.error, urllib.parse, urllib.request, urllib.robotparser
from datetime import datetime, timezone
from pathlib import Path

RAW = Path(__file__).resolve().parent / "raw"
SITE = "https://www.mimit.gov.it"
ARCHIVE = SITE + "/it/notizie-stampa"
NOTICE = SITE + "/it/note"
COLUMNS = "snapshot_file,url,kind,linked_from,retrieved_at_utc,http_status,sha256,bytes,content_type,status".split(",")
MAX_PAGES, MAX_ITEMS = 110, 2200  # S02 read: 90 pages x 20 = ~1,800; beyond this the volume needs review first
# WAF / bot-challenge signatures. Not a bare "captcha": every normal MIMIT page loads a Joomla reCAPTCHA plugin for
# its feedback form, which stopped snapshot 20261204T144645Z as a false block (OP-001).
CHALLENGE = [b"awsWafCookieDomainList", b"challenge-platform", b"cf-chl", b"<title>Just a moment...", b"Request Rejected",
             b"_Incapsula_Resource", b"<title>Access Denied", b"g-recaptcha-response", b"hcaptcha.com/1/api.js"]
# Snapshot folders known to have no manifest, reported by verify instead of failing it. Any other orphan fails.
SUPERSEDED_ORPHANS = {"20261204T144724Z": "OP-002: run killed with its agent session before the manifest was written; superseded"}
ATTACH = re.compile(r"\.(pdf|docx?|xlsx?|pptx?|odt|ods|odp|rtf|zip|rar|7z|p7m|csv|xml|mp4|mp3)(?:[?#]|$)", re.I)


class Blocked(Exception):
    pass


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def challenge(body):
    head = body[:20000]
    return next((m.decode() for m in CHALLENGE if m.lower() in head.lower()), None)


def listing_items(html):
    """(href, list-date text) per archive entry: the h2 link of each list-title <li>."""
    out = []
    for li in re.findall(r'<li[^>]*class="list-title[^"]*"[^>]*>(.*?)</li>', html, re.S):
        a = re.search(r'<h2[^>]*>\s*<a[^>]*href="([^"]+)"', li)
        d = re.search(r'<p class="list-date[^"]*">\s*([^<]*?)\s*</p>', li)
        if a:
            out.append((a.group(1), d.group(1) if d else ""))
    return out


def page_count(html):
    m = re.search(r"Pagina\s+\d+\s+di\s+(\d+)", html)
    return int(m.group(1)) if m else None


class Run:
    def __init__(self, stamp):
        self.stamp, self.rows, self.dir, self.n = stamp, [], RAW / stamp, 0
        self.dir.mkdir(parents=True)  # fails if the snapshot folder exists: raw/ is never rewritten
        self.robots = None
        # manifest written row by row and flushed, so a killed run still lists every stored file (OP-002)
        self.f = (RAW / f"SNAPSHOT_MANIFEST_{stamp}.csv").open("x", newline="", encoding="utf-8")
        self.w = csv.DictWriter(self.f, fieldnames=COLUMNS, lineterminator="\n")
        self.w.writeheader()
        self.f.flush()

    def row(self, **kw):
        self.rows.append({c: kw.get(c, "") for c in COLUMNS})
        self.w.writerow(self.rows[-1])
        self.f.flush()

    def get(self, name, url, kind, linked=""):
        if self.robots and not self.robots.can_fetch("research-data-collector", url):
            self.row(url=url, kind=kind, linked_from=linked, retrieved_at_utc=now(), status="skipped: disallowed by robots.txt")
            return None
        t, code, err = now(), None, ""
        for attempt in range(3):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "research-data-collector", "Accept": "text/html,text/plain"})
                with urllib.request.urlopen(req, timeout=60) as r:
                    body, code, ct = r.read(), r.status, r.headers.get("Content-Type", "")
                err = ""
            except urllib.error.HTTPError as e:
                body, code, ct, err = e.read() or b"", e.code, e.headers.get("Content-Type", ""), f"HTTP {e.code}"
            except Exception as e:  # network error: retried
                body, code, ct, err = b"", None, "", f"network: {e}"
            time.sleep(1)
            if code is not None and code < 500:
                break
            time.sleep(5 * (attempt + 1))
        why = challenge(body) if body else None
        if code in (403, 409, 429) or why:
            self.row(url=url, kind=kind, linked_from=linked, retrieved_at_utc=t, http_status=code or "",
                     status=f"blocked: HTTP {code}" + (f", challenge marker {why!r}" if why else ""))
            raise Blocked(f"{code} {why or ''} {url}")
        if code != 200 or not body:
            self.row(url=url, kind=kind, linked_from=linked, retrieved_at_utc=t, http_status=code or "",
                     status=f"failed: {err or 'empty body'}")
            return None
        self.n += 1
        fn = f"{self.n:04d}_{name}"
        (self.dir / fn).write_bytes(body)
        self.row(snapshot_file=f"{self.stamp}/{fn}", url=url, kind=kind, linked_from=linked, retrieved_at_utc=t,
                 http_status=code, sha256=hashlib.sha256(body).hexdigest(), bytes=len(body), content_type=ct, status="ok")
        return body

    def write_manifest(self):  # rows are already on disk (row()); this closes the file and prints the summary
        self.f.close()
        from collections import Counter
        print(Path(self.f.name).name, len(self.rows), "rows", dict(Counter((r["kind"], r["status"].split(":")[0]) for r in self.rows)))


def manifest_rows(stamp):
    return list(csv.DictReader((RAW / f"SNAPSHOT_MANIFEST_{stamp}.csv").open(encoding="utf-8", newline="")))


def pending(base, extra_done=()):
    """Item URLs of the stored listing pages of snapshot `base` with no ok row in its manifest (or in extra_done)."""
    rows = manifest_rows(base)
    listings = [r for r in rows if r["kind"] == "listing" and r["status"] == "ok"]
    items = {}
    for r in listings:
        for href, d in listing_items((RAW / r["snapshot_file"]).read_bytes().decode("utf-8", "replace")):
            items.setdefault(urllib.parse.urljoin(SITE, href), (r["url"], d))
    first = (RAW / listings[0]["snapshot_file"]).read_bytes().decode("utf-8", "replace")
    if page_count(first) != len(listings):  # a gap in the base listings would silently shrink the archive
        raise SystemExit(f"base {base}: {len(listings)} listing pages stored, archive had {page_count(first)}")
    done = {r["url"] for r in rows if r["kind"] == "item" and r["status"] == "ok"} | set(extra_done)
    return {u: v for u, v in items.items() if u not in done}


def fetch_listings(run):
    """Every archive listing page; returns {item URL: (listing URL, list date)} or None if the run must stop."""
    items, pages, page, dates = {}, None, 1, []
    while pages is None or page <= pages:
        url = ARCHIVE if page == 1 else f"{ARCHIVE}?start={(page - 1) * 20}"
        body = run.get(f"listing_p{page:03d}.html", url, "listing")
        if body is None:
            page += 1
            continue
        html = body.decode("utf-8", "replace")
        if pages is None:
            pages = page_count(html)
            print("listing pages:", pages)
            if not pages or pages > MAX_PAGES:
                print(f"STOP: page count {pages} differs from the S02 read (90); review before continuing")
                return None
        found = listing_items(html)
        if not found:
            print(f"STOP: no entries parsed on listing page {page}: structure differs from S02; review")
            return None
        for href, d in found:
            items.setdefault(urllib.parse.urljoin(SITE, href), (url, d))
            dates.append(d)
        page += 1
    print("distinct item URLs:", len(items), "| last listing dates:", dates[-3:])
    return items


def acquire(base=None):
    """base: stamp of an interrupted snapshot; the new snapshot then holds only its missing items (OP-004)."""
    run = Run(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    try:
        body = run.get("robots.txt", SITE + "/robots.txt", "robots")
        if body is None:
            raise Blocked("robots.txt not readable: not proceeding")
        run.robots = urllib.robotparser.RobotFileParser()
        run.robots.parse(body.decode("utf-8", "replace").splitlines())
        if not run.robots.can_fetch("research-data-collector", ARCHIVE):
            raise Blocked("robots.txt disallows the archive")
        if base:
            items = pending(base)
            run.row(url=f"SNAPSHOT_MANIFEST_{base}.csv", kind="completes_snapshot", retrieved_at_utc=now(),
                    status=f"completes {base}: the {len(items)} item URLs of its stored listing pages without an ok row there")
            print("completing", base, "| pending item URLs:", len(items))
        else:
            run.get("note_legal_notice.html", NOTICE, "terms")
            items = fetch_listings(run)
            if items is None:
                return
        if len(items) > MAX_ITEMS or "--listings-only" in sys.argv:
            print(f"STOP after listings ({len(items)} items; limit {MAX_ITEMS}); review before fetching items")
            return
        for i, (url, (listing, _)) in enumerate(items.items(), 1):
            if not url.startswith(ARCHIVE + "/"):  # off-archive link in a listing: recorded, not followed
                run.row(url=url, kind="item_link_offarchive", linked_from=listing, retrieved_at_utc=now(), status="not fetched: outside /it/notizie-stampa/")
                continue
            slug = re.sub(r"\W+", "_", url.rsplit("/", 1)[1]).strip("_")[:80]
            body = run.get(f"item_{slug}.html", url, "item", listing)
            if body:
                hrefs = re.findall(r'href="([^"]+)"', body.decode("utf-8", "replace"))
                for a in dict.fromkeys(urllib.parse.urljoin(url, h) for h in hrefs if ATTACH.search(h)):
                    run.row(url=a, kind="attachment_link", linked_from=url, retrieved_at_utc="", status="not downloaded (S01 exclusion)")
            if i % 100 == 0:
                print(i, "items done", now(), flush=True)
    except Blocked as e:
        print("STOPPED, blocked:", e)
    finally:  # a crash must not leave stored files without a manifest (PT-010)
        run.write_manifest()


def verify():
    bad = 0
    for m in sorted(RAW.glob("SNAPSHOT_MANIFEST_*.csv")):
        rows = list(csv.DictReader(m.open(encoding="utf-8", newline="")))
        ok = [r for r in rows if r["status"] == "ok"]
        for r in ok:
            p = RAW / r["snapshot_file"]
            b = p.read_bytes() if p.exists() else b""
            if not p.exists() or hashlib.sha256(b).hexdigest() != r["sha256"] or len(b) != int(r["bytes"]):
                print("MISMATCH", r["snapshot_file"]); bad += 1
        folder = RAW / m.stem.rsplit("_", 1)[1]
        unlisted = {p.name for p in folder.iterdir()} - {Path(r["snapshot_file"]).name for r in ok}
        print(f"{m.name}: rows={len(rows)} ok={len(ok)} not_ok={len(rows) - len(ok)} unlisted={sorted(unlisted)}")
        bad += len(unlisted)
        for c in (r for r in rows if r["kind"] == "completes_snapshot"):  # coverage report, not an integrity failure
            base = c["url"][len("SNAPSHOT_MANIFEST_"):-len(".csv")]
            left = pending(base, {r["url"] for r in ok if r["kind"] == "item"})
            print(f"  completes {base}: item URLs of its listings still without an ok row in either manifest: {len(left)}")
    orphans = {p.name for p in RAW.iterdir() if p.is_dir()} - {m.stem.rsplit("_", 1)[1] for m in RAW.glob("SNAPSHOT_MANIFEST_*.csv")}
    for o in sorted(orphans & SUPERSEDED_ORPHANS.keys()):
        print(f"KNOWN SUPERSEDED ORPHAN {o} ({sum(1 for _ in (RAW / o).iterdir())} files, not verified, not used): {SUPERSEDED_ORPHANS[o]}")
    orphans -= SUPERSEDED_ORPHANS.keys()
    if orphans:
        print("FOLDERS WITHOUT MANIFEST", sorted(orphans)); bad += len(orphans)
    print("VERIFY", "PASS" if bad == 0 else f"FAIL ({bad})")
    return bad


def selftest():
    li = ('<li style="x" class="list-title rounded-0"><div><p class="list-date light small text-uppercase">\n'
          '27 Novembre 2026\t</p><h2 class="font-weight-bold">\n<a style="c" href="/it/notizie-stampa/a-b">T</a></h2></div></li>')
    assert listing_items(li + li) == [("/it/notizie-stampa/a-b", "27 Novembre 2026")] * 2
    assert page_count("<span>Pagina 1 di 90</span>") == 90 and page_count("x") is None
    assert challenge(b"<html>window.awsWafCookieDomainList=[]") and not challenge(b"<html>ok</html>")
    assert not challenge(b'#captcha-error-message {} <script src="/media/plg_captcha_recaptcha/js/recaptcha.min.js">')  # OP-001
    assert ATTACH.search("/images/x/Decreto.PDF") and ATTACH.search("/a.docx?x=1") and not ATTACH.search("/it/notizie-stampa/pdf-news")
    global RAW
    import tempfile
    real, RAW = RAW, Path(tempfile.mkdtemp())
    try:  # incremental manifest: the row is on disk while the run is still open (OP-002)
        run = Run("19700101T000000Z")
        run.row(url="u", kind="robots", status="ok")
        assert (RAW / "SNAPSHOT_MANIFEST_19700101T000000Z.csv").read_text(encoding="utf-8").splitlines()[1].startswith(",u,robots,")
        run.f.close()
        # pending(): items of the stored listings minus those ok in the base manifest
        (RAW / "19700101T000000Z" / "0002_listing_p001.html").write_text("<span>Pagina 1 di 1</span>" + li.replace("a-b", "c-d") + li)
        with (RAW / "SNAPSHOT_MANIFEST_19700101T000001Z.csv").open("w", newline="", encoding="utf-8") as f:
            f.write(",".join(COLUMNS) + "\n19700101T000000Z/0002_listing_p001.html,L,listing,,,200,,,,ok\n"
                    f"x,{SITE}/it/notizie-stampa/a-b,item,L,,200,,,,ok\n")
        assert list(pending("19700101T000001Z")) == [SITE + "/it/notizie-stampa/c-d"]
    finally:
        RAW = real
    print("SELFTEST PASS")


if __name__ == "__main__":
    {"acquire": acquire, "complete": lambda: acquire(sys.argv[2]), "verify": lambda: sys.exit(1 if verify() else 0), "selftest": selftest}[sys.argv[1]]()
