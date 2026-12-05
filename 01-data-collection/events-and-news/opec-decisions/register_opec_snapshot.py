"""Register the owner's manually saved OPEC files as immutable snapshots (S03; D2 a, D18, D19). No network access.

usage: python -I register_opec_snapshot.py register | verify | selftest
register: writes raw/SNAPSHOT_MANIFEST_<folder>.csv for every raw/<folder>/ that has none (never overwrites).
verify:   recomputes SHA-256 and size of every manifest row; exit 1 on any mismatch or missing file.
The OPEC files stay local (D19, raw/*/ is git-ignored); only the manifests are committed.
"""
import csv, hashlib, re, sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw"
SAVED_BY = "Mattia Donghia"  # D18 O7 b
COLS = ["snapshot_file", "url", "url_source", "kind", "linked_from", "release_title", "release_date",
        "saved_at_utc", "saving_method", "saved_by", "sha256", "bytes"]
SAVED_FROM = re.compile(rb"saved from url=\(\d+\)(\S+?)\s*-->")
ATTACH = re.compile(r"\.(pdf|png|jpe?g|xlsx?)$", re.I)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def saved_from(data):
    m = SAVED_FROM.search(data[:4096])
    return m.group(1).decode("ascii", "replace") if m else ""


def kind_of(name):
    if name == "OWNER_SAVE_LOG.csv":
        return "owner_save_log"
    if re.fullmatch(r"Organization of the Petroleum Exporting Countries\.html", name):
        return "terms_page"
    if re.fullmatch(r"Organization of the Petroleum Exporting Countries\d{4}\.html", name):
        return "listing_year_page"
    if name.startswith("pr_") and name.endswith(".html"):
        return "release_page"
    return "attachment" if ATTACH.search(name) else "unexpected"


def build(folder, wanted):
    # attachment URLs come from the release pages that link them
    links = {}
    for p in folder.glob("pr_*.html"):
        for u in re.findall(r'href="(https?://[^"]+\.(?:pdf|xlsx?))"', p.read_text(encoding="utf-8", errors="replace"), re.I):
            links.setdefault(u.rsplit("/", 1)[1], (u, p.name))
    rows = []
    for p in sorted(folder.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(RAW).as_posix()
        top = p.parent == folder
        k = kind_of(p.name) if top else "page_asset"
        data = p.read_bytes()
        url, src, parent, title, date = "", "", "", "", ""
        if top and p.suffix.lower() == ".html":
            url, src = saved_from(data), "saved_from_comment"
            if p.name in wanted:
                title, date = wanted[p.name]["title"], wanted[p.name]["date"]
                if url != wanted[p.name]["url"]:
                    src = f"saved_from_comment (list url {wanted[p.name]['url']})"
        elif k == "attachment" and p.name in links:
            (url, parent), src = links[p.name], "href_in_release_page"
        elif not top:
            parent = p.parent.name[: -len("_files")] + ".html" if p.parent.name.endswith("_files") else p.parent.name
        method = {"page_asset": "browser_page_complete_asset", "attachment": "browser_download",
                  "owner_save_log": "generated_by_check_saved_files"}.get(k, "browser_save_page_complete")
        rows.append({"snapshot_file": rel, "url": url, "url_source": src, "kind": k, "linked_from": parent,
                     "release_title": title, "release_date": date,
                     "saved_at_utc": datetime.fromtimestamp(p.stat().st_mtime, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                     "saving_method": method, "saved_by": SAVED_BY,
                     "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)})
    return rows


def register():
    wanted = {r["save_as"]: r for lst in sorted(HERE.glob("DOWNLOAD_LIST_*.csv")) for r in csv.DictReader(lst.open(encoding="utf-8"))}
    for folder in sorted(p for p in RAW.iterdir() if p.is_dir()):
        man = RAW / f"SNAPSHOT_MANIFEST_{folder.name}.csv"
        if man.exists():
            print("exists, kept:", man.name)
            continue
        rows = build(folder, wanted)
        with man.open("x", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=COLS, lineterminator="\n")
            w.writeheader(); w.writerows(rows)
        kinds = {}
        for r in rows:
            kinds[r["kind"]] = kinds.get(r["kind"], 0) + 1
        print(man.name, len(rows), "rows", kinds, "no url:", sum(1 for r in rows if r["kind"] != "page_asset" and r["kind"] != "owner_save_log" and not r["url"]))
    return 0


def verify():
    bad = n = 0
    for man in sorted(RAW.glob("SNAPSHOT_MANIFEST_*.csv")):
        listed = set()
        for r in csv.DictReader(man.open(encoding="utf-8")):
            n += 1
            p = RAW / r["snapshot_file"]; listed.add(p)
            if not p.is_file():
                print("MISSING", r["snapshot_file"]); bad += 1
            elif p.stat().st_size != int(r["bytes"]) or sha(p) != r["sha256"]:
                print("CHANGED", r["snapshot_file"]); bad += 1
        folder = RAW / man.stem.replace("SNAPSHOT_MANIFEST_", "")
        for p in folder.rglob("*"):
            if p.is_file() and p not in listed and p.name != "OWNER_SAVE_LOG.csv":
                print("NOT IN MANIFEST", p.relative_to(RAW).as_posix()); bad += 1
    print(f"VERIFY {'PASS' if not bad else f'FAIL ({bad})'}: {n} manifest rows")
    return 1 if bad else 0


def selftest():
    assert saved_from(b"<!DOCTYPE html>\n<!-- saved from url=(0041)https://opec.org/press-releases-2007.html -->\n<html>") == \
        "https://opec.org/press-releases-2007.html"
    assert saved_from(b"<html>") == ""
    assert kind_of("Organization of the Petroleum Exporting Countries2007.html") == "listing_year_page"
    assert kind_of("Organization of the Petroleum Exporting Countries.html") == "terms_page"
    assert kind_of("pr_20210104_278-04-jan-2021.html") == "release_page"
    assert kind_of("production-table-21st-onomm.pdf") == "attachment" and kind_of("x.txt") == "unexpected"
    print("SELFTEST PASS")
    return 0


if __name__ == "__main__":
    sys.exit({"register": register, "verify": verify, "selftest": selftest}[sys.argv[1]]())
