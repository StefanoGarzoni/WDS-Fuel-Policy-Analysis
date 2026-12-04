"""S05: quality checks on the S04 profile (offline). Exit code 1 if a hard check fails.

usage: python -I validate_eu_sanctions.py
Writes processed/s05_act_checks.csv (one row per act: derived effective date, screening, flags) and prints the
report used in README "Quality and verification (S05)". Nothing is corrected: findings go to DISCREPANCIES.md.
"""
import csv, re, sys
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW, PROC = HERE / "raw", HERE / "processed"
CAT2 = HERE.parents[1] / "policies-and-incentives"
MONTHS = {m: i for i, m in enumerate("January February March April May June July August September October November December".split(), 1)}
RULES = [("day_of_publication", r"on the (?:day|date) of (?:its )?publication", 0),
         ("day_following", r"on the (?:day|date) following (?:that of |the date of )?(?:its )?publication", 1),
         ("twentieth_day", r"on the twentieth day following", 20),
         ("date_of_adoption", r"(?:on the (?:date|day) of its adoption)", None)]


def d(s):
    return date.fromisoformat(s) if s else None


def effective(p):
    """(rule, date) from the entry-into-force clause; date None when the clause is conditional or absent."""
    cl = p["entry_into_force_clause"]
    if not cl:
        return "no_clause", None
    for name, rx, days in RULES:
        if re.search(rx, cl):
            if days is None:
                return name, d(p["adoption_date"])
            return name, d(p["oj_date"]) + timedelta(days)
    m = re.search(r"enter into force on (\d{1,2}) (%s) (\d{4})" % "|".join(MONTHS), cl)
    if m:
        return "explicit_date", date(int(m[3]), MONTHS[m[2]], int(m[1]))
    return "conditional_or_other", None


def main():
    prof = list(csv.DictReader((PROC / "s04_act_profile.csv").open(encoding="utf-8")))
    by = {p["celex"]: p for p in prof}
    hard = []
    # C1 duplicates
    if len(by) != len(prof):
        hard.append("C1 duplicate CELEX")
    # C2 coverage against the Cellar relation lists, and C3 adoption date: text vs Cellar work_date_document
    listed, cellar_date, failed = set(), {}, set()
    for m in sorted(RAW.glob("SNAPSHOT_MANIFEST_*.csv")):
        for r in csv.DictReader(m.open(encoding="utf-8", newline="")):
            if r["kind"] == "eu_metadata" and r["status"] == "ok" and "relations" in r["snapshot_file"]:
                for x in csv.DictReader((RAW / r["snapshot_file"]).open(encoding="utf-8")):
                    if x["other"].startswith("3"):
                        listed.add(x["other"])
                        if x["d"]:
                            cellar_date[x["other"]] = x["d"][:10]
            if r["kind"].startswith("eu_text") and r["status"] != "ok":
                failed.add(r["source_url"].rsplit("/", 1)[1].replace("%28", "(").replace("%29", ")"))
    missing = sorted(c for c in listed if c not in by and c not in failed)
    if missing:
        hard.append(f"C2 listed but neither stored nor failed: {missing[:5]}")
    unresolved = sorted(c for c in listed if c not in by)
    date_mismatch = [(c, by[c]["adoption_date"], v) for c, v in sorted(cellar_date.items())
                     if c in by and by[c]["adoption_date"] and by[c]["adoption_date"] != v]
    out, lags = [], []
    for p in prof:
        rule, eff = effective(p)
        oj, ad = d(p["oj_date"]), d(p["adoption_date"])
        lag = (oj - ad).days if oj and ad else None
        if lag is not None:
            lags.append((lag, p["celex"]))
        if eff and ad and eff < ad:
            hard.append(f"C5 effective before adoption {p['celex']}")
        corr = "corrigendum" in p["kind"]
        out.append(dict(celex=p["celex"], regime=p["regime"], kind=p["kind"], oj_date=p["oj_date"],
                        adoption_date=p["adoption_date"], cellar_document_date=cellar_date.get(p["celex"], ""),
                        publication_lag_days="" if lag is None else lag, effective_rule="corrigendum" if corr else rule,
                        effective_date="" if corr or not eff else eff.isoformat(),
                        energy_screen="corrigendum" if corr else ("candidate" if p["energy_terms"] else "excluded_no_energy_term"),
                        energy_terms=p["energy_terms"], snapshot_sha256=p["sha256"]))
    # C8 Category 2 overlap by CELEX
    cat2 = set()
    for f in CAT2.glob("*/**/processed/*events*.csv"):
        for r in csv.DictReader(f.open(encoding="utf-8")):
            cat2 |= set(re.findall(r"celex/(3\d{4}[A-Z]\d{4})", r.get("event_url", "")))
            cat2 |= set(re.findall(r"CELEX_(3\d{4}[A-Z]\d{4})", r.get("event_code", "")))
    overlap = sorted(set(by) & cat2)
    PROC.mkdir(exist_ok=True)
    with (PROC / "s05_act_checks.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    acts = [o for o in out if o["kind"] != "eu_text_corrigendum"]
    rules = {}
    for o in acts:
        rules[o["effective_rule"]] = rules.get(o["effective_rule"], 0) + 1
    lags.sort()
    print(f"C1 duplicates: {len(prof) - len(by)}")
    print(f"C2 listed by Cellar: {len(listed)}; stored {len(listed & set(by))}; failed (EUS-001) {len(unresolved)}; neither: {len(missing)}")
    print(f"C3 adoption date text vs Cellar: compared {sum(1 for c in cellar_date if c in by and by[c]['adoption_date'])}, mismatches {len(date_mismatch)}: {date_mismatch[:10]}")
    print(f"C4 publication lag days: min {lags[0]}, median {lags[len(lags) // 2][0]}, max {lags[-3:]}; >60 days: {[x for x in lags if x[0] > 60]}")
    print(f"C5 effective-date rules (acts): {rules}; without date: {[o['celex'] for o in acts if not o['effective_date']]}")
    print(f"C6 energy screen: candidate RU {sum(o['energy_screen'] == 'candidate' and o['regime'] == 'RU' for o in acts)}, "
          f"IR {sum(o['energy_screen'] == 'candidate' and o['regime'] == 'IR' for o in acts)}; excluded {sum(o['energy_screen'] != 'candidate' for o in acts)}")
    for r in ("RU", "IR"):
        ds = sorted(d(o["oj_date"]) for o in acts if o["regime"] == r)
        gaps = sorted(((b - a).days, a.isoformat(), b.isoformat()) for a, b in zip(ds, ds[1:]))[-2:]
        print(f"C7 {r}: {len(ds)} acts, largest gaps between OJ dates {gaps}")
    print(f"C8 Category 2 overlap by CELEX: {overlap}")
    print("HARD CHECKS:", "PASS" if not hard else hard)
    return 1 if hard else 0


if __name__ == "__main__":
    sys.exit(main())
