"""P05: additive normalization for the eu-co2-standards post-S09 recovery (stdlib only; no network, no SQL).

Run: python -I gap-recovery/build_gap_recovery.py      (writes gap-recovery/processed/*, corrections.json, loader)
Companion source POLICIES_AND_INCENTIVES__EU_CO2_STANDARDS_GAP_RECOVERY: the certified v1 loader and S08 script assert
exact row counts for their own source ID. v1 files are only read. Every value is a literal cut of a hashed text.
"""
import csv, hashlib, html, io, json, re, sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import normalize_eu_co2_standards as v1  # noqa: E402  (v1 raw index, text extraction, event builder, SQL helpers)

RAW, OUT = HERE / "raw", HERE / "processed"
SQL_PATH = HERE / "load_gap_recovery_sqlserver.sql"
SOURCE_ID = "POLICIES_AND_INCENTIVES__EU_CO2_STANDARDS_GAP_RECOVERY"
SLUG = "eu-co2-standards-gap-recovery"
OFFICIAL_URL = "https://eur-lex.europa.eu/eli/dec_impl/2023/1623/oj"
UPPER = date(2026, 12, 3)  # acquisition date: no later date may appear


def load_manifests():
    files = {}
    for path in sorted(RAW.glob("SNAPSHOT_MANIFEST_GR_*.csv")):
        for row in csv.DictReader(path.open(encoding="utf-8", newline="")):
            if row["status"] != "ok":
                continue  # failed requests stay in the manifest as evidence; they hold no file
            if hashlib.sha256((RAW / row["snapshot_file"]).read_bytes()).hexdigest() != row["sha256"]:
                raise ValueError("raw file changed: " + row["snapshot_file"])
            name = Path(row["snapshot_file"]).name
            if name in files and files[name]["sha256"] != row["sha256"]:
                raise ValueError("two different snapshots named " + name)
            if name in files:
                continue  # identical bytes re-fetched in a later snapshot (300 lists): the first copy is used
            files[name] = row
    return files


FILES = load_manifests()
_TEXT = {}


def text(name):
    if name not in _TEXT:
        body = (RAW / FILES[name]["snapshot_file"]).read_bytes().decode("utf-8")
        body = re.sub(r"<(script|style|head)\b.*?</\1>|<!--.*?-->", " ", body, flags=re.S)
        _TEXT[name] = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", body))).strip()
    return _TEXT[name]


def sparql(name):
    return list(csv.DictReader((RAW / FILES[f"eu_sparql_{name}.csv"]["snapshot_file"]).open(encoding="utf-8", newline="")))


def cut(body, enact, anchor, end):
    start = body.find(enact)
    i = body.find(anchor, start)
    if start < 0 or i < 0:
        raise ValueError("anchor not found: " + anchor)
    j = body.find(end, i + len(anchor))
    if j < 0 or j - i > 2000:
        raise ValueError("end not found or quote too long: " + end)
    return body[i:j + len(end)]


def number(printed):
    """'3,5 cars in 2012' -> 3.5, '25 000' -> 25000, '93,6 g CO 2 /km' -> 93.6, '140 g/km CO2' -> 140."""
    m = re.match(r"(\d{1,3}(?: \d{3})*(?:,\d+)?)(?!\d)", printed)
    return v1.num(float(m[1].replace(" ", "").replace(",", ".")))


# ---------------------------------------------------------------- events
META = {}
for r in sparql("dates") + sparql("oj"):
    META.setdefault((r["celex"], r["k"]), set()).add(r["v"])
LEGACY = re.compile(r"\| (\d{5}[A-Z]\d{4}) (?:\d{4}/\d+/EC: )?(.*?) Official Journal L (\d+) , (\d\d)/(\d\d)/(\d{4})")
EN_TITLE_DATE = re.compile(r" of (\d{1,2}) (%s) (\d{4})" % "|".join(v1.EN_MONTHS))
COPIED_V1 = ["32009R0443", "32011R0510", "32014R0333", "32019R0631"]  # setting acts of the super-credit rows


def signed(title):
    d, mo, y = EN_TITLE_DATE.search(title).groups()
    return date(int(y), v1.EN_MONTHS.index(mo) + 1, int(d)).isoformat()


def event(code, kind, title, url, doc, announced, enacted, gazette, sha, date_sha):
    return dict(zip(v1.EVENT_FIELDS, [SOURCE_ID, sha, code, kind, title, url, doc, announced, enacted, "", gazette,
                                      gazette, "OFFICIAL_JOURNAL" if gazette else "", date_sha, ""]))


def events():
    out = []
    v1_events = {e["event_code"]: e for e in v1.eu_events()}
    for c in COPIED_V1:  # same act, same raw file and dates as v1; only the source differs (FK of the targets)
        out.append({**v1_events[f"CELEX_{c}"], "source_id": SOURCE_ID})
    kinds = {"H": "eu_commission_recommendation", "D": "eu_decision"}
    for c in ["31999H0125", "32000H0303", "32000H0304", "32000D1753"]:  # legacy EUR-Lex HTML: title + OJ reference line
        m = LEGACY.search(text(f"eu_{c}.html")[:1200])
        if not m or m[1] != c:
            raise ValueError(c + ": legacy header not recognised")
        title, gazette = m[2].strip(), f"{m[6]}-{m[5]}-{m[4]}"
        if META[(c, "document")] != {signed(title)} or META[(c, "oj_publication")] != {gazette}:
            raise ValueError(c + ": title or OJ date differs from Cellar")
        # no entry-into-force provision in the text: effective_date stays NULL (Cellar dates are metadata only)
        out.append(event(f"CELEX_{c}", kinds[c[5]], title, v1.CELLAR + c, signed(title), "", signed(title), gazette,
                         FILES[f"eu_{c}.html"]["sha256"], FILES["eu_sparql_oj.csv"]["sha256"]))
    t = text("eu_32023D1623.xhtml")
    title = re.search(r"(COMMISSION IMPLEMENTING DECISION \(EU\) 2023/1623 .*?) \(notified under document", t[:1500])[1]
    gazette = v1.dmy(re.match(r"(\d{1,2}\.\d{1,2}\.\d{4}) EN Official Journal", t)[1])
    if META[("32023D1623", "document")] != {signed(title)} or META[("32023D1623", "oj_publication")] != {gazette}:
        raise ValueError("2023/1623: title or OJ date differs from Cellar")
    out.append(event("CELEX_32023D1623", "eu_implementing_decision", title, v1.CELLAR + "32023D1623", signed(title), "",
                     signed(title), gazette, FILES["eu_32023D1623.xhtml"]["sha256"], FILES["eu_sparql_oj.csv"]["sha256"]))
    # pending proposal: announcement only; not enacted, not published in the OJ, public date not evidenced (EUC-013)
    t = text("eu_52025PC0995_DOC_1.html")
    printed = proposal_date(t)
    if META[("52025PC0995", "document")] != {printed}:
        raise ValueError("COM(2025) 995: printed date differs from Cellar")
    title = re.search(r"(Proposal for a REGULATION OF THE EUROPEAN PARLIAMENT AND OF THE COUNCIL .*?) \(Text with EEA", t[:800])[1]
    out.append(event("COM_2025_0995", "eu_commission_proposal", "COM(2025) 995 final " + title, v1.CELLAR + "52025PC0995",
                     printed, printed, "", "", FILES["eu_52025PC0995_DOC_1.html"]["sha256"],
                     FILES["eu_52025PC0995_DOC_1.html"]["sha256"]))
    out[-1]["public_known_date"] = ""
    return out


def proposal_date(t):
    m = re.search(r"(?:Brussels|Strasbourg),\s*(\d{1,2}\.\d{1,2}\.\d{4})", t[:600])
    return v1.dmy(m[1]) if m else ""


# ---------------------------------------------------------------- targets
G = v1.G
MULT = "vehicles counted per new vehicle with specific emissions below 50 g CO2/km"
CAP_G = "g CO2/km per manufacturer over the period"
CAP_N = "light commercial vehicles per manufacturer"
REC = "Recommendation addressed to the {} (not binding); no entry-into-force provision, wording dated by OJ publication."
DEC = ("Commission implementing decision addressed to manufacturers; no entry-into-force provision, wording dated by OJ "
       "publication. Calculated under Annex I, Part {}, points 6.1.1 and 6.1.2, of Regulation (EU) 2019/631 as applicable "
       "on 3 August 2023 (2030 value after Regulation (EU) 2023/851).")
SC = "Super-credit: each vehicle below 50 g CO2/km counted as this many vehicles in the year stated."
# (source text, enacting formula, setting event, act holding the provision, provision, anchor, end,
#  [(category, metric, printed, unit, from, to)], note, quality flag)
TARGETS = [
    *[(f"eu_{c}.html", "HEREBY RECOMMENDS", c, c, "Art. 1(1)",
       f"1. The members of the {assoc}", f"by {y}.", [("M1", "RECOMMENDED_COLLECTIVE_TARGET", "140 g/km CO2", G, y, None)],
       REC.format(name), "OJ_TEXT_AS_ADOPTED_NON_BINDING")
      for c, assoc, name, y in [("31999H0125", "European Automobile Manufacturers Association (ACEA)", "ACEA", 2008),
                                ("32000H0303", "Korea Automobile Manufacturers Association (KAMA)", "KAMA", 2009),
                                ("32000H0304", "Japan Automobile Manufacturers Association (JAMA)", "JAMA", 2009)]],
    ("eu_32023D1623.xhtml", "HAS ADOPTED THIS DECISION", "32023D1623", "32023D1623", "Annex II, Part A, point 1",
     "1. The 2025 and 2030 EU fleet-wide targets referred to in Article 1(4), point (a)", "2030 49,5 g CO 2 /km",
     [("M1", "FLEET_WIDE_TARGET", "93,6 g CO 2 /km", G, 2025, None), ("M1", "FLEET_WIDE_TARGET", "49,5 g CO 2 /km", G, 2030, None)],
     DEC.format("A"), "OJ_TEXT_AS_ADOPTED"),
    ("eu_32023D1623.xhtml", "HAS ADOPTED THIS DECISION", "32023D1623", "32023D1623", "Annex II, Part B, point 1",
     "1. The 2025 and 2030 EU fleet-wide targets referred to in Article 1(4), point (b)", "2030 90,6 gCO 2 /km",
     [("N1", "FLEET_WIDE_TARGET", "153,9 gCO 2 /km", G, 2025, None), ("N1", "FLEET_WIDE_TARGET", "90,6 gCO 2 /km", G, 2030, None)],
     DEC.format("B"), "OJ_TEXT_AS_ADOPTED"),
    ("v1:eu_32009R0443", v1.ENACT, "32009R0443", "32009R0443", "Art. 5", "Article 5 Super-credits In calculating",
     "1 car from 2016.",
     [("M1", "SUPER_CREDIT_MULTIPLIER", p, MULT, y, y1) for p, y, y1 in
      [("3,5 cars in 2012", 2012, 2012), ("3,5 cars in 2013", 2013, 2013), ("2,5 cars in 2014", 2014, 2014),
       ("1,5 cars in 2015", 2015, 2015), ("1 car from 2016", 2016, None)]], SC, "OJ_TEXT_AS_ADOPTED"),
    ("v1:eu_32011R0510", v1.ENACT, "32011R0510", "32011R0510", "Art. 5", "Article 5 Super-credits In calculating",
     "per manufacturer.",
     [("N1", "SUPER_CREDIT_MULTIPLIER", p, MULT, y, y1) for p, y, y1 in
      [("3,5 light commercial vehicles in 2014", 2014, 2014), ("3,5 light commercial vehicles in 2015", 2015, 2015),
       ("2,5 light commercial vehicles in 2016", 2016, 2016), ("1,5 light commercial vehicles in 2017", 2017, 2017),
       ("1 light commercial vehicle from 2018", 2018, None)]]
     + [("N1", "SUPER_CREDIT_VEHICLE_CAP", "25 000 light commercial vehicles", CAP_N, None, None)],
     SC + " The cap applies for the duration of the super-credits scheme.", "OJ_TEXT_AS_ADOPTED"),
    ("v1:eu_32014R0333", v1.ENACT, "32014R0333", "32009R0443", "Art. 5a", "Article 5a Super-credits for 95 g CO 2 /km target",
     "for each manufacturer.",
     [("M1", "SUPER_CREDIT_MULTIPLIER", p, MULT, y, y1) for p, y, y1 in
      [("2 passenger cars in 2020", 2020, 2020), ("1,67 passenger cars in 2021", 2021, 2021),
       ("1,33 passenger cars in 2022", 2022, 2022), ("1 passenger car from 2023", 2023, None)]]
     + [("M1", "SUPER_CREDIT_CAP", "7,5 g CO 2 /km", CAP_G, 2020, 2022)],
     SC + " Article inserted into Regulation (EC) No 443/2009 by Art. 1(5) of Regulation (EU) No 333/2014.", "OJ_TEXT_AS_ADOPTED"),
    ("v1:eu_32019R0631", v1.ENACT, "32019R0631", "32019R0631", "Art. 5", "Article 5 Super-credits In calculating",
     "Implementing Regulation (EU) 2017/1153.",
     [("M1", "SUPER_CREDIT_MULTIPLIER", p, MULT, y, y1) for p, y, y1 in
      [("2 passenger cars in 2020", 2020, 2020), ("1,67 passenger cars in 2021", 2021, 2021),
       ("1,33 passenger cars in 2022", 2022, 2022), ("1 passenger car from 2023", 2023, None)]]
     + [("M1", "SUPER_CREDIT_CAP", "7,5 g CO 2 /km", CAP_G, 2020, 2022)], SC, "OJ_TEXT_AS_ADOPTED"),
]


def source_text(ref):
    if ref.startswith("v1:"):
        stem = ref[3:]
        return v1.text(stem), v1.sha(stem)
    return text(ref), FILES[ref]["sha256"]


def targets(evs):
    by = {e["event_code"]: e for e in evs}
    end_of_validity = {r["celex"]: r["v"] for r in v1.sparql("dates") if r["k"] == "end_of_validity" and r["v"] != "9999-12-31"}
    repealer = {r["celex"]: r["v"] for r in v1.sparql("repeals") if r["k"] == "repealed_by"}
    out = []
    for ref, enact, setter, act, prov, anchor, end, values, note, flag in TARGETS:
        body, sha = source_text(ref)
        quote = cut(body, enact, anchor, end)
        ev = by[f"CELEX_{setter}"]
        valid_from = ev["effective_date"] or ev["gazette_publication_date"]
        valid_to = end_of_validity.get(act, "") if act in v1.BASE else ""
        ended = by.get(f"CELEX_{repealer.get(act, '')}", {}).get("public_known_date", "") if valid_to else ""
        if valid_to and not ended:
            ended = {e["event_code"]: e for e in v1.eu_events()}[f"CELEX_{repealer[act]}"]["public_known_date"]
        for cat, metric, printed, unit, y0, y1 in values:
            if printed not in quote:
                raise ValueError(f"{setter} {prov}: {printed} not in quote")
            for y in (y0, y1):
                if y and str(y) not in quote:
                    raise ValueError(f"{setter} {prov}: year {y} not in quote")
            period = f"Y{y0}" if y0 else "NONE"
            key = "|".join([SOURCE_ID, f"CELEX_{act}", prov, cat, metric, period, ev["event_code"]])
            out.append(dict(zip(v1.TARGET_FIELDS, [
                SOURCE_ID, sha, "FCT_" + hashlib.sha256(key.encode()).hexdigest()[:20], f"CELEX_{act}", ev["event_code"],
                ev["source_snapshot_sha256"], prov, cat, metric, number(printed), unit, printed, period, y0 or "", y1 or "",
                valid_from, valid_to, ended, ev["public_known_date"], quote, note, flag])))
    return out


# ---------------------------------------------------------------- announced_date resolutions (EUC-001), not applied
PROPOSAL_FILES = {"52007PC0856": "eu_52007PC0856.html", "52009PC0593": "eu_52009PC0593.html",
                  "52012PC0393": "eu_52012PC0393.html", "52012PC0394": "eu_52012PC0394.html",
                  "52017PC0676": "eu_52017PC0676_DOC_1.xhtml", "52021PC0556": "eu_52021PC0556_DOC_1.xhtml",
                  "52025PC0136": "eu_52025PC0136.html"}
RES_FIELDS = ["issue_id", "source_id", "source_snapshot_sha256", "event_code", "field", "original_value", "resolved_value",
              "status", "proposal", "cellar_document_date", "printed_date", "evidence_file", "evidence_sha256", "note"]


def resolutions():
    v1_events = {e["event_code"]: e for e in v1.eu_events()}
    out = []
    for r in sparql("proposals"):
        e = v1_events[f"CELEX_{r['act']}"]
        f = PROPOSAL_FILES[r["prop"]]
        printed = proposal_date(text(f))
        ok = printed == r["d"]
        note = ("printed date equals Cellar document date" if ok else
                "no printed date in the acquired HTML (legacy EUR-Lex rendition); Cellar date alone is not used" if not printed
                else "printed date differs from Cellar document date: conflict, not resolved")
        out.append(dict(zip(RES_FIELDS, ["EUC-001", v1.SOURCE_ID, e["source_snapshot_sha256"], e["event_code"],
                                         "announced_date", e["announced_date"], printed if ok else "",
                                         "RESOLVED" if ok else "OPEN", r["prop"], r["d"], printed,
                                         f"gap-recovery/raw/{FILES[f]['snapshot_file']}", FILES[f]["sha256"], note])))
    return sorted(out, key=lambda r: r["event_code"])


def corrections(res):
    return [{"issue_id": r["issue_id"], "source_id": r["source_id"], "source_snapshot_sha256": r["source_snapshot_sha256"],
             "table": "wds.policy_events", "key": {"event_code": r["event_code"]}, "field": r["field"],
             "original_value": None, "new_value": r["resolved_value"], "applied_in_sql": False,
             "evidence": {"file": r["evidence_file"], "sha256": r["evidence_sha256"],
                          "printed_date": r["printed_date"], "cellar_document_date": r["cellar_document_date"]}}
            for r in res if r["status"] == "RESOLVED"]


# ---------------------------------------------------------------- SQL loader
def sql_text(evs, tgs):
    used = set()
    for e in evs:
        used |= {e["source_snapshot_sha256"], e["date_evidence_sha256"], e["effective_evidence_sha256"]} - {""}
    for t in tgs:
        used |= {t["source_snapshot_sha256"], t["event_snapshot_sha256"]}
    snaps = {r["sha256"]: (v1.REL_DIR + "raw/" + r["snapshot_file"], r["retrieved_at_utc"]) for r in v1.FILES.values()}
    snaps.update({r["sha256"]: (v1.REL_DIR + "gap-recovery/raw/" + r["snapshot_file"], r["retrieved_at_utc"]) for r in FILES.values()})
    if used - set(snaps):
        raise ValueError("snapshot hashes without a manifest row: " + ", ".join(sorted(used - set(snaps))))
    parts = ["-- Generated by gap-recovery/build_gap_recovery.py. Do not edit.\n"
             "SET XACT_ABORT ON;\nSET NOCOUNT ON;\nBEGIN TRANSACTION;\n",
             f"IF NOT EXISTS (SELECT 1 FROM wds.data_sources WHERE source_id='{SOURCE_ID}')\n"
             f"  INSERT wds.data_sources(source_id,category,dataset_slug,official_url) VALUES('{SOURCE_ID}',"
             f"'policies-and-incentives','{SLUG}',N'{OFFICIAL_URL}');\n"]
    for h in sorted(used):
        path, t = snaps[h]
        parts.append(f"IF NOT EXISTS (SELECT 1 FROM wds.source_snapshots WHERE source_id='{SOURCE_ID}' AND snapshot_sha256='{h}')\n"
                     f"  INSERT wds.source_snapshots(source_id,snapshot_sha256,raw_file_path,retrieved_at) VALUES('{SOURCE_ID}','{h}',"
                     f"N'{path}','{t.rstrip('Z')}');\n")
    for e in evs:
        parts.append(v1.insert_check("wds.policy_events", ["source_id", "source_snapshot_sha256", "event_code"], e, v1.EVENT_FIELDS))
    for t in tgs:
        parts.append(v1.insert_check("wds.fleet_co2_targets", ["source_id", "source_snapshot_sha256", "target_id"], t, v1.TARGET_FIELDS))
    for table, count in (("wds.policy_events", len(evs)), ("wds.fleet_co2_targets", len(tgs)),
                         ("wds.source_snapshots", len(used))):
        parts.append(f"IF (SELECT COUNT(*) FROM {table} WHERE source_id='{SOURCE_ID}')<>{count}\n"
                     f"  THROW 51001, 'Unexpected row count in {table}', 1;\n")
    parts.append(f"COMMIT;\nPRINT 'LOADED gap recovery events={len(evs)} targets={len(tgs)} snapshots={len(used)}';\n")
    return "".join(parts)


def snapshot_rows():
    return [{"manifest": p.name, "sha256": hashlib.sha256(p.read_bytes()).hexdigest(), "bytes": p.stat().st_size}
            for p in sorted(RAW.glob("SNAPSHOT_MANIFEST_GR_*.csv"))]


def build():
    evs = events()
    tgs = targets(evs)
    res = resolutions()
    return evs, tgs, res, {
        OUT / "gr_events.csv": v1.csv_text(evs, v1.EVENT_FIELDS),
        OUT / "gr_fleet_targets.csv": v1.csv_text(tgs, v1.TARGET_FIELDS),
        OUT / "gr_date_resolutions.csv": v1.csv_text(res, RES_FIELDS),
        OUT / "gr_manifests.csv": v1.csv_text(snapshot_rows(), ["manifest", "sha256", "bytes"]),
        HERE / "corrections.json": json.dumps(corrections(res), indent=1, ensure_ascii=False) + "\n",
        SQL_PATH: sql_text(evs, tgs),
    }


if __name__ == "__main__":
    evs, tgs, res, files = build()
    OUT.mkdir(exist_ok=True)
    for path, content in files.items():
        path.write_bytes(content.encode("utf-8"))
    print(f"events={len(evs)} targets={len(tgs)} resolutions={len(res)} resolved={sum(r['status'] == 'RESOLVED' for r in res)}")
