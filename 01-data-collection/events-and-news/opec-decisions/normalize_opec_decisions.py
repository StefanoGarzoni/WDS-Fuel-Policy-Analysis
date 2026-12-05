"""S06 normalization of opec-decisions (D19, D20, D21, D22). No network access, no database write, raw/ is only read.

usage: python -I normalize_opec_decisions.py run | selftest
Inputs: processed/s04_releases.csv, s04_tables.csv, s04_table_cells.csv, processed/s05_table_checks.csv, the release pages
through their manifest rows (SHA-256 re-checked), IMAGE_TRANSCRIPTIONS_20261205.csv (declared checks),
normalization_rules_v1.json (releases, table cells), normalization_rules_v2.json (decision statements, D22 item 1),
corrections.json, DISCREPANCIES.md. Outputs (processed/):
  s06_market_events.csv              one row per release (wds.market_events)
  s06_market_event_quantities.csv    one row per production-table value cell (wds.market_event_quantities)
  s06_market_event_decisions.csv     one row per decision clause in the release text, rules v2 (wds.market_event_decisions)
  s06_decision_review_sample_v2.csv  30 v2 statements for the owner (never overwritten once owner_check is filled in);
                                     its owner_check values set owner_review / certifiable of the decision rows (OD-020)
  s06_quality_report.json            checks C01-C15, counts, v1/v2 comparison, rule and output hashes
The v1 review sample (s06_decision_review_sample.csv) is history and is no longer written.
Every printed value is kept next to its derived value; nothing is converted or imputed. If a check fails, only the
report is written and the exit code is 1. D19: no full text; statement_text is at most one clause (240 characters).
"""
import csv, hashlib, importlib.util, io, json, re, sys
from collections import Counter, defaultdict
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROC = HERE / "processed"
RULES_FILE, CORR_FILE = HERE / "normalization_rules_v1.json", HERE / "corrections.json"
_spec = importlib.util.spec_from_file_location("v05", HERE / "validate_opec_decisions.py")
v05 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(v05)
p04 = v05.p04
SOURCE_ID, ATTRIBUTION = p04.SOURCE_ID, p04.ATTRIBUTION
RULE_VERSION = "normalization_rules_v1"
RULES2_FILE, DEC_RULE_VERSION = HERE / "normalization_rules_v2.json", "normalization_rules_v2"
SAMPLE_V1, SAMPLE_V2 = "s06_decision_review_sample.csv", "s06_decision_review_sample_v2.csv"
DEC_TYPES = {"increase", "decrease", "level", "maintain", "extension", "compensation", "reaffirmation", "adjustment", "other"}
BANDS = ((2002, 2008), (2009, 2016), (2017, 2020), (2021, 2024), (2025, 2026))
V1_SAMPLE_SHA256 = "70a924cf2c87e5ee3f692805166856f09ec293c2498f3fc3be257808ccad708e"  # s06 v1 sample, kept as history
# s06 v2 sample with the owner's owner_check filled in (2026-12-05, OD-020): any later edit of the file fails C15
V2_REVIEWED_SHA256 = "23d35ad1d5674262f04adfe5693962e5d90c6a292e127496c5d21d0b661c45e7"
CERTIFIED_REVIEW = {"sample_checked_ok", "accepted_by_sample"}
# OD-018: transcribed tables with no stated total, no cross-table match and not in the owner's sample
RESTRICTED = {"557-03-april-2025", "563-03-may-2025", "566-31-may-2025", "569-5-july-2025", "583-30-november-2025", "587-4-january-2026"}
BODY = {"conference_meeting": "conference", "conference_resolutions": "conference", "onomm": "onomm", "jmmc": "jmmc"}
SAMPLE_SIZE, MAX_CLAUSE = 30, 240
MEASURES = {"required_production", "reference_production", "adjustment", "production_level", "voluntary_adjustment",
            "compensation", "quota", "increase", "decrease", "other"}

EVENT_COLS = ["source_id", "release_key", "url", "series", "headline", "meeting_body", "meeting_number", "extraordinary",
              "published_date", "available_from_date", "event_date", "event_date_phrase", "event_date_rule", "place",
              "retrieved_at_utc", "source_snapshot_sha256", "snapshot_file", "attribution"]
QTY_COLS = ["source_id", "release_key", "table_ref", "row", "col", "page", "table_role", "row_label", "entity_type",
            "country_code", "group_code", "column_label", "measure", "period_label", "period_start", "period_end",
            "effective_from", "period_rule", "value_text", "value_numeric", "unit", "unit_source", "reading", "file_sha256",
            "flag", "note", "certifiable", "attribution"]
DEC_COLS = ["source_id", "release_key", "decision_index", "decision_type", "statement_text", "quantity_text", "unit_text",
            "quantity_value", "effective_from_phrase", "effective_from", "published_date", "source_snapshot_sha256",
            "extraction_rule", "owner_review", "certifiable", "attribution"]


def read(name):
    return list(csv.DictReader((PROC / name).open(encoding="utf-8")))


def clean_number(v):
    """Printed value -> DECIMAL-ready string, or '' ('-', 'na.'). Drops footnote marks '(1)', '*', spaces, zero-width
    spaces and thousands separators; unifies dash signs. No rounding, no unit change."""
    t = re.sub(r"\(\d\)|\*+|\s+|​", "", v)
    t = t.replace("–", "-").replace("‐", "-").replace("−", "-").replace(",", "")
    return str(Decimal(t)) if re.fullmatch(r"-?\d+(?:\.\d+)?", t) else ""


def digits(s):
    return re.sub(r"\D", "", re.sub(r"\(\d\)", "", s))


def month(s):
    return p04.MONTHS.get(s[:3].lower())


def year(s):
    return int(s) if len(s) == 4 else 2000 + int(s)  # shortcut: 2-digit years are 20yy; all tables are 2003-2026


def period_of(header, rules):
    """Column header -> {period_label, period_start, period_end, effective_from, period_rule}; empty when not stated."""
    out = dict.fromkeys(("period_label", "period_start", "period_end", "effective_from", "period_rule"), "")
    for r in rules:
        m = re.search(r["pattern"], header, re.I)
        if not m:
            continue
        g = m.groupdict()
        if any(g.get(k) and not month(g[k]) for k in ("m", "m2")):
            continue  # a word that is not a month name
        out.update(period_label=m.group(0), period_rule=r["id"])
        if r["kind"] == "effective_from":
            ym = f"{year(g['y']):04d}-{month(g['m']):02d}"
            out["effective_from"] = f"{ym}-{int(g['d']):02d}" if g.get("d") else ym
        elif r["kind"] == "period_end":
            out["period_end"] = f"{year(g['y2']):04d}-{month(g['m2']):02d}"
        else:
            y1 = year(g["y"]); y2 = year(g["y2"]) if g.get("y2") else y1
            m1 = month(g["m"]) if g.get("m") else 1
            m2 = month(g["m2"]) if g.get("m2") else (m1 if g.get("m") else 12)
            out.update(period_start=f"{y1:04d}-{m1:02d}", period_end=f"{y2:04d}-{m2:02d}")
        return out
    return out


def measure_of(header, role, rules):
    for r in rules["rules"]:
        if re.search(r["pattern"], header, re.I):
            return r["measure"]
    return rules["role_default"].get(role)


def decisions_of(body, rules):
    """Quantity statements of one release text: [{decision_index, decision_type, statement_text, quantity_text, unit_text,
    quantity_value, effective_from_phrase, effective_from}] in text order."""
    q, out = re.compile(rules["quantity"], re.I), []
    for sent in re.split(r"(?<=[.!?])\s+(?=[A-Z‘“\"(])", body):
        bounds = [(m.start(), m.end()) for m in re.finditer(r"; |, (?!\d)", sent)]
        for m in q.finditer(sent):
            cs = max([e for s, e in bounds if e <= m.start()], default=0)
            ce = min([s for s, e in bounds if s >= m.end()], default=len(sent))
            if ce - cs > MAX_CLAUSE:  # long clause: a window around the quantity, still a verbatim substring
                cs = max(cs, min(m.start() - 100, ce - MAX_CLAUSE)); ce = min(ce, cs + MAX_CLAUSE)
                cs = sent.find(" ", cs, m.start()) + 1 if cs and sent[cs - 1] != " " else cs  # whole words only
                ce = sent.rfind(" ", m.end(), ce) if ce < len(sent) and sent[ce] != " " and sent.rfind(" ", m.end(), ce) > 0 else ce
            clause = sent[cs:ce].strip()
            low = clause.lower()
            if re.search(rules["outlook_cue"], low) and not re.search(rules["decision_verb"], low):
                kind = "other"
            else:
                kind = next((t["type"] for t in rules["types"] if re.search(t["pattern"], low)), "other")
            e = re.search(rules["effective_from"], sent, re.I)
            eff = ""
            if e:
                eff = f"{int(e['y']):04d}-{month(e['m']):02d}" + (f"-{int(e['d']):02d}" if e["d"] else "")
            out.append({"decision_index": len(out) + 1, "decision_type": kind, "statement_text": clause,
                        "quantity_text": m.group(0), "unit_text": m["unit"], "quantity_value": str(Decimal(m["num"].replace(",", ""))),
                        "effective_from_phrase": e.group(0) if e else "", "effective_from": eff})
    return out


def effective_in(seg, r, anchored=False):
    """(phrase verbatim, date) from one text piece; date only when the phrase prints the year. anchored: the piece must
    start with the phrase (a neighbouring clause counts only if it is the date of this decision)."""
    for pat in (r["effective_from"], r["effective_after_quantity"]):
        e = re.match(pat, seg.lstrip()) if anchored else re.search(pat, seg)
        if e:
            g = e.groupdict(); m = g.get("m") or g.get("m2"); d = g.get("d") or g.get("d2"); y = g.get("y") or g.get("y2")
            return e.group(0).strip(), (f"{int(y):04d}-{month(m):02d}" + (f"-{int(d):02d}" if d else "")) if y else ""
    return "", ""


def decisions_v2(body, r):
    """Decision clauses of one release text by normalization_rules_v2 (see its 'note'). Returns (rows, rejected, mentions):
    rows in text order with decision_type, statement_text, quantity_*, effective_from_*; rejected = excluded candidate
    clauses [{reason, text}]; mentions = one reason per per-day quantity in the text ('decision_quantity',
    'other_quantity_in_kept_statement' or the reason it is not a decision)."""
    q, V, IV = re.compile(r["quantity"], re.I), re.compile(r["decision_verb"], re.I), re.compile(r["imperative_verb"])
    obj = lambda t: q.search(t) or re.search(r["production_object"], t.lower())
    rows, rejected, mentions = [], [], []
    for sent in re.split(r["sentence_split"], body):
        bd = [(0, 0)] + [(m.start(), m.end()) for m in re.finditer(r["clause_boundary"], sent)] + [(len(sent), len(sent))]
        cl = [(bd[i][1], bd[i + 1][0]) for i in range(len(bd) - 1)]
        cands, seen = [], set()
        for v in sorted(list(V.finditer(sent)) + list(IV.finditer(sent)), key=lambda m: m.start()):
            ci = next(i for i, (a, b) in enumerate(cl) if a <= v.start() < max(b, a + 1))
            if ci not in seen:
                seen.add(ci); cands.append((ci, v))
        kept, rej = [], []
        for ci, v in cands:
            cs, ce = cl[ci]
            for j in range(ci + 1, min(ci + 3, len(cl))):  # verb clause without its object: join the next clauses (no other verb)
                if obj(sent[cs:ce]) or j in seen or cl[j][1] - cs > MAX_CLAUSE:
                    break
                ce = cl[j][1]
            if not obj(sent[cs:ce]):
                ce = cl[ci][1]
            st = sent[cs:ce]; low = st.lower()
            scope = {"statement": low, "head": low[: v.end() - cs + 12], "previous_clause": sent[cl[ci - 1][0]:cl[ci - 1][1]].lower() if ci else ""}
            reason = next((x["reason"] for x in r["exclude"] if re.search(x["pattern"], scope[x["scope"]])), "")
            qs = list(q.finditer(st))
            if not reason and not qs and not re.search(r["production_object"], low):
                reason = "no_production_object"
            if reason:
                rej.append((cs, ce, reason)); rejected.append({"reason": reason, "text": st}); continue
            pre = lambda m: st[:m.start()].lower()
            pick = (next((m for m in qs if pre(m).endswith(("by ", "adjustment of ", "adjustments of "))), None)
                    or next((m for m in qs if not pre(m).endswith(("from ", "of the "))), None) or (qs[0] if qs else None))
            a, b = 0, len(st)
            if b > MAX_CLAUSE:  # verbatim window at word boundaries: from the clause start, or ending at the chosen quantity
                a = max(0, pick.end() - MAX_CLAUSE) if pick and pick.end() > MAX_CLAUSE else 0
                a = st.find(" ", a) + 1 if a else 0
                b = st.rfind(" ", a, a + MAX_CLAUSE + 1)
                b = max(b, pick.end()) if pick else b
            kind = next((t["type"] for t in r["types"] if re.search(t["pattern"], low)), "other")
            if kind == "adjustment":
                kind = next((t["type"] for t in r["adjustment_direction_in_sentence"] if re.search(t["pattern"], sent.lower())), kind)
            segs = [(st, False)]
            for i in range(ci + 1, min(ci + 4, len(cl))):  # following clauses of the same decision, up to the next decision verb
                if i in seen:
                    break
                segs.append((sent[cl[i][0]:cl[i][1]], True))
            if ci and ci - 1 not in seen and not q.search(sent[cl[ci - 1][0]:cl[ci - 1][1]]):
                segs.append((sent[cl[ci - 1][0]:cl[ci - 1][1]], True))
            ph, ef = next((x for x in (effective_in(s, r, an) for s, an in segs) if x[0]), ("", ""))
            kept.append((cs, ce, pick.start() if pick else -1))
            rows.append({"decision_type": kind, "statement_text": st[a:b].strip(), "quantity_text": pick.group(0) if pick else "",
                         "unit_text": pick["unit"] if pick else "", "quantity_value": str(Decimal(pick["num"].replace(",", ""))) if pick else "",
                         "effective_from_phrase": ph, "effective_from": ef, "window_cut": b - a < len(st)})
        for m in q.finditer(sent):
            k = next((x for x in kept if x[0] <= m.start() < x[1]), None)
            rj = next((x for x in rej if x[0] <= m.start() < x[1]), None)
            if k:
                why = "decision_quantity" if k[2] == m.start() - k[0] else "other_quantity_in_kept_statement"
            elif rj:
                why = rj[2]
            else:
                c = next(sent[a:b] for a, b in cl if a <= m.start() < max(b, a + 1)).lower()
                why = next((x["reason"] for x in r["exclude"] if x["scope"] != "previous_clause" and re.search(x["pattern"], c)), "")
                why = why or ("detail_of_kept_decision" if kept else "no_decision_verb")
            mentions.append(why)
    return rows, rejected, mentions


def band(y):
    return next(f"{a}-{b}" for a, b in BANDS if a <= int(y) <= b)


def apply_corrections(rows, corrections, register):
    """Exact-key overrides (file_sha256, release_key, table_ref, row, col, field); issue ID must be in DISCREPANCIES.md and
    the original value must match. Returns the number applied."""
    by = {(r["file_sha256"], r["release_key"], r["table_ref"], str(r["row"]), str(r["col"])): r for r in rows}
    for c in corrections:
        if c["issue_id"] not in register:
            raise ValueError(f"correction without issue in DISCREPANCIES.md: {c['issue_id']}")
        r = by[(c["file_sha256"], c["release_key"], c["table_ref"], str(c["row"]), str(c["col"]))]
        if r[c["field"]] != c["original"]:
            raise ValueError(f"original value differs for {c['issue_id']}")
        r[c["field"]] = c["replacement"]
    return len(corrections)


def to_csv(cols, rows):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cols, lineterminator="\n"); w.writeheader(); w.writerows(rows)
    return buf.getvalue().encode("utf-8")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def build():
    rules = json.loads(RULES_FILE.read_text(encoding="utf-8"))
    rules2 = json.loads(RULES2_FILE.read_text(encoding="utf-8"))["decision_rules"]
    v1_types, rejected, mentions = Counter(), Counter(), Counter()
    man = p04.manifest_files()
    releases, tables = read("s04_releases.csv"), {(t["release_key"], t["table_ref"]): t for t in read("s04_tables.csv")}
    s04_cells = read("s04_table_cells.csv")
    unmapped = {"row_labels": set(), "headers": set()}

    # 1. events (and the release text, read locally for decisions and the event-date re-check)
    events, decisions, texts, rechecks = [], [], {}, []
    for r in releases:
        mf = man[r["snapshot_file"]]
        assert mf["kind"] == "release_page" and mf["sha256"] == r["source_snapshot_sha256"], r["release_key"]
        h, intro, content, _ = p04.release_fields(p04.read_checked(man, r["snapshot_file"]).decode("utf-8", "replace"))
        body = p04.text(intro + " " + content)
        texts[r["release_key"]] = body
        rechecks.append((r, p04.event_date_rule_v1(p04.text(intro), r["published_date_listing"], r["series"])))
        nums = {"conference": r["conference_number"], "onomm": r["onomm_number"], "jmmc": r["jmmc_number"]}
        mb = BODY.get(r["series"]) or next((k for k, n in nums.items() if n), "other")
        events.append({"source_id": SOURCE_ID, "release_key": r["release_key"], "url": r["url"], "series": r["series"],
                       "headline": r["headline"], "meeting_body": mb, "meeting_number": nums.get(mb, ""),
                       "extraordinary": r["extraordinary"], "published_date": r["published_date_listing"],
                       "available_from_date": (date.fromisoformat(r["published_date_listing"]) + timedelta(days=1)).isoformat(),
                       "event_date": r["event_date"], "event_date_phrase": r["event_date_phrase"], "event_date_rule": r["event_date_rule"],
                       "place": r["place"], "retrieved_at_utc": r["retrieved_at_utc"], "source_snapshot_sha256": r["source_snapshot_sha256"],
                       "snapshot_file": r["snapshot_file"], "attribution": ATTRIBUTION})
        v1_types.update(d["decision_type"] for d in decisions_of(body, rules["decision_rules"]))  # v1, for the comparison only
        rows, rej, men = decisions_v2(body, rules2)
        rejected.update(x["reason"] for x in rej); mentions.update(men)
        for i, d in enumerate(rows, 1):
            decisions.append({"source_id": SOURCE_ID, "release_key": r["release_key"], "decision_index": i, **d,
                              "published_date": r["published_date_listing"], "source_snapshot_sha256": r["source_snapshot_sha256"],
                              "extraction_rule": DEC_RULE_VERSION, "owner_review": "not_reviewed", "certifiable": 0, "attribution": ATTRIBUTION})

    # 2. quantities
    quantities = []
    for c in s04_cells:
        t = tables[(c["release_key"], c["table_ref"])]
        ent = rules["row_labels"].get(c["row_label"])
        meas = measure_of(c["column_label"], t["table_role"], rules["measure_rules"])
        if ent is None:
            unmapped["row_labels"].add(c["row_label"])
        if meas is None:
            unmapped["headers"].add(c["column_label"])
        flag = c["flag"] or ("OD-018 restricted: transcription without independent check" if c["release_key"] in RESTRICTED else "")
        note = []
        if c["row_label"] == "Equatorial":
            note.append("OD-019 label printed on two lines, first line kept")
        if "​" in c["value_text"] or re.search(r"\d,\d{4}", c["value_text"]):
            note.append("OD-016 printed separators irregular")
        quantities.append({"source_id": SOURCE_ID, "release_key": c["release_key"], "table_ref": c["table_ref"], "row": c["row"],
                           "col": c["col"], "page": c["page"], "table_role": t["table_role"], "row_label": c["row_label"],
                           "entity_type": (ent or {}).get("entity_type", ""), "country_code": (ent or {}).get("country_code", ""),
                           "group_code": (ent or {}).get("group_code", ""), "column_label": c["column_label"], "measure": meas or "",
                           **period_of(c["column_label"], rules["period_rules"]["rules"]),
                           "value_text": c["value_text"], "value_numeric": clean_number(c["value_text"]), "unit": c["unit"],
                           "unit_source": c["unit_source"], "reading": c["reading"], "file_sha256": c["file_sha256"], "flag": flag,
                           "note": "; ".join(note), "certifiable": 0 if flag else 1, "attribution": ATTRIBUTION})
    corr = json.loads(CORR_FILE.read_text(encoding="utf-8"))
    applied = apply_corrections(quantities, corr["corrections"], (HERE / "DISCREPANCIES.md").read_text(encoding="utf-8"))
    return dict(rules=rules, man=man, releases=releases, tables=tables, s04_cells=s04_cells, events=events, quantities=quantities,
                decisions=decisions, texts=texts, rechecks=rechecks, unmapped=unmapped, corrections_applied=applied,
                v1_types=v1_types, rejected=rejected, mentions=mentions)


def borderline(d):
    """Why a v2 row is a doubtful case for the owner ('' if none)."""
    if d["decision_type"] in ("adjustment", "other"):
        return "direction of the adjustment not stated" if d["decision_type"] == "adjustment" else "no type rule matched"
    if d["decision_type"] == "reaffirmation" and d["quantity_text"]:
        return "reaffirmation carrying a quantity (new decision or recall?)"
    if d["effective_from_phrase"] and not d["effective_from"]:
        return "effective phrase without a year: date left empty"
    if d.get("window_cut"):
        return "clause longer than 240 characters: statement cut"
    return ""


def review_sample(decisions, n_border=4):
    """SAMPLE_SIZE rows: round-robin over the strata (year band x decision_type, sorted), each stratum in a fixed
    pseudo-random order (SHA-256 of release_key|decision_index); the last n_border rows are borderline cases, one per
    reason where possible. Deterministic."""
    h = lambda d: sha(f"{d['release_key']}|{d['decision_index']}".encode())
    strata = defaultdict(list)
    for d in sorted(decisions, key=h):
        strata[(band(d["published_date"][:4]), d["decision_type"])].append(d)
    picked, i = [], 0
    while len(picked) < SAMPLE_SIZE - n_border and any(len(v) > i for v in strata.values()):
        picked += [strata[k][i] for k in sorted(strata) if len(strata[k]) > i][: SAMPLE_SIZE - n_border - len(picked)]
        i += 1
    left = [d for d in sorted(decisions, key=h) if d not in picked and borderline(d)]
    for d in left:  # first one per reason, then any
        if len(picked) < SAMPLE_SIZE and borderline(d) not in {borderline(p) for p in picked[SAMPLE_SIZE - n_border:]}:
            picked.append(d)
    picked += [d for d in left if d not in picked][: SAMPLE_SIZE - len(picked)]
    cols = ["release_key", "decision_index", "published_date", "url", "statement", "decision_type", "quantity_text", "unit_text",
            "effective_from_phrase", "effective_from", "sample_stratum", "borderline", "owner_check"]
    rows = [{"release_key": d["release_key"], "decision_index": d["decision_index"], "published_date": d["published_date"],
             "url": d.get("url", ""), "statement": d["statement_text"], "decision_type": d["decision_type"],
             "quantity_text": d["quantity_text"], "unit_text": d["unit_text"], "effective_from_phrase": d["effective_from_phrase"],
             "effective_from": d["effective_from"], "sample_stratum": ("borderline" if j >= SAMPLE_SIZE - n_border else
             f"{band(d['published_date'][:4])} {d['decision_type']}"), "borderline": borderline(d), "owner_check": ""}
            for j, d in enumerate(picked)]
    return cols, sorted(rows, key=lambda x: (x["published_date"], x["release_key"], x["decision_index"]))


def apply_owner_review(decisions, sample):
    """OD-020 / D22 item 1: the owner's owner_check of the v2 sample decides owner_review and certifiable of the decision
    rows. Every sample row 'ok' (case and spaces ignored): sample rows -> sample_checked_ok, all other rows ->
    accepted_by_sample, certifiable = 1. A sample row marked otherwise -> checked_not_ok and nothing is accepted by
    sample (the rule needs revision first). Any empty owner_check -> review incomplete: no row changes. Returns status."""
    marks = {(s["release_key"], int(s["decision_index"])): s["owner_check"].strip().lower() for s in sample}
    if not marks or not all(marks.values()):
        return "not_reviewed" if not any(marks.values()) else "incomplete"
    all_ok = all(v == "ok" for v in marks.values())
    for d in decisions:
        m = marks.get((d["release_key"], int(d["decision_index"])))
        d["owner_review"] = ("sample_checked_ok" if m == "ok" else "checked_not_ok" if m else
                             "accepted_by_sample" if all_ok else "not_reviewed")
        d["certifiable"] = 1 if all_ok else 0
    return "accepted" if all_ok else "rejected"


def checks(b):
    ev, qt, dc = b["events"], b["quantities"], b["decisions"]
    res = []

    def add(cid, name, ok, detail):
        res.append({"id": cid, "check": name, "result": "PASS" if ok else "FAIL", "detail": detail})

    keys = {"events": Counter((r["source_id"], r["release_key"]) for r in ev),
            "quantities": Counter((r["source_id"], r["release_key"], r["table_ref"], r["row"], r["col"]) for r in qt),
            "decisions": Counter((r["source_id"], r["release_key"], r["decision_index"]) for r in dc)}
    dup = {k: sum(1 for n in c.values() if n > 1) for k, c in keys.items()}
    add("C01", "natural keys unique", not any(dup.values()), {"duplicate_keys": dup})

    s04 = b["s04_cells"]
    same = ("release_key", "table_ref", "row", "col", "row_label", "column_label", "value_text", "unit", "unit_source", "reading", "file_sha256")
    bad = [(c["release_key"], c["table_ref"], c["row"], c["col"]) for c, q in zip(s04, qt) if any(q[f] != c[f] for f in same)]
    add("C02", "every quantity row is one S04 cell (same order, label, header, value text, unit, reading, file SHA-256)",
        len(qt) == len(s04) and not bad, {"quantities": len(qt), "s04_cells": len(s04), "mismatches": bad[:5]})

    man_ok = all(b["man"][e["snapshot_file"]]["sha256"] == e["source_snapshot_sha256"] for e in ev)
    add("C03", "every event row is a manifest release page with the same SHA-256 (re-hashed on read)",
        man_ok and len(ev) == len(b["releases"]), {"events": len(ev), "s04_releases": len(b["releases"])})

    def iso(s, n):
        try:
            return len(s) == n and (date.fromisoformat(s) if n == 10 else date.fromisoformat(s + "-01")) is not None
        except ValueError:
            return False
    date_bad = [e["release_key"] for e in ev if not iso(e["published_date"], 10)
                or e["available_from_date"] != (date.fromisoformat(e["published_date"]) + timedelta(days=1)).isoformat()
                or (e["event_date"] and (not iso(e["event_date"], 10) or e["event_date"] > e["published_date"]))]
    per_bad = [(q["release_key"], q["column_label"]) for q in qt for f in ("period_start", "period_end") if q[f] and not iso(q[f], 7)]
    per_bad += [(q["release_key"], q["column_label"]) for q in qt if q["period_start"] and q["period_end"] and q["period_start"] > q["period_end"]]
    eff_bad = [q["column_label"] for q in qt if q["effective_from"] and not iso(q["effective_from"], len(q["effective_from"]))]
    eff_bad += [d["release_key"] for d in dc if d["effective_from"] and not iso(d["effective_from"], len(d["effective_from"]))]
    add("C04", "dates valid; available_from_date = published_date + 1 day (D21); event_date <= published_date; periods start <= end",
        not (date_bad or per_bad or eff_bad), {"bad_events": date_bad, "bad_periods": sorted(set(per_bad))[:5], "bad_effective": eff_bad[:5]})

    rv1 = [r["release_key"] for r, (d, ph) in b["rechecks"] if (r["event_date"], r["event_date_phrase"]) != (d, ph)]
    add("C05", "event_date only by event_date_rule_v1 (recomputed from the intro for every release)",
        not rv1 and all(e["event_date_rule"] == "event_date_rule_v1" for e in ev),
        {"event_dates": sum(1 for e in ev if e["event_date"]), "differs_from_recompute": rv1})

    rt_bad = [(q["release_key"], q["table_ref"], q["row"], q["col"], q["value_text"]) for q in qt
              if (p04.num(q["value_text"]) is None) != (q["value_numeric"] == "")
              or (q["value_numeric"] and (float(q["value_numeric"]) != p04.num(q["value_text"]) or digits(q["value_text"]) != digits(q["value_numeric"])))]
    add("C06", "value_numeric round-trips to value_text (separators, footnote marks, zero-width spaces ignored)", not rt_bad,
        {"numeric": sum(1 for q in qt if q["value_numeric"]), "non_numeric_as_printed": dict(Counter(q["value_text"] for q in qt if not q["value_numeric"])),
         "failures": rt_bad[:5]})

    unit_bad = [(q["release_key"], q["table_ref"]) for q in qt if q["unit_source"] not in ("printed", "inferred")
                or (q["unit_source"] == "inferred" and q["unit"] != "tb/d")
                or (q["unit"], q["unit_source"]) != (b["tables"][(q["release_key"], q["table_ref"])]["unit"], b["tables"][(q["release_key"], q["table_ref"])]["unit_source"])]
    add("C07", "units only printed or inferred tb/d (D20 item 4), equal to the table unit; nothing converted", not unit_bad,
        {"cells_by_unit": dict(Counter(f"{q['unit']} ({q['unit_source']})" for q in qt)), "bad": sorted(set(unit_bad))})

    # C08: the S05 arithmetic on value_numeric must give the S05 result for every table
    grids, cells_by = {}, defaultdict(list)
    for q in qt:
        cells_by[(q["release_key"], q["table_ref"])].append(q)
    for key, cs in cells_by.items():
        width = max(int(c["col"]) for c in cs) + 1
        rows = {}
        for c in sorted(cs, key=lambda c: (int(c["row"]), int(c["col"]))):
            rows.setdefault((int(c["row"]), c["row_label"]), [None] * width)[int(c["col"])] = float(c["value_numeric"]) if c["value_numeric"] else None
        grids[key] = [(l, v) for (_, l), v in sorted(rows.items())]
    by_release = {k[0]: g for k, g in grids.items()}
    specs = {(r["release_key"], r["table_ref"]): r["checks"] for r in csv.DictReader(p04.TRANSCRIPTIONS.open(encoding="utf-8"))}
    s05 = {(r["release_key"], r["table_ref"]): r for r in read("s05_table_checks.csv")}
    arith_bad = []
    for key, grid in grids.items():
        spec = specs.get(key, "")
        out = v05.declared(spec, grid, by_release) if spec else v05.arithmetic(grid)
        flagged = {c["row_label"] for c in cells_by[key] if c["flag"].startswith("OD-013")}
        cl = v05.classify(out, 3000 if b["tables"][key]["unit"] == "b/d" else 3, flagged)
        n = lambda check: sum(len(cl[(check, k)]) for k in ("ok", "rounding", "failed", "failed_flagged"))
        failed = len(cl[("total", "failed")]) + len(cl[("identity", "failed")])
        status = "no arithmetic check available" if not out else ("failed" if failed else
                 ("passed with rounding (OD-014)" if any(v for k, v in cl.items() if k[1] == "rounding") else "passed"))
        mine = {"sum_status": status, "totals_checked": str(n("total")), "identities_checked": str(n("identity")),
                "totals_rounding": "; ".join(cl[("total", "rounding")]), "identities_rounding": "; ".join(cl[("identity", "rounding")])}
        if key not in s05 or any(s05[key][f] != v for f, v in mine.items()):
            arith_bad.append(key)
    add("C08", "stated totals and identities re-run on value_numeric give the S05 result for every table (D20 item 3 tolerance)",
        not arith_bad and len(grids) == len(s05), {"tables": len(grids), "s05_tables": len(s05), "differs": arith_bad,
                                                    "sum_status": dict(Counter(s05[k]["sum_status"] for k in grids if k in s05))})

    um = b["unmapped"]
    other_h = sorted({q["column_label"] for q in qt if q["measure"] == "other"})
    add("C09", "every row label and column header mapped by normalization_rules_v1.json (or explicitly 'other'); measures in the list",
        not um["row_labels"] and not um["headers"] and {q["measure"] for q in qt} <= MEASURES,
        {"unmapped_row_labels": sorted(um["row_labels"]), "unmapped_headers": sorted(um["headers"]), "headers_measure_other": other_h,
         "measures": dict(Counter(q["measure"] for q in qt)), "entity_types": dict(Counter(q["entity_type"] for q in qt)),
         "country_codes": len({q["country_code"] for q in qt if q["country_code"]}), "groups": dict(Counter(q["group_code"] for q in qt if q["group_code"])),
         "periods_by_rule": dict(Counter(q["period_rule"] or "none" for q in qt)),
         "headers_without_period": sorted({q["column_label"] for q in qt if not q["period_rule"]})})

    flags = Counter(q["flag"] for q in qt if q["flag"])
    cert_bad = [q for q in qt if (q["certifiable"] == 1) == bool(q["flag"])]
    restricted_seen = {q["release_key"] for q in qt if q["flag"].startswith("OD-018")}
    dec_cert_bad = [(d["release_key"], d["decision_index"]) for d in dc if d["certifiable"] != (1 if d["owner_review"] in CERTIFIED_REVIEW else 0)]
    add("C10", "certifiable = 0 exactly on flagged cells (OD-013 row, the 6 OD-018 tables); a decision is certifiable exactly when the "
        "owner's v2 sample review accepts it (OD-020)",
        not cert_bad and restricted_seen == RESTRICTED and flags.get("OD-013 excluded from certification") == 3 and not dec_cert_bad,
        {"certifiable": sum(q["certifiable"] for q in qt), "restricted": sum(1 for q in qt if not q["certifiable"]), "flags": dict(flags),
         "decisions_certifiable": sum(d["certifiable"] for d in dc), "decisions_by_owner_review": dict(sorted(Counter(d["owner_review"] for d in dc).items())),
         "decisions_bad": dec_cert_bad[:5]})

    dec_bad = [(d["release_key"], d["decision_index"]) for d in dc if d["statement_text"] not in b["texts"][d["release_key"]]
               or d["quantity_text"] not in d["statement_text"] or len(d["statement_text"]) > MAX_CLAUSE
               or (d["effective_from_phrase"] and d["effective_from_phrase"] not in b["texts"][d["release_key"]])]
    add("C11", "decision statements are verbatim substrings of the release text, contain their quantity, at most one 240-character clause (D19)",
        not dec_bad, {"statements": len(dc), "releases_with_statements": len({d["release_key"] for d in dc}),
                      "by_type": dict(Counter(d["decision_type"] for d in dc)), "by_unit_text": dict(Counter(d["unit_text"].lower() for d in dc)),
                      "with_effective_from": sum(1 for d in dc if d["effective_from"]), "bad": dec_bad[:5]})

    add("C12", "corrections: only exact-key entries with an issue ID; none expected", b["corrections_applied"] == 0,
        {"applied": b["corrections_applied"]})
    add("C13", "attribution 'Source: OPEC. © OPEC' and source_id on every row", all(r["attribution"] == ATTRIBUTION and r["source_id"] == SOURCE_ID
                                                                                for r in ev + qt + dc), {"rows": len(ev) + len(qt) + len(dc)})

    yr4 = lambda s: re.findall(r"\b\d{4}\b", s)
    eff_bad = [(d["release_key"], d["decision_index"]) for d in dc if (d["effective_from"] and d["effective_from"][:4] not in yr4(d["effective_from_phrase"]))
               or (d["effective_from_phrase"] and not d["effective_from"] and yr4(d["effective_from_phrase"]))]
    idx_bad = [k for k, n in Counter(d["release_key"] for d in dc).items()
               if sorted(d["decision_index"] for d in dc if d["release_key"] == k) != list(range(1, n + 1))]
    men = b["mentions"]
    add("C14", "decisions by normalization_rules_v2: types in the v2 vocabulary; decision_index 1..n per release; effective_from only when the "
        "phrase prints its year (OD-021); every per-day quantity of the texts is either a decision quantity or counted by reason",
        {d["decision_type"] for d in dc} <= DEC_TYPES and all(d["extraction_rule"] == DEC_RULE_VERSION for d in dc) and not eff_bad and not idx_bad
        and men["decision_quantity"] == sum(1 for d in dc if d["quantity_text"]),
        {"by_type": dict(sorted(Counter(d["decision_type"] for d in dc).items())), "with_quantity": sum(1 for d in dc if d["quantity_text"]),
         "without_quantity": sum(1 for d in dc if not d["quantity_text"]), "with_effective_phrase": sum(1 for d in dc if d["effective_from_phrase"]),
         "with_effective_from": sum(1 for d in dc if d["effective_from"]), "bad_effective": eff_bad[:5], "bad_index": idx_bad[:5]})

    sm, keyed = b["sample"], {(d["release_key"], d["decision_index"]): d for d in dc}
    same_as = lambda s, d: (s["statement"], s["decision_type"], s["quantity_text"], s["unit_text"], s["effective_from_phrase"], s["effective_from"]) == (
        d["statement_text"], d["decision_type"], d["quantity_text"], d["unit_text"], d["effective_from_phrase"], d["effective_from"])
    sm_bad = [(s["release_key"], s["decision_index"]) for s in sm if (s["release_key"], int(s["decision_index"])) not in keyed
              or not same_as(s, keyed[(s["release_key"], int(s["decision_index"]))])]
    v1_sha = sha((PROC / SAMPLE_V1).read_bytes()) if (PROC / SAMPLE_V1).exists() else ""
    v2_sha = sha((PROC / SAMPLE_V2).read_bytes()) if (PROC / SAMPLE_V2).exists() else ""
    filled = any(s["owner_check"] for s in sm)
    add("C15", "v2 review sample: 30 rows equal to their decision rows (statement, type, quantity, unit, effective phrase and date); once "
        "owner_check is filled in, the file is the reviewed one (SHA-256 pinned); v1 sample unchanged (history)",
        len(sm) == SAMPLE_SIZE and not sm_bad and v1_sha == V1_SAMPLE_SHA256 and (not filled or v2_sha == V2_REVIEWED_SHA256),
        {"rows": len(sm), "by_stratum": dict(sorted(Counter(s["sample_stratum"] for s in sm).items())), "not_in_decisions": sm_bad,
         "owner_check": dict(sorted(Counter(s["owner_check"] for s in sm).items())), "owner_review_status": b["owner_review_status"],
         "v2_sample_sha256": v2_sha, "v1_sample_sha256": v1_sha})
    return res


def coverage(b):
    ev, qt, dc = b["events"], b["quantities"], b["decisions"]
    yr = {e["release_key"]: e["published_date"][:4] for e in ev}
    se = {e["release_key"]: e["series"] for e in ev}
    return {"events_by_year": dict(sorted(Counter(yr.values()).items())), "events_by_series": dict(sorted(Counter(se.values()).items())),
            "events_with_event_date": sum(1 for e in ev if e["event_date"]), "events_by_meeting_body": dict(Counter(e["meeting_body"] for e in ev)),
            "quantities_by_year": dict(sorted(Counter(yr[q["release_key"]] for q in qt).items())),
            "quantities_by_reading": dict(Counter(q["reading"] for q in qt)),
            "quantity_tables": len({(q["release_key"], q["table_ref"]) for q in qt}),
            "decisions_by_year": dict(sorted(Counter(yr[d["release_key"]] for d in dc).items())),
            "decisions_by_series": dict(sorted(Counter(se[d["release_key"]] for d in dc).items())),
            "certifiable_quantities": sum(q["certifiable"] for q in qt), "restricted_quantities": sum(1 for q in qt if not q["certifiable"]),
            "restricted_by_flag": dict(Counter(q["flag"] for q in qt if q["flag"])),
            "decisions_certifiable": sum(d["certifiable"] for d in dc), "decisions_pending_owner_review": sum(1 for d in dc if not d["certifiable"])}


def run():
    sys.stdout.reconfigure(encoding="utf-8")
    b = build()
    url = {e["release_key"]: e["url"] for e in b["events"]}
    scols, sample = review_sample([dict(d, url=url[d["release_key"]]) for d in b["decisions"]])
    sp = PROC / SAMPLE_V2
    kept = sp.exists() and any(r["owner_check"] for r in csv.DictReader(sp.open(encoding="utf-8")))
    b["sample"] = list(csv.DictReader(sp.open(encoding="utf-8"))) if kept else sample  # never overwrite the owner's review
    b["owner_review_status"] = apply_owner_review(b["decisions"], b["sample"])
    res = checks(b)
    ok = all(r["result"] == "PASS" for r in res)
    outs = {"s06_market_events.csv": to_csv(EVENT_COLS, b["events"]), "s06_market_event_quantities.csv": to_csv(QTY_COLS, b["quantities"]),
            "s06_market_event_decisions.csv": to_csv(DEC_COLS, [{k: d[k] for k in DEC_COLS} for d in b["decisions"]])}
    if not kept:
        outs[SAMPLE_V2] = to_csv(scols, sample)
    dc, yr = b["decisions"], lambda d: d["published_date"][:4]
    inputs = ["s04_releases.csv", "s04_tables.csv", "s04_table_cells.csv", "s05_table_checks.csv"]
    rep = {"dataset": "opec-decisions", "source_id": SOURCE_ID, "stage": "S06", "rules": {"releases_and_tables": RULE_VERSION, "decisions": DEC_RULE_VERSION},
           "decisions": {"D19": "no full text; statement_text at most one clause", "D20": "units, rounding, event_date_rule_v1, OD-013",
                         "D21": "available_from_date = published_date + 1 day (Europe/Rome)",
                         "D22": "item 1 (OD-020): decision extraction revised (normalization_rules_v2), new owner review sample; decisions "
                                "certifiable only when the owner's review of the v2 sample accepts them (all 30 'OK' on 2026-12-05)"},
           "RESULT": "PASS" if ok else "FAIL", "checks": res, "coverage": coverage(b),
           "decisions_v2": {
               "rows": len(dc), "releases": len({d["release_key"] for d in dc}),
               "by_type": dict(sorted(Counter(d["decision_type"] for d in dc).items())),
               "by_year": dict(sorted(Counter(yr(d) for d in dc).items())),
               "by_year_band_and_type": {bd: dict(sorted(Counter(d["decision_type"] for d in dc if band(yr(d)) == bd).items()))
                                         for bd in sorted({band(yr(d)) for d in dc})},
               "excluded_candidate_clauses_by_reason": dict(sorted(b["rejected"].items(), key=lambda kv: (-kv[1], kv[0]))),
               "quantity_mentions_by_outcome": dict(sorted(b["mentions"].items(), key=lambda kv: (-kv[1], kv[0]))),
               "quantity_mentions_total": sum(b["mentions"].values()),
               "borderline_rows": dict(sorted(Counter(borderline(d) for d in dc if borderline(d)).items())),
               "v1_for_comparison": {"rule": RULE_VERSION, "rows": sum(b["v1_types"].values()), "by_type": dict(sorted(b["v1_types"].items())),
                                     "unit": "one row per quantity mention (v1); one row per decision clause (v2)"},
               "certifiable": sum(d["certifiable"] for d in dc), "owner_review": dict(Counter(d["owner_review"] for d in dc))},
           "input_sha256": {n: sha((PROC / n).read_bytes()) for n in inputs} | {
               p.name: sha(p.read_bytes()) for p in (RULES_FILE, RULES2_FILE, CORR_FILE, p04.TRANSCRIPTIONS)},
           "outputs": {n: {"rows": data.count(b"\n") - 1, "sha256": sha(data)} for n, data in outs.items()},
           "review_sample": {SAMPLE_V2: (f"kept (owner_check filled in, sha256 {sha(sp.read_bytes())}), owner review {b['owner_review_status']}"
                                         if kept else f"written, {len(sample)} rows, owner_check empty"),
                             SAMPLE_V1: f"v1 sample kept unchanged as history, sha256 {V1_SAMPLE_SHA256}, not reviewed"},
           "attribution": ATTRIBUTION}
    if ok:
        for n, data in outs.items():
            (PROC / n).write_bytes(data)
    (PROC / "s06_quality_report.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"RESULT": rep["RESULT"], "outputs": rep["outputs"], "failed": [r["id"] for r in res if r["result"] != "PASS"]}, indent=1))
    return 0 if ok else 1


def selftest():
    sys.stdout.reconfigure(encoding="utf-8")
    rules = json.loads(RULES_FILE.read_text(encoding="utf-8"))
    pr, mr, dr = rules["period_rules"]["rules"], rules["measure_rules"], rules["decision_rules"]
    # numbers: separators, footnotes, dash signs, zero-width spaces; no rounding
    for v, n in (("1,055", "1055"), ("–48", "-48"), ("‐" + "32", "-32"), ("1,007 (2)", "1007"), ("3,519 (1)(2)", "3519"),
                 ("23,000, ​ 000", "23000000"), ("2,4500", "24500"), ("-", ""), ("na.", ""), ("7.05", "7.05")):
        assert clean_number(v) == n, (v, clean_number(v))
    assert digits("1,007 (1)") == "1007"
    # periods, effective dates (only when stated)
    P = lambda h: {k: v for k, v in period_of(h, pr).items() if v}
    assert P("Decrease (b/d) as per Doha Agreement (Effective 1 Nov. 06)") == {"period_label": "Effective 1 Nov. 06", "effective_from": "2006-11-01", "period_rule": "effective_day"}
    assert P("Additional decrease (b/d)as per Abuja Agreement (Effective 1st Feb. 07)")["effective_from"] == "2007-02-01"
    assert P("Production level effective January 2017")["effective_from"] == "2017-01"
    assert P("Reference Production up to end of April 2022") == {"period_label": "up to end of April 2022", "period_end": "2022-04", "period_rule": "up_to_end_of"}
    assert P("Cumulative over-production Jan. 2024 to March 2024 (tb/d)")[("period_start")] == "2024-01" and P("Cumulative overproduction Jan. 2024 thru July 2024 (tb/d)")["period_end"] == "2024-07"
    assert (P("Required Production Levels for 2025 and 2026")["period_start"], P("Required Production Levels for 2025 and 2026")["period_end"]) == ("2025-01", "2026-12")
    assert (P("Required Production Level for 2025")["period_start"], P("Required Production Level for 2025")["period_end"]) == ("2025-01", "2025-12")
    assert (P("2024 Jun-Sep")["period_start"], P("2024 Jun-Sep")["period_end"]) == ("2024-06", "2024-09")
    assert P("2026 Sep - Dec")["period_end"] == "2026-12" and P("2025 Sept")["period_start"] == P("2025 Sept")["period_end"] == "2025-09"
    assert P("Compensation Plan Jul-24")["period_start"] == "2024-07" and P("Mar-25")["period_end"] == "2025-03"
    assert P("Nov 2021 Required Production")["period_start"] == "2021-11" and P("Required Production (kbd) Dec 2025")["period_start"] == "2025-12"
    assert P("October 2025 Production Increments (kbd)")["period_start"] == "2025-10"
    for h in ("Jan 7.2 Adjustment", "Compensation Plan *April", "Required Production Level as per 37th ONOMM (1)", "Total", "Production(tb/d)"):
        assert P(h) == {}, (h, P(h))
    # measures
    M = lambda h, role="production": measure_of(h, role, mr)
    assert M("Current quota (b/d)") == M("Proposed quota distribution* (b/d)") == "quota" and M("Increase (b/d)") == "increase"
    assert M("Old production") == M("Production(tb/d)") == M("Voluntary Production Level") == "production_level"
    assert M("Total decrease (b/d)") == "decrease" and M("Adjustment") == M("Jan 7.2 Adjustment") == "adjustment"
    assert M("Reference Production level") == M("Ref Production") == "reference_production" and M("Voluntary Adjustment") == "voluntary_adjustment"
    assert M("Jan 7.2 Req. Production") == M("Required Production Level as per 37th ONOMM") == M("August 2022 Required") == "required_production"
    assert M("Production Increments (kbd) Dec 2025") == "increase" and M("Compensation Plan Aug.") == "compensation"
    assert M("Cumulative over-production Jan. 2024 to March 2024 (tb/d)") == "other"
    assert M("Mar-25", "compensation_schedule") == M("Total", "compensation_schedule") == "compensation" and M("2024 Oct", "production_schedule") == "production_level"
    assert M("Total", "production_levels") is None  # no keyword, no role default: the run fails (C09)
    assert all(r["measure"] in MEASURES for r in mr["rules"]) and set(mr["role_default"].values()) <= MEASURES
    # row labels: exact as printed
    assert rules["row_labels"]["Mexico*"]["country_code"] == "MEX" and rules["row_labels"]["Non‐OPEC 10"]["group_code"] == "NON_OPEC_10"
    assert "country_code" not in rules["row_labels"]["Total"] and "Saudi" not in rules["row_labels"]
    # decisions
    t = ("Moreover, while world oil demand is estimated to increase by 1.3 mb/d in 2007, the Conference observed this. "
         "In view of the above, the Conference decided to reduce OPEC production by a further 500,000 b/d, with effect from 1 February 2007, in order to balance supply. "
         "Extend the voluntary cuts of 1.65 million barrels per day until the end of 2026. "
         "The countries will compensate 206 thousand barrels per day starting from January 2026.")
    d = decisions_of(t, dr)
    assert [x["decision_type"] for x in d] == ["other", "cut", "extension", "compensation"], d
    assert (d[1]["quantity_text"], d[1]["unit_text"], d[1]["quantity_value"]) == ("500,000 b/d", "b/d", "500000")
    assert (d[1]["effective_from_phrase"], d[1]["effective_from"]) == ("with effect from 1 February 2007", "2007-02-01")
    assert d[1]["statement_text"] == "the Conference decided to reduce OPEC production by a further 500,000 b/d"
    assert (d[2]["unit_text"], d[2]["quantity_value"], d[2]["effective_from"]) == ("million barrels per day", "1.65", "")
    assert d[3]["effective_from"] == "2026-01" and all(x["statement_text"] in t for x in d)
    long = "The group agreed " + "x" * 300 + " to raise output by 2 mb/d " + "y" * 300 + "."
    (x,) = decisions_of(long, dr)
    assert len(x["statement_text"]) <= MAX_CLAUSE and "2 mb/d" in x["statement_text"] and x["statement_text"] in long
    assert decisions_of("Adjust downward the overall production by 2 mb/d from the August 2022 required production levels, starting November 2022.", dr)[0]["effective_from"] == "2022-11"
    # corrections: exact key, issue ID and original value required
    rows = [{"file_sha256": "a", "release_key": "r", "table_ref": "t", "row": "0", "col": "1", "value_numeric": "5"}]
    c = {"issue_id": "OD-999", "file_sha256": "a", "release_key": "r", "table_ref": "t", "row": 0, "col": 1, "field": "value_numeric", "original": "5", "replacement": "6"}
    assert apply_corrections(rows, [c], "| OD-999 |") == 1 and rows[0]["value_numeric"] == "6"
    for reg, cc in (("", c), ("OD-999", dict(c, original="7"))):
        try:
            apply_corrections(rows, [cc], reg); raise AssertionError("bad correction accepted")
        except ValueError:
            pass
    # decisions v2 (D22 item 1): decision verb + production object; outlooks, recalls, meeting dates excluded
    r2 = json.loads(RULES2_FILE.read_text(encoding="utf-8"))["decision_rules"]
    t2 = ("Moreover, while world oil demand is estimated to increase by 1.3 mb/d in 2007, the Conference observed this. "
          "In view of the above, the Conference decided to reduce OPEC production by a further 500,000 b/d, with effect from 1 February 2007, in order to balance supply. "
          "Recalling that OPEC Member Countries met on 30th November 2016 and decided to undertake a production adjustment of 1.2 million barrels a day (mb/d). "
          "In view of healthy market fundamentals, and in accordance with the decision agreed upon on 5 December 2024 to start a gradual and flexible return of the "
          "2.2 million barrels per day voluntary adjustments starting from 1 April 2025, the eight participating countries will implement a production adjustment "
          "of 411 thousand barrels per day in June 2025 from May 2025 required production level. "
          "The eight countries will meet on 1 June 2025 to decide on July production levels. "
          "The countries reaffirmed their decision on 2 November 2025 to pause production increments in February and March 2026 due to seasonality. "
          "The Conference decided to extend the voluntary production adjustments until 31 December 2023. "
          "Adjust upward the monthly overall production by 0.4 mb/d for the month of November. "
          "The Conference decided to raise the OPEC-10 ceiling from 23 mb/d to 24.5 mb/d, with effect from February 1, 2003, in order to ensure supplies.")
    d2, rej2, men2 = decisions_v2(t2, r2)
    assert [x["decision_type"] for x in d2] == ["decrease", "increase", "reaffirmation", "extension", "increase", "increase"], d2
    assert d2[0]["statement_text"] == "the Conference decided to reduce OPEC production by a further 500,000 b/d"
    assert (d2[0]["quantity_value"], d2[0]["effective_from_phrase"], d2[0]["effective_from"]) == ("500000", "with effect from 1 February 2007", "2007-02-01")
    assert (d2[1]["quantity_text"], d2[1]["effective_from_phrase"], d2[1]["effective_from"]) == ("411 thousand barrels per day", "in June 2025", "2025-06")
    assert d2[2]["quantity_text"] == d2[2]["effective_from"] == d2[3]["quantity_text"] == d2[3]["effective_from_phrase"] == ""
    assert (d2[4]["effective_from_phrase"], d2[4]["effective_from"]) == ("for the month of November", "")  # no year printed: no date
    assert (d2[5]["quantity_text"], d2[5]["effective_from"]) == ("24.5 mb/d", "2003-02-01")
    assert sorted(x["reason"] for x in rej2) == ["history_recap", "history_recap", "meeting_schedule"], rej2
    assert Counter(men2) == {"decision_quantity": 4, "history_recap": 2, "market_outlook": 1, "other_quantity_in_kept_statement": 1}, Counter(men2)
    assert all(x["statement_text"] in t2 and len(x["statement_text"]) <= MAX_CLAUSE for x in d2)
    assert decisions_v2("Adjust downward the overall production by 2 mb/d from the August 2022 required production levels, starting November 2022.", r2)[0][0]["effective_from"] == "2022-11"
    assert decisions_v2("The Conference decided to adjust OPEC production by 0.8 mb/d from October 2018 levels.", r2)[0][0]["effective_from_phrase"] == ""
    (x,), _, _ = decisions_v2("The group agreed " + "x " * 150 + "to raise output by 2 mb/d " + "y " * 150 + ".", r2)
    assert len(x["statement_text"]) <= MAX_CLAUSE and x["statement_text"].endswith("2 mb/d") and x["window_cut"]
    # v2 review sample: 30 rows, strata round-robin + 4 borderline, owner_check empty, deterministic
    fake = [{"published_date": f"{2002 + i % 25}-01-01", "release_key": str(i), "decision_index": 1, "statement_text": f"s{i}",
             "decision_type": sorted(DEC_TYPES)[i % 8], "quantity_text": "1 mb/d" if i % 3 else "", "unit_text": "", "effective_from_phrase": "",
             "effective_from": ""} for i in range(120)]
    cols, s = review_sample(fake)
    assert len(s) == 30 and all(r["owner_check"] == "" for r in s) and review_sample(fake)[1] == s
    assert sum(r["sample_stratum"] == "borderline" for r in s) == 4 and all(r["borderline"] for r in s if r["sample_stratum"] == "borderline")
    assert len({r["sample_stratum"] for r in s}) == 27  # 26 distinct strata + 'borderline'
    # owner review of the v2 sample (OD-020): all ok -> all certifiable; one not ok -> nothing accepted; empty -> unchanged
    mk = lambda: [{"release_key": "a", "decision_index": 1, "owner_review": "not_reviewed", "certifiable": 0},
                  {"release_key": "b", "decision_index": 2, "owner_review": "not_reviewed", "certifiable": 0}]
    ds = mk()
    assert apply_owner_review(ds, [{"release_key": "a", "decision_index": "1", "owner_check": " OK "}]) == "accepted"
    assert [(x["owner_review"], x["certifiable"]) for x in ds] == [("sample_checked_ok", 1), ("accepted_by_sample", 1)]
    ds = mk()
    assert apply_owner_review(ds, [{"release_key": "a", "decision_index": "1", "owner_check": "wrong type: level"}]) == "rejected"
    assert [(x["owner_review"], x["certifiable"]) for x in ds] == [("checked_not_ok", 0), ("not_reviewed", 0)]
    for marks, status in (([""], "not_reviewed"), (["ok", ""], "incomplete")):
        ds = mk()
        assert apply_owner_review(ds, [{"release_key": k, "decision_index": i, "owner_check": m}
                                       for (k, i), m in zip((("a", "1"), ("b", "2")), marks)]) == status and ds == mk()
    print("SELFTEST PASS")
    return 0


if __name__ == "__main__":
    sys.exit({"run": run, "selftest": selftest}[sys.argv[1]]())
