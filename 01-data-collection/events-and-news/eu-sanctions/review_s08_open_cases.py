"""S08: record the review of EUS-005 (17 acts without an energy provision row) and EUS-007 (30 multi-date cases) as far
as the analysis needs them (crude oil and petroleum products). Offline; writes processed/s08_open_case_review.csv.

usage: python -I review_s08_open_cases.py
Nothing here sets a data value: the exports and SQL rows are unchanged. EUS-005 outcomes were decided by reading each act's
articles (S08, 2026-12-04) and are recorded with a verbatim excerpt; EUS-007 rows are classified by rule from the exported
product terms and CN codes, and keep the candidate phrases from the S06 log.
"""
import csv, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I drops the script folder from sys.path
import normalize_eu_sanctions as N

PROC = N.PROC
NEEDED = re.compile(r"crude oil|petroleum products|\b27(?:09|10)\b")
DEROGATION = "needed: extends the end date of the Iran crude-oil / petroleum-products contract derogation in another act's article; "
EUS005 = {  # outcome after reading the articles, by CELEX
    "32015R0229": DEROGATION, "32015R1328": DEROGATION, "32016R0031": DEROGATION, "32015D1337": DEROGATION, "32016D0036": DEROGATION,
    "32012R1067": "needed: inserts Article 28a of Regulation 267/2012 (exemption for rights from production sharing agreements, energy security); ",
    "32024D2026": "needed: renews Decision 2014/512/CFSP (Russia sectoral measures, energy included) until a printed date; ",
    "32022R0262": "not needed: articles concern transferable securities and circumvention; oil terms only in recitals; ",
    "32009R1228": "not needed: export authorisation and annex procedure; energy term only in recitals (IAEA); ",
    "32016D0609": "not needed: amends the Annex II list; energy term only in recitals (IAEA); ",
    "32016R0603": "not needed: amends the Annex IX list; energy term only in recitals (IAEA); ",
    "32013D0497": "not needed: listing criteria (nuclear proliferation); ",
    "32013R0971": "not needed: listing criteria (evasion of the Regulation); ",
    "32007R0618": "not needed: military list and export authorisation; ",
    "32023D0726": "not needed: humanitarian exemptions; ",
    "32023R0720": "not needed: humanitarian exemptions; ",
    "32014D0776": "not needed: listing of a person (financing of Iranian crude-oil transactions); no ELI markup; ",
}
TAIL = "act-level event kept and visible through sanction_events_known_at; no provision row is created by hand (a rule change would be an S06 step)"
COLS = "issue_id,event_code,provision_ref,column,needed_for_analysis,outcome,evidence".split(",")


def main():
    csv.field_size_limit(10 ** 9)
    prof = {r["celex"]: r for r in csv.DictReader((PROC / "s04_act_profile.csv").open(encoding="utf-8"))}
    out = []
    review = list(csv.DictReader((PROC / "s06_review_acts.csv").open(encoding="utf-8")))
    assert {r["event_code"].split(":")[1] for r in review} == set(EUS005), "EUS-005 act list changed"
    for r in review:
        c = r["event_code"].split(":")[1]
        doc = (N.RAW / prof[c]["snapshot_file"]).read_text(encoding="utf-8")
        u = list(N.units(doc))
        ref, text = u[0] if u else ("", N.flat(doc)[:600])
        out.append(dict(issue_id="EUS-005", event_code=r["event_code"], provision_ref=ref, column="",
                        needed_for_analysis="yes" if EUS005[c].startswith("needed") else "no",
                        outcome=EUS005[c] + TAIL, evidence=text[:400]))
    prov = {(x["event_code"], x["provision_ref"]): x for x in csv.DictReader((PROC / "sanction_energy_provisions.csv").open(encoding="utf-8"))}
    multi = [r for r in csv.DictReader((PROC / "s06_date_extraction_log.csv").open(encoding="utf-8")) if r["status"] == "null_multiple_dates"]
    assert len(multi) == 30, len(multi)
    for r in multi:
        x = prov[(r["event_code"], r["provision_ref"])]
        need = bool(NEEDED.search(x["product_terms"] + " " + x["cn_codes"]))
        out.append(dict(issue_id="EUS-007", event_code=r["event_code"], provision_ref=r["provision_ref"], column=r["column"],
                        needed_for_analysis="yes" if need else "no",
                        outcome=("needed: crude oil or petroleum products; " if need else "not needed for crude/petroleum analysis; ")
                        + "the printed dates are different deadlines for different contracts, products or Member States, so the column stays NULL; "
                          "use the candidate phrases (verbatim) per clause",
                        evidence=r["candidate_phrases"]))
    with (PROC / "s08_open_case_review.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS, lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    for i in ("EUS-005", "EUS-007"):
        rows = [o for o in out if o["issue_id"] == i]
        print(i, len(rows), "needed", sum(o["needed_for_analysis"] == "yes" for o in rows))


if __name__ == "__main__":
    main()
