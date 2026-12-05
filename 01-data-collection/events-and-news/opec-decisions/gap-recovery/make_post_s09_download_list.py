"""Post-S09 owner handoff (OD-G1..G4): consolidated manual-save list for opec.org, DOWNLOAD_LIST_*.csv format. No network.

usage: python -I make_post_s09_download_list.py
Writes ../DOWNLOAD_LIST_20261205_POST_S09.csv (n, series, date, title, url, save_as; read by check_saved_files.py): the
OD-G4 title-screen hits (candidate first, then review), each a known release URL and title from the committed listing.
Writes OWNER_SEARCH_TASKS_20261205.csv (not a DOWNLOAD_LIST, so the checker does not expect a file per row): the
2026 listing re-save (OD-G3, releases after 2026-11-29), one search per OD-G2 meeting number and one bounded OD-G1
search; a release found by a task is added to a complement download list after the save (as OD-011 did).
Titles and URLs come only from committed files (D19: no OPEC text is copied).
"""
import csv, json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DS = HERE.parent
OUT = DS / "DOWNLOAD_LIST_20261205_POST_S09.csv"
SEARCH = "https://opec.org/search.html"


def main():
    rows = []
    tasks = [dict(gap="OD-G3", task="Re-save the 2026 press-release listing page; then save every decision-series release (Conference, ONOMM, JMMC, voluntary group, compensation, DoC/Charter) dated after 2026-11-29",
                  url="https://opec.org/press-releases.html", save_as="Organization of the Petroleum Exporting Countries2026.html; pr_<yyyymmdd>_<url slug>.html")]
    screen = list(csv.DictReader((HERE / "od_g4_title_screen.csv").open(encoding="utf-8")))
    for tier in ("candidate", "review"):
        for r in screen:
            if r["screen"] == tier:
                slug = r["url"].rstrip("/").rsplit("/", 1)[1].removesuffix(".html")
                rows.append(dict(series=f"ODG4_{tier}", date=r["published_date"], title=r["title"], url=r["url"],
                                 save_as=f"pr_{r['published_date'].replace('-', '')}_{slug}.html"))
    targets = json.loads((HERE / "post_s09_targets.json").read_text(encoding="utf-8"))["targets"]
    g2 = next(t for t in targets if t["id"] == "OD-G2")["items"]
    names = {"conference": "Meeting of the OPEC Conference", "jmmc": "Joint Ministerial Monitoring Committee (JMMC) meeting"}
    for it in g2:
        tasks.append(dict(gap="OD-G2", task=f"Search opec.org for the {it['number']} {names[it['series']]}; save the release only if one exists, else write 'none found'",
                          url=SEARCH, save_as="pr_<yyyymmdd>_<url slug>.html"))
    tasks.append(dict(gap="OD-G1", task="Bounded search (about 30 minutes): OPEC-published decision documents before 2002 linked from opec.org (Conference resolutions, communiques, official press releases); save each file as is, or write 'none found'",
                      url=SEARCH, save_as="odg1_<yyyy>_<document name as published>"))
    with (HERE / "OWNER_SEARCH_TASKS_20261205.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["n", "gap", "task", "url", "save_as", "owner_result"], lineterminator="\n")
        w.writeheader()
        w.writerows({"n": i, **t, "owner_result": ""} for i, t in enumerate(tasks, 1))
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["n", "series", "date", "title", "url", "save_as"], lineterminator="\n")
        w.writeheader()
        w.writerows({"n": i, **r} for i, r in enumerate(rows, 1))
    assert len({r["save_as"] for r in rows}) == len(rows), "unique file names"
    print(OUT.name, len(rows), "rows:", {s: sum(r["series"] == s for r in rows) for s in ("ODG4_candidate", "ODG4_review")},
          "| OWNER_SEARCH_TASKS_20261205.csv", len(tasks), "tasks")


if __name__ == "__main__":
    main()
