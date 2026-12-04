"""S06: normalized, SQL-ready exports (offline). No correction is applied (none is needed, see DISCREPANCIES.md).

usage: python -I normalize_eu_sanctions.py
Writes processed/policy_events.csv (049 columns, one row per act) and processed/sanction_energy_provisions.csv
(one row per ELI unit, i.e. article, annex or numbered amendment point, whose text contains an energy term).
Dates in provisions are kept as verbatim phrases; no application date is inferred from them.
"""
import csv, html, json, re
from datetime import date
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
PR_COLS = ("source_id,source_snapshot_sha256,event_code,provision_ref,measure_type,product_terms,cn_codes,dated_phrases,"
           "application_date,application_date_phrase,transition_end_date,transition_end_date_phrase,quoted_text").split(",")
# Structured dates (owner decision 2026-12-04): a date is taken only from one of these phrases in the provision's own text.
# More than one distinct date for a column, or none, leaves the column empty; every case is logged in s06_date_extraction_log.csv.
MONTH_NAMES = "January February March April May June July August September October November December".split()
DATE = r"(\d{1,2}) (%s) (\d{4})" % "|".join(MONTH_NAMES)
DATE_RULES = {
    "application_date": [r"\bappl(?:y|ies)(?: only)? (?:as from|from|as of) " + DATE, r"\bwith effect from " + DATE,
                         r"\bprohibited as of " + DATE,  # "starting as of" removed at the second S06 review: all 4 hits start a price-cap calculation period
                         # added at the second S06 review (2026-12-04), recurring phrasings read in context:
                         r"\bprohibited,? as (?:of|from) " + DATE,                       # "It shall be prohibited, as of 24 July 2023, to ..."
                         r"\bAs from " + DATE + r"(?=, it shall be prohibited)",          # "As from 5 February 2023, it shall be prohibited ..."
                         r"\bshall apply\b[^.;:]{0,120}?\bas of " + DATE],              # "shall apply in respect of entry number 1 ... as of 25 January 2027"
    "transition_end_date": [r"\b(?:execution|performance|termination|wind[- ]down)\b[^.;]{0,120}?\b(?:until|by) " + DATE,
                            r"\b(?:shall|do|does) not apply until " + DATE,
                            # added at the second S06 review (2026-12-04):
                            r"\bshall not apply\b[^.;:]{0,120}?\buntil " + DATE,          # "shall not apply to goods already in the Union on ... until 26 May 2025"
                            r"\bmay authorise\b[^.;]{0,200}?\buntil " + DATE]}             # derogation end: "may authorise the sale ... until 31 March 2024"
# Second S06 review: class of every dated phrase in provisions where no column is set (s06_date_review.csv)
REVIEW_CLASSES = [
    ("reference_date", r"\b(?:concluded|entered into|completed|issued|shipped|made|signed|loaded onto a vessel)\b[^.;]{0,40}?\b(?:before|after|prior to|until|on) " + DATE,
     "date that delimits which contracts, goods, instruments or periods are concerned, not when the measure applies"),
    ("reference_date", r"\bperiod of \d+ weeks starting as of " + DATE, "start of a price-cap calculation period, not when a measure applies"),
    ("reference_date", r"\b(?:at|in) [A-Z][a-z]+(?: [A-Z][a-z]+)? on " + DATE, "date and place of signature of an agreement or convention"),
    ("reference_date", r"\b(?:Born|born|resided|ownership or control as of|located in the Union as of|in the Union on)\b[^.;]{0,20}?" + DATE,
     "date that identifies a person, an entity or goods (birth, residence, ownership, location)"),
    ("reference_date", r"\bby " + DATE + r"(?=,? report)|\b(?:Commission|Council) shall,? by " + DATE + r"|\blatest by " + DATE + r"|\bby " + DATE + r"(?= at the latest| and every month)",
     "deadline for a report, notification or transmission, not an application date"),
    ("application, per product", r"\bas of " + DATE + r"(?=, (?:to |for )?(?:crude oil|petroleum products))|\bCN code 27\d\d(?: \d\d)?,? as of " + DATE,
     "application date of one product only (crude oil or petroleum products); the column holds one date per provision, so it stays NULL (EUS-007)"),
]
REVIEW_COLS = "event_code,provision_ref,dated_phrase,classification,reason,context".split(",")
REG_COLS = "source_id,source_snapshot_sha256,event_code,regime,is_principal,basis".split(",")
LOG_COLS = "event_code,provision_ref,column,status,extracted_date,candidate_phrases".split(",")


def iso(m):
    return date(int(m[3]), MONTH_NAMES.index(m[2]) + 1, int(m[1])).isoformat()


def structured_dates(text):
    """{column: (date or '', phrase or '', status, candidate phrases)}; status extracted / null_no_phrase / null_multiple_dates."""
    res = {}
    for col, rules in DATE_RULES.items():
        found = {}
        for rx in rules:
            for m in re.finditer(rx, text):
                found.setdefault(m.group(0), iso(m))
        dates = set(found.values())
        if len(dates) == 1:
            phrase = min(found)  # the dates agree; keep the shortest-sorting phrase as the audit trail
            res[col] = (found[phrase], phrase, "extracted", list(found))
        else:
            res[col] = ("", "", "null_multiple_dates" if dates else "null_no_phrase", list(found))
    return res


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
    events, provs, log = [], [], []
    corr = json.loads((HERE / "corrections.json").read_text(encoding="utf-8"))["corrections"]
    exclude = {(x["key"]["celex"], x["key"]["source_snapshot_sha256"]): x["issue_id"] for x in corr if x["action"] == "exclude"}
    for key in exclude:  # exact key: the CELEX must be in the profile with exactly this snapshot SHA-256
        assert prof.get(key[0], {}).get("sha256") == key[1], f"correction key not found as stored: {key}"
    for celex, p in prof.items():
        if (celex, p["sha256"]) in exclude:
            continue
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
            for col, (dt, phrase, status, cands) in structured_dates(text).items():
                provs[-1][col], provs[-1][col + "_phrase"] = dt, phrase
                log.append(dict(event_code=code, provision_ref=ref, column=col, status=status, extracted_date=dt,
                                candidate_phrases=" | ".join(sorted(cands))))
    keys = [(e["source_snapshot_sha256"], e["event_code"]) for e in events]
    assert len(keys) == len(set(keys)), "049 primary key unique"
    assert all(not e["effective_date"] or e["effective_evidence_sha256"] for e in events), "CK_policy_events_effective"
    assert all(e["gazette_publication_date"] and e["event_title"] for e in events), "OJ date and title on every event"
    ev = set(keys)
    assert all((x["source_snapshot_sha256"], x["event_code"]) in ev for x in provs), "provision -> event FK"
    pk = [(x["source_snapshot_sha256"], x["event_code"], x["provision_ref"]) for x in provs]
    assert len(pk) == len(set(pk)), "provision key unique"
    assert all(x["quoted_text"] for x in provs), "every provision quotes the text"
    for x in provs:  # structured dates: auditable, from the provision's own text, never mixed with event dates
        for col in DATE_RULES:
            dt, ph = x[col], x[col + "_phrase"]
            assert bool(dt) == bool(ph), f"{col} and its phrase are both set or both empty"
            if dt:
                assert ph in x["quoted_text"], f"{col} phrase is verbatim in quoted_text"
                last = list(re.finditer(DATE, ph))[-1]  # every rule ends with the captured date
                assert last.end() == len(ph) and iso(last) == dt, f"{col} equals the date that ends its phrase"
    assert len(log) == len(provs) * len(DATE_RULES), "one log row per provision and date column"
    assert sum(r["status"] == "extracted" for r in log) == sum(bool(x[c]) for x in provs for c in DATE_RULES), "log matches export"
    assert not set(DATE_RULES) & set(EV_COLS), "application/transition dates stay out of policy_events"
    assert len(events) == len(prof) - len(exclude), "every profiled text is an event except the exact-key exclusions"
    # EUS-008 option a: one event per act (principal regime in event_code) + one row per regime for wds.sanction_act_regimes (070, S07)
    regimes = []
    for e in events:
        p = prof[e["event_code"].split(":", 1)[1]]
        for r in sorted({p["regime"]} | set(filter(None, p["relation_regimes"].split(";")))):
            regimes.append(dict(source_id=SID, source_snapshot_sha256=e["source_snapshot_sha256"], event_code=e["event_code"],
                                regime=r, is_principal=int(r == p["regime"]),
                                basis="principal" if r == p["regime"] else "base_act_relation_list"))
    assert all(sum(x["is_principal"] for x in regimes if x["event_code"] == e["event_code"]) == 1 for e in events), "one principal regime per event"
    assert len({(x["event_code"], x["regime"]) for x in regimes}) == len(regimes), "regime rows unique"
    # second S06 review: every dated phrase of provisions with no structured date, classified (s06_date_review.csv)
    date_review = []
    for x in provs:
        if x["application_date"] or x["transition_end_date"] or not x["dated_phrases"]:
            continue
        t = x["quoted_text"]
        for m in re.finditer(DATED, t):
            ends = lambda rx: any(k.end() == m.end() for k in re.finditer(rx, t))
            hit = next((("%s, several different dates" % col.replace("_date", ""), "matches a date rule, but the provision has more than one different date for this column (EUS-007); left NULL")
                        for col, rules in DATE_RULES.items() for rx in rules if ends(rx)), None)
            hit = hit or next(((cls, why) for cls, rx, why in REVIEW_CLASSES if ends(rx)), None)
            cls, why = hit or ("ambiguous", "no rule matches; the date's role depends on the sentence (read in context, see README)")
            date_review.append(dict(event_code=x["event_code"], provision_ref=x["provision_ref"], dated_phrase=m.group(0),
                                    classification=cls, reason=why, context=t[max(0, m.start() - 160):m.end() + 80]))
    for name, cols, data in (("policy_events.csv", EV_COLS, events), ("sanction_energy_provisions.csv", PR_COLS, provs),
                             ("s06_date_extraction_log.csv", LOG_COLS, log), ("sanction_act_regimes.csv", REG_COLS, regimes),
                             ("s06_date_review.csv", REVIEW_COLS, date_review)):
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
