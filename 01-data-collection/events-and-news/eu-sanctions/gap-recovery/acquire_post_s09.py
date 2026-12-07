"""Post-S09 P02/P04 (EUS-G1, EUS-G4): Cellar refresh with the v1 acquisition code, into gap-recovery/raw/.

usage (from any folder):
  python -I acquire_post_s09.py refresh            # NEW snapshot: EUR-Lex legal notice (one plain retry, EUS-G4) and the
                                                  # relations + consolidations query of each of the 7 base acts (EUS-G1)
  python -I acquire_post_s09.py texts CELEX@LINKED ...  # NEW snapshot: act texts found by `diff` (v1 `texts` logic)
  python -I acquire_post_s09.py diff               # offline: CELEX in the refreshed relations not in any v1 or post-S09 snapshot
  python -I acquire_post_s09.py verify             # offline: re-hash every post-S09 manifest row (v1 verify on gap-recovery/raw)

The v1 module acquire_eu_sanctions.py is imported unchanged; only its RAW folder is pointed at gap-recovery/raw, so the
certified raw/ folder and every v1 manifest stay untouched and the v1 scripts never read these snapshots. Same method:
plain HTTP, user agent research-data-collector, 1 s spacing, a WAF challenge is recorded as blocked and not retried.
"""
import csv, sys, urllib.parse
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import acquire_eu_sanctions as v1  # noqa: E402

V1_RAW = v1.RAW
v1.RAW = HERE / "raw"


def refresh():
    v1.RAW.mkdir(exist_ok=True)
    run = v1.Run(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    t = v1.now()
    body, ct, err = run.fetch(v1.NOTICE, {"Accept": "text/html"}, tries=1)  # EUS-G4: one plain retry, no other client
    run.keep("eurlex_legal_notice.html", body, v1.NOTICE, "legal_notice", "", t, ct) if body else run.fail(v1.NOTICE, "legal_notice", "", t, err)
    for base in v1.BASES:
        run.sparql(base, "relations", v1.queries(base)["relations"])
        run.sparql(base, "consolidations", v1.queries(base)["consolidations"])
    run.write_manifest()


def stored_celex(raw):
    out = set()
    for m in sorted(raw.glob("SNAPSHOT_MANIFEST_*.csv")):
        for r in csv.DictReader(m.open(encoding="utf-8", newline="")):
            if r["kind"].startswith("eu_text") and r["status"] == "ok":
                out.add(urllib.parse.unquote(r["source_url"].rsplit("/", 1)[1]))
    return out


def diff():
    known = stored_celex(V1_RAW) | stored_celex(v1.RAW) | set(v1.BASES)
    review = {r["celex"] for r in csv.DictReader((V1_RAW.parent / "processed" / "s03_related_acts_review.csv").open(encoding="utf-8"))}
    new = []
    for m in sorted(v1.RAW.glob("SNAPSHOT_MANIFEST_*.csv")):
        for r in csv.DictReader(m.open(encoding="utf-8", newline="")):
            if r["status"] == "ok" and r["kind"] == "eu_metadata" and "_relations_" in r["snapshot_file"]:
                base = r["linked_from"].split("_relations_")[1][:-3]
                for x in csv.DictReader((v1.RAW / r["snapshot_file"]).open(encoding="utf-8")):
                    if x["other"] not in known and x["other"] not in review:
                        new.append((x["other"], x["k"], x["d"], base))
    for n in sorted(set(new)):
        print(*n, sep="\t")
    print(len(set(new)), "relation rows with a CELEX not stored and not reviewed in v1")


if __name__ == "__main__":
    {"refresh": refresh, "texts": v1.texts, "diff": diff, "verify": lambda: sys.exit(1 if v1.verify() else 0)}[sys.argv[1]]()
