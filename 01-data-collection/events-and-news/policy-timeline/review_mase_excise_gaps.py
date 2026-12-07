"""S08 follow-up (PT-012, D2): offline review of the MASE excise-change months that no policy-timeline act explains.

usage: python -I review_mase_excise_gaps.py
Reads the certified MASE monthly CSV from Git HEAD (pinned blob, as build_mase_monthly_s08_loader.py), the processed
policy_events.csv and s04_article_profile.csv, and the stored article JSON files (SHA-256 re-checked). Recomputes the D2
set of validate_policy_timeline_s08.sql (a month where excise_eur_l differs from the previous month for petrol or diesel,
with no excise_rate_change/excise_rate_reduction act published or effective from the first day of the previous month to
the end of the month). The rows are the 30 months of the first S08 run (2026-12-04); the script asserts that the D2 gaps
now are exactly those minus IN_D2_NOW (months an event acquired under D7 explains). Writes
processed/s08_mase_excise_gap_review.csv.
No network, no database. The classification is a manual judgement on the stored evidence; candidate acts are leads
from processed/s04_search_hits.csv, never facts.
"""
import csv, hashlib, io, subprocess
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
PROC = HERE / "processed"
CSV_PATH = "01-data-collection/fuel-market/mase-monthly-prices/processed/fuel_prices_monthly_all.csv"
CSV_BLOB = "0bba4a43ce576f79089c01663062ef964eb9dd72"
FUELS = ("petrol", "diesel")
EXCISE = {"excise_rate_change", "excise_rate_reduction"}

S, M, X, U = "explained_by_stored_act", "mase_methodology_or_rounding", "likely_missing_act", "unknown"
NORM = ("Normattiva exact lookup (ricerca/avanzata by type/number/year, as PT-005), then all articles; needs an S02 "
        "decision to admit acts outside the four title searches")
DECREE = ("Not on Normattiva as far as probed (PT-001); Gazzetta blocked, ADM tables not selectable (D6). Probe first "
          "whether Normattiva serves Allegato I of D.Lgs. 504/1995 with its update notes")
L244 = "L. 244/2007 (007G0264) art. 1 is stored only up to comma 100: re-acquire the whole article (commi 290-291)"
TAIL = "first full month at the rate reached in {}: monthly averaging, no new rate"
# MASE monthly weighting is not documented here: step shares are observed, no day of change is inferred
# month: (class, linked month, stored evidence [(codice, article)], candidate act (lead only), search, note)
J = {
    "1996-02": (X, "", [], "L. 549/1995 (095G0612, GU 1995-12-29; search tags: accisa carburanti, aliquote di accisa "
                "sulla benzina)", NORM, "Petrol only, level then constant to 1998-12; no stored text gives the rate; "
                "weak lead"),
    "1999-01": (S, "", [("099G0435", "1")], "", "", "Stored note in DPR 361/1999 art. 1: DPCM 15 January 1999 "
                "(carbon tax, L. 448/1998 art. 8 c. 5-6) set rates from 16 January 1999, incl. gasolio L. 780.731/1000 L "
                "= 403.21 EUR, equal to MASE diesel 1999-02. The DPCM itself is not an event (decree, PT-001)"),
    "1999-02": (M, "1999-01", [("099G0435", "1")], "", "", TAIL.format("1999-01 (16 January 1999)")),
    "2000-01": (S, "", [("099G0470", "1")], "", "", "Stored update note (2) in DL 383/1999 art. 1: Decreto 29 December "
                "1999 (GU 1999-12-31) kept the rate to 3 January 2000 and set from 4 January 2000 benzina senza piombo "
                "L. 1.019.986 and gasolio L. 751.564/1000 L (= 526.78 and 388.15 EUR, MASE 2000-02). The January value "
                "mixes both rates; MASE weighting not reproduced"),
    "2000-02": (M, "2000-01", [("099G0470", "1")], "", "", TAIL.format("2000-01 (4 January 2000)")),
    "2000-03": (S, "", [("099G0470", "1")], "", "", "Stored update notes (4) and (5) in DL 383/1999 art. 1: Decreto 23 "
                "February 2000 (GU 2000-02-29) rates from 1 March 2000; Decreto 17 March 2000 (GU 2000-03-23) from its "
                "entry into force to 30 April 2000: L. 1.007.486 and 739.064 (= 520.32 and 381.69 EUR, MASE 2000-04)"),
    "2000-04": (M, "2000-03", [("099G0470", "1")], "", "", TAIL.format("2000-03 (Decreto 17 March 2000)")),
    "2004-01": (X, "", [("099G0435", "1")], "L. 350/2003 (003G0383, GU 2003-12-27) or DL 355/2003 (003G0388, GU "
                "2003-12-29)", NORM + "; if set by decree: " + DECREE, "Petrol only. The stored DPR 361/1999 premise "
                "says L. 448/1998 art. 8 c. 5-6 set annual DPCM increases up to 31 December 2004 (mechanism, not this "
                "rate)"),
    "2004-02": (M, "2004-01", [], "", "", TAIL.format("2004-01")),
    "2005-02": (X, "", [], "DL 16/2005 (005G0036, GU 2005-02-21) or L. 311/2004 (004G0342, GU 2004-12-31)", NORM,
                "Both fuels show 0.035 of the step in February: change late in the month by the observed share. New level "
                "564.00 / 413.00 EUR"),
    "2005-03": (M, "2005-02", [], "", "", TAIL.format("2005-02")),
    "2006-10": (X, "", [], "DL 262/2006 (006G0282, GU 2006-10-03)", NORM, "Diesel only; step share 0.743"),
    "2006-11": (M, "2006-10", [], "", "", TAIL.format("2006-10")),
    "2007-06": (X, "", [("095G0523", "22"), ("090G0447", "10")], "D.Lgs. 26/2007 (007G0042, GU 2007-03-22, energy "
                "taxation directive)", NORM, "Diesel only; step share 0.900. Many stored TUD and D.Lgs. 398/1990 article versions start on 2007-06-01, and stored DM "
                "110/2008 cites D.Lgs. 26/2007 as amending the TUD"),
    "2007-07": (M, "2007-06", [], "", "", TAIL.format("2007-06")),
    "2008-03": (X, "", [("22G00032", "1"), ("23G00007", "2")], "Decree under L. 244/2007 art. 1 c. 290-291 (VAT "
                "compensation, 'accisa mobile'): stored DL 21/2022 art. 1 and DL 5/2023 art. 2 cite that decree "
                "mechanism", L244 + "; the decree itself: " + DECREE, "Equal cut on both fuels (0.01683 EUR/L at the "
                "2008-04 level), step share 0.032 in March; temporary"),
    "2008-04": (M, "2008-03", [], "", "", TAIL.format("2008-03")),
    "2008-05": (X, "2008-03", [("22G00032", "1")], "End of the 2008-03 cut (same decree mechanism)", L244 + "; the "
                "decree itself: " + DECREE, "Cut reversed during May 2008 (0.00217 of 0.01683 left in the May value); the "
                "2008-06 match with DM 110/2008 in D2 is the averaging tail of this reversal, not that decree"),
    "2011-07": (X, "", [], "None in the stored search hits (DL 98/2011, GU 2011-07-06, is too late for a full-month "
                "value)", DECREE, "Equal +0.04190 on both fuels, full-month level from July 2011 (June unchanged)"),
    "2011-11": (X, "", [], "None in the stored search hits", DECREE, "Equal +0.00890 on both fuels, full-month level "
                "from November 2011"),
    "2011-12": (X, "", [], "DL 201/2011 (011G0247, GU 2011-12-06; all three excise search tags)", NORM, "Step share "
                "0.806 for both fuels; new level 704.20 / "
                "593.20 EUR in 2012-01"),
    "2012-01": (M, "2011-12", [], "", "", TAIL.format("2011-12")),
    "2012-06": (X, "", [], "DL 74/2012 (012G0096, GU 2012-06-07; all three excise search tags)", NORM + "; if set by "
                "decree: " + DECREE, "Equal +0.02000 on both fuels; step share 0.667"),
    "2012-07": (M, "2012-06", [], "", "", TAIL.format("2012-06")),
    "2012-08": (X, "", [], "None in the stored search hits", DECREE, "Equal +0.00420 on both fuels; step share 0.388"),
    "2012-09": (M, "2012-08", [], "", "", TAIL.format("2012-08")),
    "2014-03": (X, "", [], "L. 9/2014 (14G00023, GU 2014-02-21, converts DL 145/2013; all three excise search tags)",
                NORM + "; if set by decree: " + DECREE, "Equal +0.00240 on both fuels, full-month level from March 2014; "
                "reversed in 2015-01"),
    "2015-01": (X, "2014-03", [], "L. 190/2014 (14G00203, GU 2014-12-29; four excise search tags)", NORM, "Equal "
                "-0.00240 on both fuels, full-month level from January 2015: reverses 2014-03"),
    "2025-06": (M, "2025-05", [("25G00052", "3")], "", "", TAIL.format("2025-05 (explained in D2 by D.Lgs. 43/2025)") +
                ". Step share 0.645 in 2025-05. The stored art. 3 version (from 2026-09-26) "
                "shows comma 2 abrogated by L. 199/2025, so the text that set 713.40 / 632.40 EUR is not stored"),
    "2026-01": (S, "", [("25G00052", "3")], "L. 199/2025 (25G00212, GU 2025-12-30) abrogated art. 3 c. 2", "", "Stored "
                "D.Lgs. 43/2025 art. 3 c. 1 (published 2025-04-04): from 1 January 2026 benzina and gasolio 672.90 "
                "EUR/1000 L, equal to MASE 2026-01 (0.67290 both). Window mismatch: published 9 months earlier"),
}

# S08 rerun 2026-12-04: the acts acquired under D7 (snapshots 20261204T111220Z, 20261204T112556Z) print these rates;
# the earlier judgement above is replaced from that stored text, not from MASE.
J.update({
    "2004-01": (S, "", [("003G0388", "23"), ("003G0383", "2")], "", "", "DL 355/2003 art. 23 (GU 2003-12-29): benzina "
                "accise 'aumento a euro 558,64 per mille litri' (= MASE 2004-02); L. 350/2003 art. 2 also in the window. "
                "Now explained in D2"),
    "2004-02": (S, "2004-01", [("003G0388", "23")], "", "", "558.64 EUR/1000 L printed in DL 355/2003 art. 23 equals the "
                "MASE level; window mismatch (published 2003-12-29)"),
    "2005-02": (S, "", [("005G0036", "1")], "", "", "DL 16/2005 art. 1 c. 9 (GU 2005-02-21): benzina and gasolio "
                "'aumentate ... a euro 564 ed a euro 413 per mille litri' (= MASE 2005-03). Now explained in D2"),
    "2005-03": (S, "2005-02", [("005G0036", "1")], "", "", "Full-month level equal to DL 16/2005 art. 1 c. 9. Now explained "
                "in D2"),
    "2006-10": (S, "", [("006G0282", "2")], "", "", "DL 262/2006 art. 2 c. 57 (GU 2006-10-03, recovered by the PT-014 "
                "retry): gasolio 'aumentata a euro 416,00 per mille litri' (= MASE 2006-11). Now explained in D2"),
    "2006-11": (S, "2006-10", [("006G0282", "2")], "", "", "Full-month level equal to DL 262/2006 art. 2 c. 57. Now "
                "explained in D2"),
    "2007-06": (S, "", [("007G0042", "6")], "", "", "D.Lgs. 26/2007 art. 6 (GU 2007-03-22): gasolio 'aumentata a euro "
                "423,00 per mille litri' (= MASE 2007-07). Window mismatch: published 2.5 months earlier and its "
                "act-level entry into force is not a fixed rule (other_wording, PT-006); the stored TUD versions start "
                "2007-06-01"),
    "2007-07": (S, "2007-06", [("007G0042", "6")], "", "", "Full-month level equal to D.Lgs. 26/2007 art. 6; window "
                "mismatch as 2007-06"),
    "2011-12": (S, "", [("011G0247", "15")], "", "", "DL 201/2011 art. 15 (GU 2011-12-06): benzina 704,20 and gasolio "
                "593,20 euro per mille litri (= MASE 2012-01). Now explained in D2"),
    "2012-01": (S, "2011-12", [("011G0247", "15")], "", "", "Full-month level equal to DL 201/2011 art. 15. Now explained "
                "in D2"),
    "2012-06": (S, "", [("012G0096", "2")], "", "", "DL 74/2012 art. 2 c. 3 (GU 2012-06-07): increase of 2 cents per "
                "litre to 31 December 2012, set by a provvedimento of the customs agency director (PT-001); 0.70420 + "
                "0.02000 = MASE 2012-07. Now explained in D2"),
    "2012-07": (S, "2012-06", [("012G0096", "2")], "", "", "Full-month level of the DL 74/2012 increase. Now explained "
                "in D2"),
})
IN_D2_NOW = {"2004-01", "2005-02", "2005-03", "2006-10", "2006-11", "2011-12", "2012-01", "2012-06", "2012-07"}


def mprev(d):
    return (d.replace(day=1) - timedelta(days=1)).replace(day=1)


def eom(d):
    return (d.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)


def main():
    raw = subprocess.check_output(["git", "-C", str(REPO), "cat-file", "blob", "HEAD:" + CSV_PATH])
    assert hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest() == CSV_BLOB, "MASE CSV blob changed"
    mase = {(r["date"][:7], r["fuel_type"]): r["excise_eur_l"] for r in csv.DictReader(io.StringIO(raw.decode()))}
    months = sorted({m for m, _ in mase})
    ev = [e for e in csv.DictReader((PROC / "policy_events.csv").open(encoding="utf-8")) if e["event_type"] in EXCISE]
    prof = {(p["codice_redazionale"], p["id_articolo"]): p
            for p in csv.DictReader((PROC / "s04_article_profile.csv").open(encoding="utf-8"))}
    v = lambda m, f: mase.get((m, f))
    chg = {}
    for i, m in enumerate(months[1:], 1):
        d = {f: (v(months[i-1], f), v(m, f)) for f in FUELS if v(months[i-1], f) and v(m, f) and v(months[i-1], f) != v(m, f)}
        if d:
            chg[m] = d
    gaps = []
    for m in chg:
        d0 = date.fromisoformat(m + "-01")
        lo, hi = mprev(d0).isoformat(), eom(d0).isoformat()
        if not any(lo <= e["public_known_date"] <= hi or (e["effective_date"] and lo <= e["effective_date"] <= hi) for e in ev):
            gaps.append(m)
    # rows: the 30 months of the first S08 D2 run; the D2 gaps now are those minus the months a new event explains
    assert len(chg) == 51 and len(J) == 30 and gaps == sorted(set(J) - IN_D2_NOW), (len(chg), sorted(set(gaps) ^ (set(J) - IN_D2_NOW)))
    assert all(J[m][0] == S for m in IN_D2_NOW)
    # a head month's partial value lies strictly between the previous and the next month (its tail) for every fuel
    heads = {J[t][1] for t in J if J[t][0] == M}
    for h in heads:
        t = months[months.index(h) + 1]
        assert J[t][0] == M and J[t][1] == h and all(min(a, v(t, f)) < b < max(a, v(t, f)) for f, (a, b) in chg[h].items()), h
    out = []
    for m in sorted(J):
        cls, linked, evid, cand, search, note = J[m]
        nxt = months[months.index(m) + 1] if months.index(m) + 1 < len(months) else None
        row = {"period_start": m + "-01", "fuels_changed": ";".join(chg[m])}
        for f in FUELS:
            a, b = chg[m].get(f, ("", ""))
            row[f"{f}_excise_prev_eur_l"], row[f"{f}_excise_eur_l"] = a, b
            # share of the step from the previous month to the next month's level that this month already shows
            row[f"{f}_step_share"] = (f"{(float(b) - float(a)) / (float(v(nxt, f)) - float(a)):.3f}"
                                      if a and m in heads else "")
        row["next_month_same_level"] = str(all(v(nxt, f) == chg[m][f][1] for f in chg[m])).lower() if nxt else ""
        files = []
        for k in evid:
            p = prof[k]
            b = (HERE / "raw" / p["snapshot_file"]).read_bytes()
            assert hashlib.sha256(b).hexdigest() == p["sha256"], k
            files.append(f"{k[0]} art. {k[1]}: raw/{p['snapshot_file']} sha256 {p['sha256']}")
        row.update(d2_status_now="gap" if m in gaps else "explained_in_d2", classification=cls, linked_month=linked and linked + "-01", stored_evidence=" | ".join(files),
                   candidate_act_lead=cand, proposed_search=search, note=note)
        out.append(row)
    with (PROC / "s08_mase_excise_gap_review.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    counts = {c: sum(r["classification"] == c for r in out) for c in (S, M, X, U)}
    print(len(out), "months", counts)


if __name__ == "__main__":
    main()
