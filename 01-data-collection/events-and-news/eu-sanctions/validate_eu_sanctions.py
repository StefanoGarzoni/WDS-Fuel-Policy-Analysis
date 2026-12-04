"""S05: quality checks on the S04 profile (offline). Exit code 1 if a hard check fails.

usage: python -I validate_eu_sanctions.py
Writes processed/s05_act_checks.csv (one row per act: derived effective date, screening, flags),
processed/s05_consolidation_crosscheck.csv (C9: one row per consolidated version) and prints the
report used in README "Quality and verification (S05)". Nothing is corrected: findings go to DISCREPANCIES.md.
"""
import csv, html, re, sys
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW, PROC = HERE / "raw", HERE / "processed"
CAT2 = HERE.parents[1] / "policies-and-incentives"
MONTHS = {m: i for i, m in enumerate("January February March April May June July August September October November December".split(), 1)}
# Entry into force before adoption, as printed in the authentic text and checked by reading it (exact key, DISCREPANCIES.md)
RETROACTIVE = {"32009R0680": "2009-07-01"}  # EUS-009: "This Regulation shall enter into force on 1 July 2009", done 27 July 2009
DATED = r"(?:from|as of|as from|until|by|before|after|on) (\d{1,2}) (%s) (\d{4})" % "|".join(MONTHS)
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
        man = list(csv.DictReader(m.open(encoding="utf-8", newline="")))
        qarg = {r["snapshot_file"].split("/")[-1]: r["linked_from"] for r in man if r["kind"] == "query"}
        for r in man:
            if r["kind"] == "eu_metadata" and r["status"] == "ok" and "sparql_work_" in r["snapshot_file"]:
                for x in csv.DictReader((RAW / r["snapshot_file"]).open(encoding="utf-8")):  # S03 rework: date of each new work
                    if x["d"]:
                        cellar_date.setdefault(qarg[r["linked_from"]], x["d"][:10])
            if r["kind"] == "eu_metadata" and r["status"] == "ok" and "sparql_title_" in r["snapshot_file"]:
                for x in csv.DictReader((RAW / r["snapshot_file"]).open(encoding="utf-8")):
                    if x["d"]:
                        cellar_date.setdefault(x["celex"], x["d"][:10])
            if r["kind"] == "eu_metadata" and r["status"] == "ok" and "relations" in r["snapshot_file"]:
                for x in csv.DictReader((RAW / r["snapshot_file"]).open(encoding="utf-8")):
                    if x["other"].startswith("3"):
                        listed.add(x["other"])
                        if x["d"]:
                            cellar_date[x["other"]] = x["d"][:10]
            if r["kind"].startswith("eu_text") and r["status"] != "ok":
                failed.add(r["source_url"].rsplit("/", 1)[1].replace("%28", "(").replace("%29", ")"))
    review = PROC / "s03_related_acts_review.csv"  # S03 rework: decision per related act or corrigendum not stored
    decided = {r["celex"]: r["decision"] for r in csv.DictReader(review.open(encoding="utf-8"))} if review.exists() else {}
    missing = sorted(c for c in listed if c not in by and c not in failed and decided.get(c) not in ("excluded", "metadata_only"))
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
        if eff and ad and eff < ad and RETROACTIVE.get(p["celex"]) != eff.isoformat():
            hard.append(f"C5 effective before adoption {p['celex']}")
        corr = "corrigendum" in p["kind"]
        out.append(dict(celex=p["celex"], regime=p["regime"], relation_regimes=p.get("relation_regimes", ""), kind=p["kind"], oj_date=p["oj_date"],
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
    cat2_files = list(CAT2.glob("*/**/processed/*events*.csv"))
    if not cat2_files:  # an absent folder must not pass as "no overlap"
        hard.append(f"C8 no Category 2 events files under {CAT2}")
    overlap = sorted(set(by) & cat2)
    if overlap:
        hard.append(f"C8 CELEX already in Category 2: {overlap}")
    # C10 corrigendum identity: the corrigendum's own label must name the act Cellar says it corrects (year and number)
    c10 = []
    for p in prof:
        if p["kind"] == "eu_text_corrigendum":
            m = re.match(r"3(\d{4})[A-Z](\d{4})", p["celex"])
            year, num = m[1], str(int(m[2]))
            if p["celex"][:10] != p["linked_from"]:
                c10.append(("corrects_other_act", p["celex"], p["linked_from"], p["act_label"][:120]))
            elif not re.search(r"(?<!\d)(%s/%s|%s/%s)(?!\d)" % (year, num, num, year), p["act_label"]):
                c10.append(("label_without_number", p["celex"], p["linked_from"], p["act_label"][:120]))
    # C9 completeness: every consolidated version date must be explained by a stored act of that regime; an act belongs
    # to its principal regime and to every regime whose base-act relation list names it (EUS-008, owner option a)
    def regimes(p):
        return {p["regime"]} | set(filter(None, p.get("relation_regimes", "").split(";")))
    eff_by, phrase_by, until_by = {}, {}, {}
    for o in out:
        if o["effective_date"]:
            for r in regimes(by[o["celex"]]):
                eff_by.setdefault((r, o["effective_date"]), set()).add(o["celex"])
    for p in prof:
        t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", (RAW / p["snapshot_file"]).read_text(encoding="utf-8"))).replace("\xa0", " "))
        for m in re.finditer(DATED, t):
            dd = date(int(m[3]), MONTHS[m[2]], int(m[1]))
            for r in regimes(p):
                phrase_by.setdefault((r, dd.isoformat()), set()).add(p["celex"])
                if m[0].startswith("until "):  # a measure applying "until D" drops out of the version of D + 1
                    until_by.setdefault((r, (dd + timedelta(1)).isoformat()), set()).add(p["celex"])
    cons_rows, cons_files = [], 0
    for m in sorted(RAW.glob("SNAPSHOT_MANIFEST_*.csv")):
        for r in csv.DictReader(m.open(encoding="utf-8", newline="")):
            if r["kind"] == "eu_metadata" and r["status"] == "ok" and "consolidations" in r["snapshot_file"]:
                cons_files += 1
                base = r["snapshot_file"].rsplit("_", 1)[1][:-4]
                reg = by[base]["regime"]
                for x in csv.DictReader((RAW / r["snapshot_file"]).open(encoding="utf-8")):
                    vd = x["cons"].rsplit("-", 1)[1]
                    vd = f"{vd[:4]}-{vd[4:6]}-{vd[6:]}"
                    e, ph, un = eff_by.get((reg, vd), set()), phrase_by.get((reg, vd), set()), until_by.get((reg, vd), set())
                    how = "effective_date" if e else "dated_phrase" if ph else "day_after_until" if un else "unexplained"
                    cons_rows.append(dict(base_celex=base, regime=reg, consolidated_celex=x["cons"], version_date=vd,
                                          cellar_document_date=x["d"][:10], explanation=how,
                                          matching_acts=";".join(sorted(e or ph or un)), consolidations_sha256=r["sha256"]))
    if cons_files != 7:
        hard.append(f"C9 expected 7 consolidation lists, found {cons_files}")
    with (PROC / "s05_consolidation_crosscheck.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(cons_rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(cons_rows)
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
    print(f"C2 listed by Cellar: {len(listed)}; stored {len(listed & set(by))}; not stored {len(unresolved)} "
          f"(no English text {sum(c in failed for c in unresolved)}, excluded at S03 {sum(decided.get(c) == 'excluded' for c in unresolved)}); unaccounted: {len(missing)}")
    print(f"C3 adoption date text vs Cellar: compared {sum(1 for c in cellar_date if c in by and by[c]['adoption_date'])}, mismatches {len(date_mismatch)}: {date_mismatch[:10]}")
    print(f"C4 publication lag days: min {lags[0]}, median {lags[len(lags) // 2][0]}, max {lags[-3:]}; >60 days: {[x for x in lags if x[0] > 60]}")
    print(f"C5 effective-date rules (acts): {rules}; without date: {[o['celex'] for o in acts if not o['effective_date']]}")
    print(f"C6 energy screen: candidate RU {sum(o['energy_screen'] == 'candidate' and o['regime'] == 'RU' for o in acts)}, "
          f"IR {sum(o['energy_screen'] == 'candidate' and o['regime'] == 'IR' for o in acts)}; excluded {sum(o['energy_screen'] != 'candidate' for o in acts)}")
    for r in ("RU", "IR"):
        ds = sorted(d(o["oj_date"]) for o in acts if o["regime"] == r)
        gaps = sorted(((b - a).days, a.isoformat(), b.isoformat()) for a, b in zip(ds, ds[1:]))[-2:]
        print(f"C7 {r}: {len(ds)} acts, largest gaps between OJ dates {gaps}")
    print(f"C8 Category 2 overlap by CELEX: {overlap} ({len(cat2_files)} events files, {len(cat2)} CELEX)")
    ex = {}
    for c in cons_rows:
        ex[c["explanation"]] = ex.get(c["explanation"], 0) + 1
    print(f"C9 consolidated versions: {len(cons_rows)} in {cons_files} lists; {ex}; version date != Cellar date: "
          f"{sum(c['version_date'] != c['cellar_document_date'] for c in cons_rows)}")
    print("C9 unexplained (EUS-006):", [(c["consolidated_celex"]) for c in cons_rows if c["explanation"] == "unexplained"])
    print(f"C10 corrigenda whose label does not name the corrected act: {len(c10)} of {sum(p['kind'] == 'eu_text_corrigendum' for p in prof)}")
    for x in c10:
        print("   ", x)
    print("HARD CHECKS:", "PASS" if not hard else hard)
    return 1 if hard else 0


if __name__ == "__main__":
    sys.exit(main())
