"""Check the owner's manually saved OPEC files against every DOWNLOAD_LIST_*.csv (D2 a, D18, D19, D20). No network access.

usage: python -I check_saved_files.py [selftest]
- lists releases still missing, unexpected files and suspect saves (empty, error/captcha page, title not in the page);
- keeps raw/<folder>/OWNER_SAVE_LOG.csv: appends a row, from the file time, for each saved file not yet logged (existing rows are never changed; the owner reviews them).
Exit code 1 if any saved file is suspect or unexpected.
"""
import csv, html, re, sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw"
SAVED_BY = "Mattia Donghia"  # D18 O7 b
LOG_COLS = ["file_name", "url", "saved_at_local", "saving_method", "saved_by", "notes"]
ERROR_MARK = re.compile(r"captcha|cf-chl|access denied|payment required|\b402\b|request blocked|are you a robot", re.I)
OTHER_OK = re.compile(r"^Organization of the Petroleum Exporting Countries(\d{4})?\.html$|\.(pdf|png|jpe?g|xlsx?)$", re.I)


def norm(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip().lower()


def check_page(text, title):
    """'ok' or the reason the saved release page looks wrong."""
    if len(text) < 2000:
        return "suspect: too small"
    if ERROR_MARK.search(text[:20000]) and norm(title)[:40] not in norm(text):
        return "suspect: error or captcha page"
    if norm(title)[:60] not in norm(text):
        return "suspect: release title not found in page"
    return "ok"


def main():
    wanted = {r["save_as"]: r for lst in sorted(HERE.glob("DOWNLOAD_LIST_*.csv")) for r in csv.DictReader(lst.open(encoding="utf-8"))}
    found, bad = {}, 0
    for folder in sorted(p for p in RAW.iterdir() if p.is_dir()):
        log_rows = []
        for f in sorted(p for p in folder.iterdir() if p.is_file()):
            if f.name == "OWNER_SAVE_LOG.csv":
                continue
            method = "download" if f.suffix.lower() in (".pdf", ".png", ".jpg", ".jpeg", ".xls", ".xlsx") else ("web-page-complete" if (folder / (f.stem + "_files")).is_dir() else "html-only")
            row = wanted.get(f.name)
            if row:
                status = check_page(f.read_text(encoding="utf-8", errors="replace"), row["title"])
                if f.name in found:
                    status = f"suspect: also saved in {found[f.name]}"
                found.setdefault(f.name, folder.name)
            elif OTHER_OK.search(f.name):
                status = "ok (archive page, terms page or attachment: not in the release list)"
            else:
                status = "unexpected: name not in the release list"
            if not status.startswith("ok"):
                bad += 1
                print(f"{status:55} {folder.name}/{f.name}")
            saved = datetime.fromtimestamp(f.stat().st_mtime).strftime("%Y-%m-%d %H:%M")
            log_rows.append([f.name, row["url"] if row else "", saved, method, SAVED_BY,
                             "auto-filled from file time; owner to review" + ("" if row else "; add URL")])
        log = folder / "OWNER_SAVE_LOG.csv"
        logged = {r[0] for r in csv.reader(log.open(encoding="utf-8"))} if log.exists() else set()
        new = [r for r in log_rows if r[0] not in logged]
        if new:
            with log.open("a", encoding="utf-8", newline="") as fh:
                csv.writer(fh).writerows(([] if logged else [LOG_COLS]) + new)
            print(f"{folder.name}/OWNER_SAVE_LOG.csv: {len(new)} new rows appended: please review them")
    missing = [r for k, r in wanted.items() if k not in found]
    print(f"saved {len(found)} / {len(wanted)}; missing {len(missing)}; suspect or unexpected {bad}")
    by_year = {}
    for r in missing:
        by_year[r["date"][:4]] = by_year.get(r["date"][:4], 0) + 1
    if missing:
        print("missing by year:", ", ".join(f"{y}: {n}" for y, n in sorted(by_year.items())))
    return 1 if bad else 0


def selftest():
    page = "<html><body>" + "x" * 3000 + "<h1>33rd OPEC and non-OPEC Ministerial Meeting</h1></body></html>"
    assert check_page(page, "33rd OPEC and non-OPEC Ministerial Meeting") == "ok"
    assert check_page("<html>captcha" + "x" * 3000, "33rd OPEC and non-OPEC Ministerial Meeting").startswith("suspect")
    assert check_page("<html></html>", "t").startswith("suspect: too small")
    assert OTHER_OK.search("Organization of the Petroleum Exporting Countries2007.html") and OTHER_OK.search("pr_20240503_8-03-may-2024_img1.png") and not OTHER_OK.search("x.html")
    print("SELFTEST PASS")


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:] == ["selftest"] else main())
