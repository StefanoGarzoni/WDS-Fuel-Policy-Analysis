"""S09: certified-row list for policy-timeline-S09-v1 (offline). No database write, no change to S06 outputs.

usage: python -I certify_policy_timeline.py
Normattiva serves the article in its current consolidated version (S04). An event row is certified only when the
served version started no later than the act's own entry into force (effective_date) or, where that is unknown,
within 15 days of Gazzetta publication (ordinary vacatio legis). Otherwise the text, the scope decision and the rate
phrases may come from a later amendment, i.e. information not public on the publication date (PT-017).
Writes processed/s09_certified_rows.csv (one row per event in processed/policy_events.csv).
"""
import csv
import datetime as dt
from pathlib import Path

PROC = Path(__file__).resolve().parent / "processed"
D = dt.date.fromisoformat


def main():
    prof = {(a["sha256"], f'IT:{a["codice_redazionale"]}:{a["id_articolo"]}.{a["sotto_articolo"]}'): a
            for a in csv.DictReader((PROC / "s04_article_profile.csv").open(encoding="utf-8"))}
    events = list(csv.DictReader((PROC / "policy_events.csv").open(encoding="utf-8")))
    rates = {}
    for r in csv.DictReader((PROC / "fuel_excise_rates.csv").open(encoding="utf-8")):
        rates[(r["source_snapshot_sha256"], r["event_code"])] = rates.get((r["source_snapshot_sha256"], r["event_code"]), 0) + 1
    out = []
    for e in events:
        key = (e["source_snapshot_sha256"], e["event_code"])
        start, gu = D(prof[key]["in_force_from"]), D(e["gazette_publication_date"])
        limit = D(e["effective_date"]) if e["effective_date"] else gu + dt.timedelta(days=15)
        ok = start <= limit
        out.append(dict(event_code=e["event_code"], source_snapshot_sha256=e["source_snapshot_sha256"],
                        gazette_publication_date=e["gazette_publication_date"], effective_date=e["effective_date"],
                        text_version_start=prof[key]["in_force_from"], rate_rows=rates.get(key, 0),
                        certified="yes" if ok else "no",
                        reason="" if ok else ("text_version_after_entry_into_force" if e["effective_date"]
                                              else "text_version_after_publication_plus_15_days")))
    assert len(out) == len(events) and len({(r["source_snapshot_sha256"], r["event_code"]) for r in out}) == len(out)
    assert sum(r["rate_rows"] for r in out) == sum(rates.values()), "every rate row belongs to a listed event"
    with (PROC / "s09_certified_rows.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    yes = [r for r in out if r["certified"] == "yes"]
    print(f"events {len(out)}: certified {len(yes)} from {len({r['event_code'].split(':')[1] for r in yes})} acts,"
          f" rates {sum(r['rate_rows'] for r in yes)}; excluded {len(out) - len(yes)},"
          f" rates {sum(r['rate_rows'] for r in out) - sum(r['rate_rows'] for r in yes)}")


if __name__ == "__main__":
    main()
