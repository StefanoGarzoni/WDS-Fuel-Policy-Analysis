"""S05: quality checks on the S04 profile (offline). Exit code 1 if a hard check fails.

usage: python -I validate_policy_timeline.py
Writes processed/s05_act_checks.csv (one row per acquired act) and processed/s05_candidate_acts.csv (search hits
whose title names a fuel or excise measure, with acquisition state). Nothing is corrected.
"""
import csv, html, json, re, sys
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW, PROC = HERE / "raw", HERE / "processed"
CAT2 = HERE.parents[1] / "policies-and-incentives"
TITLE_TERMS = r"accis|imposta di fabbricazione|imposte di fabbricazione|oli minerali|prodotti petroliferi|carburant|benzina|gasolio|prezzi petroliferi"
URN_TYPE = {"LEGGE": "legge", "DECRETO-LEGGE": "decreto.legge", "DECRETO LEGISLATIVO": "decreto.legislativo"}
EIF = [("day_following", r"entra in vigore il giorno successivo", 1), ("day_of_publication", r"entra in vigore il giorno stesso|entra in vigore il giorno della", 0),
       ("fifteenth_day", r"quindicesimo giorno successivo", 15)]


def act_key(kind, num, day):
    return f"{URN_TYPE.get(kind, kind.lower())}:{day};{int(num)}"


def cat2_keys():
    keys = set()
    for f in CAT2.glob("*/**/processed/*events*.csv"):
        for r in csv.DictReader(f.open(encoding="utf-8")):
            keys |= set(re.findall(r"urn:nir:stato:([a-z.]+:\d{4}-\d{2}-\d{2};\d+)", r.get("event_url", "")))
            for t, day, mon, yr, n in re.findall(r"(legge|decreto-legge|decreto legislativo) (\d{1,2}) (\w+) (\d{4}),? n\. ?(\d+)", r.get("event_title", "").lower()):
                keys.add(f"{t.replace('-', '.').replace(' ', '.')}:{yr}-{mon}-{day};{n}")  # month name kept: compared by number/year below
    return keys


def main():
    arts = list(csv.DictReader((PROC / "s04_article_profile.csv").open(encoding="utf-8")))
    hits = {h["codice_redazionale"]: h for h in csv.DictReader((PROC / "s04_search_hits.csv").open(encoding="utf-8"))}
    hard, acts = [], {}
    for a in arts:
        acts.setdefault(a["codice_redazionale"], []).append(a)
    c2 = cat2_keys()
    c2_numyear = {(k.split(":")[0], k.split(";")[1], k.split(":")[1][:4]) for k in c2}
    rows = []
    for code, aa in acts.items():
        a0 = aa[0]
        h = hits.get(code)
        # P2 Gazzetta date and number: article endpoint vs search endpoint
        p2 = "no_search_hit" if not h else ("ok" if (h["gu_date"], str(h["gu_number"])) == (a0["gu_date"], str(a0["gu_number"])) else "MISMATCH")
        if p2 == "MISMATCH":
            hard.append(f"P2 {code}")
        # P3 entry into force from the act's own article
        rule, eff, src = "not_found", "", ""
        for a in sorted(aa, key=lambda x: (int(x["id_articolo"]), int(x["sotto_articolo"])), reverse=True):
            t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", json.loads((RAW / a["snapshot_file"]).read_bytes())["data"]["atto"]["articoloHtml"] or "")))
            if "entra in vigore" in t.lower():
                src = a["sha256"]
                for name, rx, days in EIF:
                    if re.search(rx, t, re.I):
                        rule, eff = name, (date.fromisoformat(a0["gu_date"]) + timedelta(days)).isoformat()
                        break
                else:
                    rule = "other_wording"
                break
        typ = a0["act_type"]
        num = re.search(r"n\. (\d+)", a0["act_title"])[1]
        overlap = (URN_TYPE.get(typ, typ.lower()), num, a0["act_date"][:4]) in c2_numyear
        rows.append(dict(codice_redazionale=code, act_title=a0["act_title"], act_date=a0["act_date"], gu_date=a0["gu_date"],
                         articles=len(aa), fuel_articles=sum(bool(x["fuel_terms"]) for x in aa), gu_check=p2,
                         entry_into_force_rule=rule, entry_into_force_date=eff, eif_evidence_sha256=src,
                         category2_overlap="yes" if overlap else "no"))
    # P5 coverage: hits whose title names a fuel/excise measure, from 1970, acquired or not
    cand = []
    for h in hits.values():
        if h["gu_date"] >= "1970-01-01" and re.search(TITLE_TERMS, h["title"], re.I):
            key = (URN_TYPE.get(h["act_type"], h["act_type"].lower()), str(int(h["act_number"])) if h["act_number"].isdigit() else h["act_number"], h["act_date"][:4])
            cand.append(dict(codice_redazionale=h["codice_redazionale"], act_type=h["act_type"], act_number=h["act_number"],
                             act_date=h["act_date"], gu_date=h["gu_date"], title=h["title"],
                             acquired="yes" if h["codice_redazionale"] in acts else "no",
                             category2_overlap="yes" if key in c2_numyear else "no"))
    cand.sort(key=lambda c: (c["gu_date"], c["codice_redazionale"]))
    PROC.mkdir(exist_ok=True)
    for name, data in (("s05_act_checks.csv", rows), ("s05_candidate_acts.csv", cand)):
        with (PROC / name).open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(data)
    for r in rows:
        if r["entry_into_force_date"] and r["entry_into_force_date"] < r["gu_date"]:
            hard.append(f"P3 entry into force before GU {r['codice_redazionale']}")
    print(f"P2 GU date/number article vs search endpoint: {sum(r['gu_check'] == 'ok' for r in rows)} ok, "
          f"{sum(r['gu_check'] == 'MISMATCH' for r in rows)} mismatch, {sum(r['gu_check'] == 'no_search_hit' for r in rows)} not in search lists")
    print("P3 entry into force:", {k: sum(r['entry_into_force_rule'] == k for r in rows) for k in sorted({r['entry_into_force_rule'] for r in rows})},
          [(r["act_title"], r["entry_into_force_rule"]) for r in rows if not r["entry_into_force_date"]])
    print("P4 Category 2 overlap (acquired acts):", [r["act_title"] for r in rows if r["category2_overlap"] == "yes"])
    by_dec = {}
    for c in cand:
        if c["acquired"] == "no":
            by_dec[c["gu_date"][:3] + "0s"] = by_dec.get(c["gu_date"][:3] + "0s", 0) + 1
    print(f"P5 candidate acts by title since 1970: {len(cand)}; acquired {sum(c['acquired'] == 'yes' for c in cand)}; "
          f"not acquired {sum(c['acquired'] == 'no' for c in cand)} {dict(sorted(by_dec.items()))}; Category 2 overlap {sum(c['category2_overlap'] == 'yes' for c in cand)}")
    print("HARD CHECKS:", "PASS" if not hard else hard)
    return 1 if hard else 0


if __name__ == "__main__":
    sys.exit(main())
