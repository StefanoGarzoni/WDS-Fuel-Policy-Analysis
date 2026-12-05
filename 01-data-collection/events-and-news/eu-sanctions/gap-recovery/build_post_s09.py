"""Post-S09 P05 (EUS-G2 / EUS-005): additive provision rows for the 7 crude-oil acts that amend by reference (offline).

usage: python -I build_post_s09.py [selftest]
Writes gr_sanction_energy_provisions.csv: v1 columns (070 `wds.sanction_energy_provisions`) plus `product_terms_basis`.

Rule `by_reference_v1` (post-S09, documented in gap-recovery/README.md): the 7 acts that the S08 review
(../processed/s08_open_case_review.csv, EUS-005, needed_for_analysis = yes) found needed for the crude-oil analysis
have no energy term inside their articles because they amend another provision by reference. For each, the provision
named in the review is cut from the stored text with the v1 ELI splitter; `product_terms` are copied from the v1
provision row of the provision the text refers to, and that reference is quoted verbatim (`REFERENCES`, asserted to be
in the text); `product_terms_basis` records it. Measure type, CN codes, dated phrases and the two structured dates use
the unchanged v1 rules (a date is set only by a v1 phrase rule). Nothing certified is changed; no row is typed by hand.
"""
import csv, sys
from pathlib import Path

csv.field_size_limit(2**31 - 1)
HERE = Path(__file__).resolve().parent
DS = HERE.parent
sys.path.insert(0, str(DS))
import normalize_eu_sanctions as v1  # noqa: E402

# act -> (verbatim phrase of the reference in its text, v1 provision row it points to); a renewal of a whole decision
# points to every v1 provision row of that decision
REFERENCES = {
    "IR:32012R1067": ("contracts referred to in point (b) of Article 12(1)", [("IR:32012R0267", "art_12")]),
    "IR:32015R0229": ("point (b) of Article 28a of Regulation (EU) No 267/2012", [("IR:32012R0267", "art_12")]),
    "IR:32015R1328": ("point (b) of Article 28a of Regulation (EU) No 267/2012", [("IR:32012R0267", "art_12")]),
    "IR:32016R0031": ("point (b) of Article 28a of Regulation (EU) No 267/2012", [("IR:32012R0267", "art_12")]),
    "IR:32015D1337": ("the obligations as referred to in Article 3c(2)", [("IR:32012D0035", "art_1.pnt_2")]),
    "IR:32016D0036": ("the obligations as referred to in Article 3c(2)", [("IR:32012D0035", "art_1.pnt_2")]),
    "RU:32024D2026": ("In Article 9 of Decision 2014/512/CFSP", "RU:32014D0512"),
}
# Article 28a(b) of 267/2012 is the text inserted by 32012R1067 art_1, which itself refers to Article 12(1)(b): checked below
CHAIN = {"point (b) of Article 28a of Regulation (EU) No 267/2012": ("IR:32012R1067", "art_1", "contracts referred to in point (b) of Article 12(1)")}
CHAIN_3C = ("IR:32012D0035", "art_1.pnt_2", "Article 3c")


def rows(name):
    return list(csv.DictReader((DS / "processed" / name).open(encoding="utf-8")))


def build():
    prof = {r["celex"]: r for r in rows("s04_act_profile.csv")}
    v1prov = {(r["event_code"], r["provision_ref"]): r for r in rows("sanction_energy_provisions.csv")}
    review = [r for r in rows("s08_open_case_review.csv") if r["issue_id"] == "EUS-005" and r["needed_for_analysis"] == "yes"]
    assert sorted(r["event_code"] for r in review) == sorted(REFERENCES), "the 7 acts of the S08 review"
    assert v1prov[CHAIN_3C[:2]]["quoted_text"].count(CHAIN_3C[2]) >= 1, "Article 3c is inserted by 32012D0035 art_1.pnt_2"
    out = []
    for r in sorted(review, key=lambda r: r["event_code"]):
        code, ref = r["event_code"], r["provision_ref"]
        p = prof[code.split(":", 1)[1]]
        text = dict(v1.units((v1.RAW / p["snapshot_file"]).read_text(encoding="utf-8")))[ref]
        phrase, targets = REFERENCES[code]
        assert phrase in text, f"{code}: reference phrase verbatim in the text"
        if phrase in CHAIN:  # 28a(b) -> the 32012R1067 text that inserted it -> Article 12(1)(b)
            c, cref, cphrase = CHAIN[phrase]
            assert cphrase in dict(v1.units((v1.RAW / prof[c.split(":")[1]]["snapshot_file"]).read_text(encoding="utf-8")))[cref]
        if isinstance(targets, str):  # renewal of a whole decision: every v1 provision row of it
            targets = sorted(k for k in v1prov if k[0] == targets)
        terms = list(dict.fromkeys(t for k in targets for t in v1prov[k]["product_terms"].split(";")))
        assert terms and all(k in v1prov for k in targets)
        low = text.lower()
        row = dict(source_id=v1.SID, source_snapshot_sha256=p["sha256"], event_code=code, provision_ref=ref,
                   measure_type=";".join(m for m, rx in v1.MEASURES if v1.re.search(rx, low)) or "other",
                   product_terms=";".join(terms), cn_codes=";".join(sorted(set(v1.re.findall(r"\b27\d{2}(?: \d{2}){0,3}\b", text)))),
                   dated_phrases=" | ".join(dict.fromkeys(v1.re.findall(v1.DATED, text))), quoted_text=text)
        for col, (dt, ph, _, _) in v1.structured_dates(text).items():
            row[col], row[col + "_phrase"] = dt, ph
        row["product_terms_basis"] = f"by_reference_v1: '{phrase}' -> " + ", ".join(f"{a}/{b}" for a, b in targets)
        out.append(row)
    assert not {(r["event_code"], r["provision_ref"]) for r in out} & set(v1prov), "additive: no v1 provision key reused"
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    out = build()
    with (HERE / "gr_sanction_energy_provisions.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=v1.PR_COLS + ["product_terms_basis"], lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    for r in out:
        print(r["event_code"], r["provision_ref"], r["measure_type"], r["product_terms"], "| transition_end", r["transition_end_date"] or "NULL",
              "| dated:", r["dated_phrases"])
    print(len(out), "additive provision rows")


def selftest():
    out = build()
    assert len(out) == 7 and all(r["product_terms"] and r["quoted_text"] for r in out)
    assert all(bool(r[c]) == bool(r[c + "_phrase"]) for r in out for c in v1.DATE_RULES)
    print("SELFTEST PASS")


if __name__ == "__main__":
    selftest() if sys.argv[1:] == ["selftest"] else main()
