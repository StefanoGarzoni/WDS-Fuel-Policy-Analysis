"""Post-S09 P02/P04 (OP-G2): MIMIT archive refresh with the v1 acquisition code, into gap-recovery/raw/.

usage:
  python -I acquire_post_s09.py refresh   # NEW snapshot: robots.txt, legal notice, listing pages from page 1 until a page
                                         # holds only items already stored in v1, then the new items (attachment links recorded)
  python -I acquire_post_s09.py verify    # offline: v1 verify on gap-recovery/raw

The v1 module acquire_official_press.py is imported unchanged; only RAW is pointed at gap-recovery/raw, so v1 raw/ and
its manifests stay untouched. Same method: plain HTTP, user agent research-data-collector, robots.txt checked, 1 s
spacing, stop at the first refusal or challenge page. Attachments are not downloaded (S01 exclusion; OP-G5 is reviewed
offline). Storage follows D14: the snapshot folder is git-ignored and packed as a Release asset (not uploaded here).
"""
import csv, re, sys, urllib.parse
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import acquire_official_press as v1  # noqa: E402

V1_RAW = v1.RAW
v1.RAW = HERE / "raw"
MAX_NEW_PAGES = 10  # 20 items a page; more than 200 new items in one day would need review first


def known_items():
    return {r["url"] for m in V1_RAW.glob("SNAPSHOT_MANIFEST_*.csv")
            for r in csv.DictReader(m.open(encoding="utf-8", newline="")) if r["kind"] == "item" and r["status"] == "ok"}


def refresh():
    v1.RAW.mkdir(exist_ok=True)
    known = known_items()
    run = v1.Run(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    try:
        body = run.get("robots.txt", v1.SITE + "/robots.txt", "robots")
        if body is None:
            raise v1.Blocked("robots.txt not readable: not proceeding")
        run.robots = v1.urllib.robotparser.RobotFileParser()
        run.robots.parse(body.decode("utf-8", "replace").splitlines())
        if not run.robots.can_fetch("research-data-collector", v1.ARCHIVE):
            raise v1.Blocked("robots.txt disallows the archive")
        run.get("note_legal_notice.html", v1.NOTICE, "terms")
        new = {}
        for page in range(1, MAX_NEW_PAGES + 1):
            url = v1.ARCHIVE if page == 1 else f"{v1.ARCHIVE}?start={(page - 1) * 20}"
            body = run.get(f"listing_p{page:03d}.html", url, "listing")
            if body is None:
                break
            found = v1.listing_items(body.decode("utf-8", "replace"))
            if not found:
                print(f"STOP: no entries parsed on listing page {page}; review")
                return
            fresh = [(urllib.parse.urljoin(v1.SITE, h), d) for h, d in found if urllib.parse.urljoin(v1.SITE, h) not in known]
            for u, d in fresh:
                new.setdefault(u, (url, d))
            print(f"listing page {page}: {len(found)} entries, {len(fresh)} not stored in v1")
            if len(fresh) < len(found):  # reached items already stored: older pages are the v1 archive
                break
        print("new item URLs:", len(new))
        for url, (listing, _) in new.items():
            if not url.startswith(v1.ARCHIVE + "/"):
                run.row(url=url, kind="item_link_offarchive", linked_from=listing, retrieved_at_utc=v1.now(), status="not fetched: outside /it/notizie-stampa/")
                continue
            slug = re.sub(r"\W+", "_", url.rsplit("/", 1)[1]).strip("_")[:80]
            body = run.get(f"item_{slug}.html", url, "item", listing)
            if body:
                hrefs = re.findall(r'href="([^"]+)"', body.decode("utf-8", "replace"))
                for a in dict.fromkeys(urllib.parse.urljoin(url, h) for h in hrefs if v1.ATTACH.search(h)):
                    run.row(url=a, kind="attachment_link", linked_from=url, retrieved_at_utc="", status="not downloaded (S01 exclusion)")
    except v1.Blocked as e:
        print("STOPPED, blocked:", e)
    finally:
        run.write_manifest()


if __name__ == "__main__":
    {"refresh": refresh, "verify": lambda: sys.exit(1 if v1.verify() else 0)}[sys.argv[1]]()
