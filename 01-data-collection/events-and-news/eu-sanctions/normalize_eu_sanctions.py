"""S06: normalized, SQL-ready exports (offline). No correction is applied (none is needed, see DISCREPANCIES.md).

usage: python -I normalize_eu_sanctions.py
Writes processed/policy_events.csv (049 columns, one row per act) and processed/sanction_energy_provisions.csv
(one row per ELI unit, i.e. article, annex or numbered amendment point, whose text contains an energy term).
Dates in provisions are kept as verbatim phrases; no application date is inferred from them.
"""
import csv, html, re
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW, PROC = HERE / "raw", HERE / "processed"
SID = "EVENTS_AND_NEWS__EU_SANCTIONS"
CELLAR = "http://publications.europa.eu/resource/celex/"
TERMS = [r"crude oil", r"petroleum products", r"\b2709\b", r"\b2710\b", r"price cap", r"natural gas", r"liquefied natural gas",
         r"\bcoal\b", r"oil and gas", r"refin", r"tanker", r"\boil\b", r"\bgas\b", r"\benergy\b"]
MEASURES = [("price_cap", r"price cap"), ("import_ban", r"\b(?:purchase|import|transfer)\b"), ("export_ban", r"\bexport\b"),
            ("services", r"technical assistance|brokering|financing|financial assistance|insurance|reinsurance"),
            ("transport", r"tanker|maritime transport|vessel|\bships?\b"), ("investment", r"investment|participation|acquisition")]
DATED = r"(?:from|as of|as from|until|by|before|after|on) \d{1,2} (?:January|February|March|April|May|June|July|August|September|October|November|December) \d{4}"
EV_COLS = ("source_id,source_snapshot_sha256,event_code,event_type,event_title,event_url,document_date,announced_date,enacted_date,"
           "effective_date,gazette_publication_date,public_known_date,public_date_basis,date_evidence_sha256,effective_evidence_sha256").split(",")
PR_COLS = "source_id,source_snapshot_sha256,event_code,provision_ref,measure_type,product_terms,cn_codes,dated_phrases,quoted_text".split(",")


def flat(fragment):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", fragment)).replace("\xa0", " ")).strip()


def event_type(label):
    l = label.upper()
    for key, t in (("CORRIGENDUM", "corrigendum"), ("COMMON POSITION", "common_position"), ("IMPLEMENTING REGULATION", "implementing_regulation"),
                   ("IMPLEMENTING DECISION", "implementing_decision"), ("COMMISSION REGULATION", "commission_regulation"),
                   ("REGULATION", "regulation"), ("DECISION", "cfsp_decision")):
        if key in l:
            return t
    return "corrigendum" if not l else "other"


def units(doc):
    """(ref, text) per ELI unit; a repeated ELI id (5 acts repeat an annex id) gets a suffix #2, #3, ..."""
    seen = {}
    for ref, text in eli_units(doc):
        seen[ref] = seen.get(ref, 0) + 1
        yield (ref if seen[ref] == 1 else f"{ref}#{seen[ref]}"), text


def eli_units(doc):
    """(ref, text) per ELI article/annex; numbered amendment points of an article become ref art_N.pnt_K."""
    parts = re.split(r'(<div class="eli-(?:subdivision|container)" id="((?:art|anx)_[^"]+)")', doc)
    for i in range(1, len(parts) - 1, 3):
        ref, body = parts[i + 1], parts[i + 2]
        body = re.split(r'<div class="eli-(?:subdivision|container)" id="(?!(?:art|anx)_)', body)[0]
        if ref.startswith("art_"):
            pts = re.split(r'<td[^>]*>\s*<p class="oj-normal">\((\d+)\)</p>\s*</td>', body)
            if len(pts) > 3:  # amending article: one unit per top-level numbered point
                for k in range(1, len(pts) - 1, 2):
                    yield f"{ref}.pnt_{pts[k]}", flat(pts[k + 1])
                continue
        yield ref, flat(body)


def main():
    checks = {r["celex"]: r for r in csv.DictReader((PROC / "s05_act_checks.csv").open(encoding="utf-8"))}
    prof = {r["celex"]: r for r in csv.DictReader((PROC / "s04_act_profile.csv").open(encoding="utf-8"))}
    events, provs = [], []
    for celex, p in prof.items():
        c = checks[celex]
        doc = (RAW / p["snapshot_file"]).read_text(encoding="utf-8")
        lines = [x for x in (flat(t) for t in re.split(r"</p>", doc)) if x]
        head = next((lines[i:i + 3] for i, x in enumerate(lines[:20]) if x == p["act_label"] and i + 2 < len(lines) and lines[i + 1].startswith("of ")), [])
        title = (" ".join(head) or p["act_label"]  # original wording: label, "of <date>", title line
                 or next((x for x in lines[:30] if x.lower().startswith("corrigendum")), celex))
        code = f'{p["regime"]}:{celex}'
        events.append(dict(source_id=SID, source_snapshot_sha256=p["sha256"], event_code=code, event_type=event_type(p["act_label"]),
                           event_title=title,
                           event_url=CELLAR + celex.replace("(", "%28").replace(")", "%29"),
                           document_date=p["adoption_date"], announced_date="", enacted_date=p["signature_date"],
                           effective_date=c["effective_date"], gazette_publication_date=p["oj_date"], public_known_date=p["oj_date"],
                           public_date_basis="OFFICIAL_JOURNAL", date_evidence_sha256=p["sha256"],
                           effective_evidence_sha256=p["sha256"] if c["effective_date"] else ""))
        if c["energy_screen"] != "candidate":
            continue
        for ref, text in units(doc):
            low = text.lower()
            terms = [t.replace(r"\b", "") for t in TERMS if re.search(t, low)]
            if not terms:
                continue
            provs.append(dict(source_id=SID, source_snapshot_sha256=p["sha256"], event_code=code, provision_ref=ref,
                              measure_type=";".join(m for m, rx in MEASURES if re.search(rx, low)) or "other",
                              product_terms=";".join(terms), cn_codes=";".join(sorted(set(re.findall(r"\b27\d{2}(?: \d{2}){0,3}\b", text)))),
                              dated_phrases=" | ".join(dict.fromkeys(re.findall(DATED, text))), quoted_text=text))
    keys = [(e["source_snapshot_sha256"], e["event_code"]) for e in events]
    assert len(keys) == len(set(keys)), "049 primary key unique"
    assert all(not e["effective_date"] or e["effective_evidence_sha256"] for e in events), "CK_policy_events_effective"
    assert all(e["gazette_publication_date"] and e["event_title"] for e in events), "OJ date and title on every event"
    ev = set(keys)
    assert all((x["source_snapshot_sha256"], x["event_code"]) in ev for x in provs), "provision -> event FK"
    pk = [(x["source_snapshot_sha256"], x["event_code"], x["provision_ref"]) for x in provs]
    assert len(pk) == len(set(pk)), "provision key unique"
    assert all(x["quoted_text"] for x in provs), "every provision quotes the text"
    for name, cols, data in (("policy_events.csv", EV_COLS, events), ("sanction_energy_provisions.csv", PR_COLS, provs)):
        with (PROC / name).open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
            w.writeheader()
            w.writerows(sorted(data, key=lambda r: (r["event_code"], r.get("provision_ref", ""))))
    acts = {x["event_code"] for x in provs}
    mt = {}
    for x in provs:
        for m in x["measure_type"].split(";"):
            mt[m] = mt.get(m, 0) + 1
    print(f"events {len(events)} (types {dict(sorted({t: sum(e['event_type'] == t for e in events) for t in {e['event_type'] for e in events}}.items()))});"
          f" with effective date {sum(bool(e['effective_date']) for e in events)}; title is label only {sum(e['event_title'] == prof[e['event_code'].split(':')[1]]['act_label'] for e in events)}")
    print(f"provisions {len(provs)} from {len(acts)} of {sum(c['energy_screen'] == 'candidate' for c in checks.values())} candidate acts;"
          f" RU {sum(x['event_code'].startswith('RU') for x in provs)}, IR {sum(x['event_code'].startswith('IR') for x in provs)};"
          f" with CN codes {sum(bool(x['cn_codes']) for x in provs)}; with dated phrases {sum(bool(x['dated_phrases']) for x in provs)}")
    print("measure types:", mt)
    review = []  # EUS-005: candidate acts with no energy term inside an ELI article/annex unit
    for c, r in sorted(checks.items()):
        if r["energy_screen"] != "candidate" or f"{r['regime']}:{c}" in acts:
            continue
        doc = (RAW / prof[c]["snapshot_file"]).read_text(encoding="utf-8")
        t = flat(doc)
        hit = next((m for m in (re.search(x, t.lower()) for x in TERMS) if m), None)
        review.append(dict(event_code=f"{r['regime']}:{c}", source_snapshot_sha256=r["snapshot_sha256"],
                           reason="no_eli_markup" if 'id="art_' not in doc else "energy_term_outside_articles",
                           first_context=t[max(0, hit.start() - 150):hit.start() + 150] if hit else ""))
    with (PROC / "s06_review_acts.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(review[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(review)
    print("candidate acts without any energy provision (s06_review_acts.csv):", len(review), {k: sum(x["reason"] == k for x in review) for k in {x["reason"] for x in review}})
    print("ALL ASSERTIONS PASS")


if __name__ == "__main__":
    main()
