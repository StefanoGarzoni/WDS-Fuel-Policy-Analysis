"""S04: profile every stored act text (offline). Writes processed/s04_act_profile.csv; no database write.

usage: python -I profile_eu_sanctions.py
Reads every raw/SNAPSHOT_MANIFEST_*.csv: rows of kind eu_text_base, eu_text_related, eu_text_corrigendum with status ok
(act texts) and, for corrigenda without a stored text, the eu_metadata result of their language query
(processed/s04_metadata_only_corrigenda.csv: metadata only, no text row is created for them).
Fields are read from the act text (OJ header, title, signature, entry-into-force clause). Energy terms are a
screening aid for S04/S05, not a relevance decision.
"""
import csv, hashlib, html, re
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW, OUT = HERE / "raw", HERE / "processed" / "s04_act_profile.csv"
BASES = {"32014R0833": "RU", "32014D0512": "RU", "32012R0267": "IR", "32010D0413": "IR",
         "32010R0961": "IR", "32007R0423": "IR", "32007E0140": "IR"}
MONTHS = {m: i for i, m in enumerate("January February March April May June July August September October November December".split(), 1)}
ENERGY = ["crude oil", "petroleum products", "2709", "2710", "price cap", "natural gas", "liquefied natural gas",
          "coal", "oil and gas", "refin", "tanker", "maritime transport", "insurance", "pipeline",
          r"\boil\b", r"\bgas\b", r"\benergy\b"]  # whole words: recall over precision at screening
COLS = ("celex,regime,relation_regimes,kind,linked_from,snapshot_file,sha256,bytes,act_label,oj_reference,oj_date,adoption_date,"
        "signature_place,signature_date,entry_into_force_clause,energy_terms").split(",")
META_COLS = "celex,regime,linked_from,languages,language_result_file,language_result_sha256,text_status".split(",")


def text_of(b):
    t = html.unescape(re.sub(r"<[^>]+>", "\n", b.decode("utf-8", "replace"))).replace("\xa0", " ")
    return [x.strip() for x in t.split("\n") if x.strip()]


def long_date(s):
    m = re.search(r"(\d{1,2}) (%s) (\d{4})" % "|".join(MONTHS), s or "")
    return date(int(m[3]), MONTHS[m[2]], int(m[1])).isoformat() if m else ""


def profile(row):
    b = (RAW / row["snapshot_file"]).read_bytes()
    assert hashlib.sha256(b).hexdigest() == row["sha256"], row["snapshot_file"]
    lines = text_of(b)
    flat = re.sub(r"\s+", " ", " ".join(lines))
    head = lines[:12]
    oj_date = next((x for x in head if re.fullmatch(r"\d{1,2}\.\d{1,2}\.\d{4}", x)), "")
    oj_date = date(*map(int, reversed(oj_date.split(".")))).isoformat() if oj_date else ""
    oj_ref = next((x for x in head if re.fullmatch(r"(?:L|C|LI|CI) \d+[A-Z]?/\d+", x)), "")
    series = next((i for i, x in enumerate(head) if x in ("Series L", "L series")), None)
    if not oj_ref and series is not None:  # act-by-act OJ (from October 2023): "L series" + act number, no page
        oj_ref = "L " + head[series + 1]
    label_i = next((i for i, x in enumerate(head) if re.match(r"(COUNCIL|COMMISSION|REGULATION|DECISION|CORRIGENDUM|Corrigendum)", x)), None)
    label = head[label_i] if label_i is not None else ""
    adoption = long_date(head[label_i + 1]) if label_i is not None and label_i + 1 < len(head) and head[label_i + 1].startswith("of ") else ""
    done = re.search(r"Done at (?:([A-Z][a-z]+), ?)?(\d{1,2} \w+ \d{4})", flat)  # place may be absent
    eif = re.search(r"[^.]*(?:(?:shall|will) enter into force|shall take effect)[^.]*\.", flat)
    low = flat.lower()
    celex = Path(row["source_url"]).name.replace("%28", "(").replace("%29", ")")
    return dict(celex=celex, regime="", relation_regimes="", kind=row["kind"], linked_from=row["linked_from"],
                snapshot_file=row["snapshot_file"], sha256=row["sha256"], bytes=row["bytes"], act_label=label,
                oj_reference=oj_ref, oj_date=oj_date, adoption_date=adoption,
                signature_place=(done[1] or "") if done else "", signature_date=long_date(done[2]) if done else "",
                entry_into_force_clause=eif[0].strip()[:400] if eif else "",
                energy_terms=";".join(k.replace(r"\b", "") for k in ENERGY if re.search(k, low)))


def main():
    rows, man = [], []
    for m in sorted(RAW.glob("SNAPSHOT_MANIFEST_*.csv")):
        man += [(m.name, r) for r in csv.DictReader(m.open(encoding="utf-8", newline=""))]
    rows = [r for _, r in man if r["status"] == "ok" and r["kind"].startswith("eu_text")]
    out = [profile(r) for r in rows]
    # regime: a base act's own; otherwise that of the act it was acquired from (linked_from), followed up to a base act
    link = {o["celex"]: o["linked_from"] for o in out}
    def regime(c, seen=()):
        if c in BASES:
            return BASES[c]
        return regime(link[c], seen + (c,)) if c in link and c not in seen and link[c] else ""
    # relation_regimes: regimes of every base act whose stored relation list names the act (EUS-008: noted, not resolved)
    rel = {}
    for _, r in man:
        if r["status"] == "ok" and r["kind"] == "eu_metadata" and "sparql_relations_" in r["snapshot_file"]:
            act = r["snapshot_file"].split("sparql_relations_")[1][:-4]
            if act in BASES:
                for x in csv.DictReader((RAW / r["snapshot_file"]).open(encoding="utf-8")):
                    rel.setdefault(x["other"], set()).add(BASES[act])
    for o in out:
        o["regime"] = regime(o["celex"])
        o["relation_regimes"] = ";".join(sorted(rel.get(o["celex"], set()) | ({BASES[o["celex"]]} if o["celex"] in BASES else set())))
    # corrigenda with no stored text: language metadata only
    qarg = {}
    for mname, r in man:
        if r["kind"] == "query":
            qarg[(mname, r["snapshot_file"].split("/")[-1])] = r["linked_from"]
    stored = {o["celex"] for o in out}
    meta = {}
    for mname, r in man:
        if r["status"] == "ok" and r["kind"] == "eu_metadata" and "sparql_languages_" in r["snapshot_file"]:
            c = qarg[(mname, r["linked_from"])]
            langs = sorted(x["lang"].rsplit("/", 1)[1] for x in csv.DictReader((RAW / r["snapshot_file"]).open(encoding="utf-8")))
            assert "ENG" not in langs and c not in stored, c
            failed = [x for _, x in man if x["kind"] == "eu_text_corrigendum" and x["status"] != "ok"
                      and x["source_url"].rsplit("/", 1)[1].replace("%28", "(").replace("%29", ")") == c]
            meta[c] = dict(celex=c, regime=regime(failed[0]["linked_from"]), linked_from=failed[0]["linked_from"], languages=";".join(langs),
                           language_result_file=r["snapshot_file"], language_result_sha256=r["sha256"],
                           text_status=failed[-1]["status"])
    assert len({o["celex"] for o in out}) == len(out), "one stored text per CELEX"
    assert all(o["regime"] in ("RU", "IR") for o in out), "every act traced to a base act"
    assert all(m["regime"] in ("RU", "IR") for m in meta.values()), "every metadata-only corrigendum traced to a base act"
    with (OUT.parent / "s04_metadata_only_corrigenda.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=META_COLS, lineterminator="\n")
        w.writeheader()
        w.writerows(sorted(meta.values(), key=lambda m: (m["regime"], m["celex"])))
    from collections import Counter
    print("texts by kind and regime:", dict(Counter((o["kind"], o["regime"]) for o in out)))
    print("metadata-only corrigenda:", len(meta), dict(Counter(m["regime"] for m in meta.values())))
    print("acts named in relation lists of both regimes (EUS-008):", sorted(o["celex"] for o in out if ";" in o["relation_regimes"]))
    print("regime differs from a relation regime:", sorted(o["celex"] for o in out if o["relation_regimes"] and o["regime"] not in o["relation_regimes"]))
    OUT.parent.mkdir(exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS, lineterminator="\n")
        w.writeheader()
        w.writerows(sorted(out, key=lambda o: (o["regime"], o["oj_date"], o["celex"])))
    n = len(out)
    for k in ("oj_date", "oj_reference", "act_label", "adoption_date", "signature_date", "entry_into_force_clause", "energy_terms"):
        print(f"{k}: {sum(bool(o[k]) for o in out)}/{n}")
    for r in ("RU", "IR"):
        d = sorted(o["oj_date"] for o in out if o["regime"] == r and o["oj_date"])
        print(r, sum(o["regime"] == r for o in out), "acts, OJ dates", d[0], "to", d[-1])
    print("signature date == adoption date:", sum(o["signature_date"] == o["adoption_date"] for o in out if o["signature_date"] and o["adoption_date"]),
          "of", sum(bool(o["signature_date"] and o["adoption_date"]) for o in out))
    print("OJ date before adoption date (error):", sum(o["oj_date"] < o["adoption_date"] for o in out if o["oj_date"] and o["adoption_date"]))


if __name__ == "__main__":
    main()
