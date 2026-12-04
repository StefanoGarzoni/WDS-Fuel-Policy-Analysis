"""S04: profile every stored act text (offline). Writes processed/s04_act_profile.csv; no database write.

usage: python -I profile_eu_sanctions.py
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
COLS = ("celex,regime,kind,linked_from,snapshot_file,sha256,bytes,act_label,oj_reference,oj_date,adoption_date,"
        "signature_place,signature_date,entry_into_force_clause,energy_terms").split(",")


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
    base = celex if celex in BASES else row["linked_from"]
    return dict(celex=celex, regime=BASES.get(base, ""), kind=row["kind"], linked_from=row["linked_from"],
                snapshot_file=row["snapshot_file"], sha256=row["sha256"], bytes=row["bytes"], act_label=label,
                oj_reference=oj_ref, oj_date=oj_date, adoption_date=adoption,
                signature_place=(done[1] or "") if done else "", signature_date=long_date(done[2]) if done else "",
                entry_into_force_clause=eif[0].strip()[:400] if eif else "",
                energy_terms=";".join(k.replace(r"\b", "") for k in ENERGY if re.search(k, low)))


def main():
    rows = []
    for m in sorted(RAW.glob("SNAPSHOT_MANIFEST_*.csv")):
        rows += [r for r in csv.DictReader(m.open(encoding="utf-8", newline=""))
                 if r["status"] == "ok" and r["kind"].startswith("eu_text")]
    out = [profile(r) for r in rows]
    assert len({o["celex"] for o in out}) == len(out), "one stored text per CELEX"
    assert all(o["regime"] in ("RU", "IR") for o in out), "every act traced to a base act"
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
