"""P05: additive normalization of the post-S09 recovery (offline, deterministic, stdlib only).

usage:  python -B gap-recovery/build_gap_recovery.py      (writes gap-recovery/processed/, corrections.json, loader)
Reads gap-recovery/raw/ (re-hashed against its manifests) and, read-only, the v1 rows and raw files through
normalize_afir_charging_mandates (v1 module, unchanged). Nothing in ../raw/ or ../processed/ is written.

New rows go to the companion source POLICIES_AND_INCENTIVES__AFIR_CHARGING_MANDATES_GAP_RECOVERY: the v1 loader and
S08 script assert exact counts for the v1 source ID (same reason as the ev-incentives and charging-grants examples).
"""
import csv, hashlib, html, io, json, re, sys
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import normalize_afir_charging_mandates as v1  # noqa: E402  (read-only reuse of the v1 helpers)

RAW, OUT = HERE / "raw", HERE / "processed"
SQL_PATH, CORR_PATH = HERE / "load_gap_recovery_sqlserver.sql", HERE / "corrections.json"
SOURCE_ID = "POLICIES_AND_INCENTIVES__AFIR_CHARGING_MANDATES_GAP_RECOVERY"
SLUG = "afir-charging-mandates-gap-recovery"
REL_DIR = v1.REL_DIR + "gap-recovery/"
TENT, TENT_CODE = "eu_32024R1679_eng", "CELEX_32024R1679"


def load_manifests():
    files, failed = {}, []
    for path in sorted(RAW.glob("SNAPSHOT_MANIFEST_GR_*.csv")):
        with path.open(encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                if row["status"] != "ok":
                    failed.append(row)
                    continue
                data = (RAW / row["snapshot_file"]).read_bytes()
                if hashlib.sha256(data).hexdigest() != row["sha256"] or len(data) != int(row["bytes"]):
                    raise ValueError("raw file changed: " + row["snapshot_file"])
                name = Path(row["snapshot_file"]).name.split("_", 1)[1]  # drop the NNN_ sequence prefix
                stem = name if row["kind"] == "query" else Path(name).stem
                if stem in files:
                    raise ValueError("two snapshots named " + stem)
                files[stem] = row
    return files, failed


FILES, FAILED = load_manifests()
_TEXT = {}


def raw(stem):
    return (RAW / FILES[stem]["snapshot_file"]).read_bytes()


def flat(markup):
    markup = re.sub(r"<(script|style|head)\b.*?</\1>|<!--.*?-->", " ", markup, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", markup))).strip()


def text(stem):
    if stem not in _TEXT:
        body = raw(stem).decode("utf-8")
        if stem.startswith("it_dlgs_"):
            atto = json.loads(body)["data"]["atto"]
            body = atto["articoloHtml"]
        _TEXT[stem] = flat(body)
    return _TEXT[stem]


def sha(stem):
    return FILES[stem]["sha256"]


def cut(stem, anchor, end):
    body = text(stem)
    i = body.find(anchor)
    j = body.find(end, i + len(anchor)) if i >= 0 else -1
    if i < 0 or j < 0 or body.find(anchor, i + 1) >= 0:
        raise ValueError(f"{stem}: anchor missing, ambiguous or end missing: {anchor}")
    return body[i:j + len(end)]


# ---------------------------------------------------------------- event (TEN-T Regulation 2024/1679)
def tent_event():
    body = text(TENT)
    gazette = v1.dmy(re.search(r"\b(\d{1,2}\.\d{1,2}\.20\d\d)\b", body[:160])[1])
    title = re.search(r"(REGULATION \(EU\) 2024/1679 OF THE EUROPEAN PARLIAMENT AND OF THE COUNCIL of 13 June 2024 .*?) \(Text with EEA relevance\)", body)[1]
    signed = v1.dates_in(title)[0]
    rule = cut(TENT, "Article 69 Entry into force", "Official Journal of the European Union.")
    assert "twentieth day following that of its publication" in rule
    effective = (date.fromisoformat(gazette) + timedelta(20)).isoformat()
    with io.StringIO(raw("eu_sparql_titles_candidates").decode("utf-8")) as handle:
        provider = {r["celex"]: r["doc"] for r in csv.DictReader(handle)}
    assert provider["32024R1679"] == signed, "signature date differs from provider document date"
    # Art. 68 repeals the predecessor "with effect from 18 July 2024", the computed entry into force.
    assert effective == "2024-07-18" and "repealed with effect from 18 July 2024" in body
    return dict(zip(v1.EVENT_FIELDS, [SOURCE_ID, sha(TENT), TENT_CODE, "eu_regulation", title,
                                      v1.CELLAR + "32024R1679", signed, "", signed, effective, gazette, gazette,
                                      "OFFICIAL_JOURNAL", sha(TENT), sha(TENT)]))


# ---------------------------------------------------------------- obligations
L38 = ("Member States shall make all possible efforts to ensure in a fair and non-discriminatory manner that all "
       "multimodal freight terminals")
L41 = "Member States shall ensure:"
SPECS = [
    dict(provision="Art. 38(1)(b)", otype="TERMINAL_HDV_RECHARGING_STATION", who="MEMBER_STATE",
         scope="TENT_FREIGHT_TERMINALS",
         road="Multimodal freight terminals in TEN-T maritime and inland ports and all TEN-T rail-road and inland-waterway "
              "terminals (Annexes I and II), recharging station inside the terminal or within 3 km",
         anchor="(b) they are, by 31 December 2030, equipped inside the terminal", end="dedicated to serve heavy-duty vehicles,",
         lead=L38, deadline="2030-12-31", dtext="by 31 December 2030",
         metrics=[("STATIONS_PER_TERMINAL", "MIN", "1", "recharging stations dedicated to heavy-duty vehicles per terminal", "at least one"),
                  ("MAX_DISTANCE_FROM_TERMINAL", "MAX", "3", "km", "3 km")],
         flags="OJ_TEXT_AS_ADOPTED,BEST_EFFORTS_DUTY",
         note="Best-efforts duty ('shall make all possible efforts'). Station as defined in Art. 2(52) of Regulation (EU) 2023/1804."),
    dict(provision="Art. 41(1)(c)", otype="URBAN_NODE_BUS_RECHARGING_STATION", who="MEMBER_STATE",
         scope="TENT_URBAN_NODE_PASSENGER_HUBS",
         road="Multimodal passenger hubs to be developed in each TEN-T urban node, recharging station dedicated to buses and coaches",
         anchor="(c) by 31 December 2030, the development of multimodal passenger hubs", end="dedicated to serve buses and coaches;",
         lead=L41, deadline="2030-12-31", dtext="by 31 December 2030",
         metrics=[("STATIONS_PER_HUB", "MIN", "1", "recharging stations dedicated to buses and coaches per multimodal passenger hub", "at least one")],
         flags="OJ_TEXT_AS_ADOPTED",
         note="Station as defined in Art. 2(52) of Regulation (EU) 2023/1804. Lead-in of Art. 41(1): 'When developing the "
              "trans-European transport network in urban nodes ... Member States shall ensure:'."),
    dict(provision="Art. 10(2) third and fourth sentences", otype="AFIR_NETWORK_REFERENCE", who="ALL",
         scope="AFIR_TENT_REFERENCES",
         road="Meaning of 'core network' and 'comprehensive network' in Regulation (EU) 2023/1804 (v1 scope codes LDV_CORE, "
              "LDV_COMPREHENSIVE, HDV_CORE, HDV_COMPREHENSIVE, HDV_TENT)",
         anchor="References to ‘core network’ in Regulation (EU) 2023/1804", end="within the meaning of this Regulation. 3.",
         lead=None, deadline="", dtext="", metrics=[], flags="OJ_TEXT_AS_ADOPTED,NO_NUMERIC_TARGET",
         note="From the entry into force of Regulation (EU) 2024/1679 (Art. 69; 2024-07-18, not written in the quote) the AFIR "
              "comprehensive-network targets refer to the extended core and comprehensive networks of the new TEN-T maps."),
]


def obligations(event):
    rows = []
    for s in SPECS:
        quote = cut(TENT, s["anchor"], s["end"])
        if s["end"].endswith(" 3."):  # the cut ends inside the next paragraph number; keep the sentence only
            quote = quote[:-3]
        scope_text = quote + " " + (s["lead"] or "")
        if s["lead"] and s["lead"] not in text(TENT):
            raise ValueError("lead-in not in text: " + s["provision"])
        if s["dtext"] and (s["dtext"] not in quote or s["deadline"] not in v1.dates_in(quote)):
            raise ValueError("deadline not written in quote: " + s["provision"])
        for metric, cmp, value, unit, vtext in s["metrics"] or [("NONE", "", "", "", "")]:
            if vtext and vtext not in scope_text:
                raise ValueError(f"value text not in quote: {s['provision']} {vtext}")
            note = s["note"] + (" Lead-in: " + s["lead"] if s["lead"] else "")
            period = "D" + s["deadline"].replace("-", "") if s["deadline"] else "NONE"
            row = dict.fromkeys(v1.OBLIGATION_FIELDS, "")
            row.update(source_id=SOURCE_ID, source_snapshot_sha256=sha(TENT), act_code=TENT_CODE, event_code=TENT_CODE,
                       event_snapshot_sha256=event["source_snapshot_sha256"], jurisdiction="EU", territory="EU Member States",
                       provision=s["provision"], obligation_type=s["otype"], addressee=s["who"], scope_code=s["scope"],
                       road_scope=s["road"], metric_code=metric, comparator=cmp, target_value=value, target_unit=unit,
                       target_text=vtext, period_code=period, deadline_date=s["deadline"], deadline_text=s["dtext"],
                       public_known_date=event["public_known_date"], quote_original=quote, condition_note=note,
                       quality_flag=s["flags"])
            identity = [row[k] for k in ("act_code", "provision", "obligation_type", "scope_code", "metric_code",
                                         "period_code", "event_code")]
            row["obligation_id"] = "OBL_" + hashlib.sha256("|".join(identity).encode()).hexdigest()[:20]
            rows.append(row)
    return rows


# ---------------------------------------------------------------- screening of every candidate (AFIR-008, AFIR-IT-003)
SCREEN_FIELDS = ["candidate", "provision", "evidence_file", "evidence_sha256", "finding", "decision", "reason"]
TITLE_EXCLUDED = {
    "32023R1805": "FuelEU Maritime: ships, not road charging",
    "32023R2405": "ReFuelEU Aviation: aviation fuels",
    "32024R1610": "Heavy-duty vehicle CO2 standards: belongs to eu-co2-standards",
    "32024R1866": "Provisional countervailing duty on Chinese BEVs: trade defence",
    "32024R2754": "Definitive countervailing duty on Chinese BEVs: trade defence",
    "32025R1914": "Cohesion funds mid-term review: funding",
    "32025L2482": "River information services: inland waterways",
}


def screening(obl):
    rows = []

    def add(cand, prov, stem, finding, decision, reason):
        rows.append(dict(candidate=cand, provision=prov, evidence_file=FILES[stem]["snapshot_file"] if stem else "",
                         evidence_sha256=sha(stem) if stem else "", finding=finding, decision=decision, reason=reason))

    titles = {r["celex"]: r for r in csv.DictReader(io.StringIO(raw("eu_sparql_titles_candidates").decode("utf-8")))}
    rel = list(csv.DictReader(io.StringIO(raw("eu_sparql_relations_32023R1804").decode("utf-8"))))
    citing = sorted({r["celex"] for r in rel if r["rel"] == "cites" and r["celex"][0] == "3"})
    known = set(v1.EU_ACTS)  # bare CELEX numbers
    langs = {r["lang"].rsplit("/", 1)[1] for r in csv.DictReader(io.StringIO(raw("eu_sparql_corrigendum_expressions").decode("utf-8")))}
    assert langs == {"CES"}, langs
    cz = text("eu_32023R1804R_01__ces")
    assert "čl. 12 odst. 1 písm. a)" in cz and "čl. 12 odst. 2" in cz
    add("32023R1804R(01)", "whole corrigendum", "eu_32023R1804R_01__ces",
        "Exists only in Czech (Cellar: 3 manifestations, all CES); corrects the Czech wording of AFIR Art. 12(1)(a) and 12(2) "
        "(electricity supply to stationary aircraft)", "exclude",
        "The English text used by every v1 EU row is not corrected; Art. 12 is excluded in v1 (aircraft supply)")
    for c in citing:
        if c in known or c.startswith("32023R1804R"):
            continue
        if c in TITLE_EXCLUDED:
            add(c, "whole act (title screening)", "eu_sparql_titles_candidates", titles[c]["title"][:200], "exclude", TITLE_EXCLUDED[c])
    t = text(TENT)
    included = sum(r["quote_original"].count("2023/1804") for r in {r["provision"]: r for r in obl}.values())
    add("32024R1679", "Art. 10(2), 38(1)(b), 41(1)(c)", TENT, f"{t.count('2023/1804')} occurrences of '2023/1804'; "
        f"{included} in the included quotes", "include", "Public recharging stations with a count, a distance and a deadline, "
        "and the redefinition of AFIR's network references")
    add("32024R1679", "other occurrences (recitals, definitions, 'in accordance with Regulation (EU) 2023/1804')", TENT,
        f"{t.count('2023/1804') - included} occurrences", "exclude", "Restate AFIR without a new number or date")
    epbd = text("eu_32024L1275_eng")
    assert "Article 14 Infrastructure for sustainable mobility" in epbd
    add("32024L1275", "Art. 14", "eu_32024L1275_eng", "Recharging points and pre-cabling in buildings and their car parks",
        "defer: owner decision", "Building charging obligations (mostly non-public) are a new act family outside the S01 scope "
        "(public charging deployment); history would also need Directives 2010/31/EU and (EU) 2018/844")
    red = text("eu_32023L2413_eng")
    assert "Article 20a Facilitating system integration of renewable electricity" in red
    add("32023L2413", "Art. 20a (inserted in Directive (EU) 2018/2001)", "eu_32023L2413_eng",
        "Smart and bidirectional charging functions of recharging points", "defer: owner decision",
        "Smart-charging requirements for (mostly non-public) points: outside the S01 scope, decided together with EPBD")
    its = text("eu_32023L2661_eng")
    add("32023L2661", "whole act", "eu_32023L2661_eng",
        f"{its.count('2023/1804')} occurrences of '2023/1804'; no 'recharging point' deployment provision", "exclude",
        "Cites AFIR for data and definitions only")
    # Italian acts: every archived article with '2023/1804'.
    hits = {}
    for stem in sorted(s for s in FILES if s.startswith("it_dlgs_")):
        if "2023/1804" in text(stem):
            hits[stem] = text(stem).count("2023/1804")
    for stem, n in hits.items():
        act = re.match(r"it_dlgs_(\d+)_(\d{4})_a(\d+)_s(\d+)", stem)
        prov = f"D.Lgs. {act[1]}/{act[2]} art. {act[3]}" + ("" if act[4] == "1" else f" sub-article {act[4]}")
        definitions = all(m in text(stem) for m in ("\"punto di ricarica\"",)) if act[3] == "2" else False
        if act[1] == "187":
            add(prov, "preamble ('Visto') and note", stem, f"{n} occurrences", "exclude",
                "Cited in the preamble only; the decree sanctions ReFuelEU Aviation (Reg. 2023/2405)")
        elif definitions:
            add(prov, "art. 2 definitions (hhh-septies, hhh-sexiesdecies, hhh-septiesdecies)", stem, f"{n} occurrences",
                "exclude", "Definitions copied from Regulation (EU) 2023/1804; no obligation, deadline or sanction")
        else:
            raise ValueError("unscreened Italian article citing 2023/1804: " + stem)
    s45 = "it_dlgs_199_2021_a45_s2"
    assert "Funzionalità di ricarica intelligente" in text(s45) and "1° gennaio 2027" in text(s45)
    add("D.Lgs. 199/2021 art. 45-bis", "c. 1", s45, "From 1 January 2027, new and replaced non-public standard-power "
        "recharging points certified for smart charging (CEI 0-21 Annex X); does not cite Regulation (EU) 2023/1804",
        "defer: owner decision", "National transposition of RED III Art. 20a; decided together with it")
    for act, why in (("D.Lgs. 10/2026", "VAT consolidated text"), ("D.Lgs. 81/2025", "tax procedure and sanctions")):
        add(act, "matching article not located (bounded)", "it_search_2023_1804", "Listed by the Normattiva word search "
            "for '2023/1804'", "exclude", f"Tax act ({why}): states no charging deployment duty")
    afir = json.loads(raw("it_search_AFIR"))
    add("Normattiva search 'AFIR'", "-", "it_search_AFIR", f"{len(afir.get('listaAtti') or [])} acts", "none",
        "No Italian act names the Regulation by its acronym")
    return rows, len(citing)


# ---------------------------------------------------------------- Normattiva update check (AFIR-IT-004)
V1_IT = [("DECRETO-LEGGE", "83", "2012"), ("LEGGE", "134", "2012"), ("DECRETO LEGISLATIVO", "257", "2016"),
         ("DECRETO-LEGGE", "76", "2020"), ("DECRETO LEGISLATIVO", "199", "2021"), ("DECRETO LEGISLATIVO", "210", "2021"),
         ("DECRETO-LEGGE", "50", "2017"), ("LEGGE", "96", "2017"), ("DECRETO-LEGGE", "133", "2014"),
         ("LEGGE", "164", "2014"), ("LEGGE", "178", "2020")]
UPDATE_FIELDS = ["act", "window_start", "window_end", "evidence_file", "evidence_sha256", "status", "last_modified"]
V1_IT_RETRIEVED = "2026-12-01"


def update_check():
    rows, windows = [], []
    for stem in sorted(s for s in FILES if s.startswith("it_updated_")):
        a, b = stem.split("_")[2:4]
        windows.append((a, b, stem))
    for f in FAILED:
        if f["kind"] == "it_updated":
            body = json.loads(f["request_body"])
            windows.append((body["dataInizioAggiornamento"][:10], body["dataFineAggiornamento"][:10], None))
    covered = sorted((a, b) for a, b, s in windows if s)
    seen = set()
    for a, b, stem in sorted(windows, key=lambda w: (w[0], w[1], w[2] is None)):
        if stem is None:
            # a failed window counts as uncovered only where no successful window covers it
            gaps = []
            day = date.fromisoformat(a)
            while day <= date.fromisoformat(b):
                if not any(x <= day.isoformat() <= y for x, y in covered):
                    gaps.append(day)
                day += timedelta(1)
            if gaps and (gaps[0], gaps[-1]) not in seen:  # several failed requests can leave the same gap
                seen.add((gaps[0], gaps[-1]))
                for kind, num, year in V1_IT:
                    rows.append(dict(act=f"{kind} {num}/{year}", window_start=gaps[0].isoformat(), window_end=gaps[-1].isoformat(),
                                     evidence_file="", evidence_sha256="", status="UNCOVERED (HTTP 400: more than 7000 acts)",
                                     last_modified=""))
            continue
        acts = json.loads(raw(stem))["listaAtti"]
        for kind, num, year in V1_IT:
            hit = [x for x in acts if (x["denominazioneAtto"], x["numeroProvvedimento"], x["annoProvvedimento"]) == (kind, num, year)]
            rows.append(dict(act=f"{kind} {num}/{year}", window_start=a, window_end=b, evidence_file=FILES[stem]["snapshot_file"],
                             evidence_sha256=sha(stem), status="LISTED" if hit else "NOT_LISTED",
                             last_modified=hit[0]["dataUltimaModifica"] if hit else ""))
    return rows


# ---------------------------------------------------------------- date resolution (AFIR-006)
def resolutions():
    v1rows = {r["obligation_id"]: r for r in csv.DictReader(io.StringIO((v1.OUT / "afir_obligations.csv").read_text(encoding="utf-8")))}
    r = v1rows["OBL_2fa424a04e7ee6f39189"]
    assert (r["provision"], r["act_code"], r["application_date"], r["quote_original"]) == (
        "Art. 7", "CELEX_32018R0674", "", "Commission Delegated Regulation (EU) 2018/674 is repealed.")
    art8 = v1.cut("eu_32019R1745", "Article 8 This Regulation shall enter into force", "It shall apply from 12 November 2021.")
    assert "Article 7 Commission Delegated Regulation (EU) 2018/674 is repealed. " + art8 in v1.text("eu_32019R1745")
    provider = [x for x in v1.sparql("dates") if x[0] == "32018R0674" and x[1] == "end_of_validity"]
    assert provider == [("32018R0674", "end_of_validity", "2021-11-11")]
    res = dict(issue="AFIR-006", source_id=v1.SOURCE_ID, source_snapshot_sha256=r["source_snapshot_sha256"],
               obligation_id=r["obligation_id"], field="application_date", original_value="", resolved_value="2021-11-12",
               evidence_sha256=v1.sha("eu_32019R1745"), evidence_quote=art8,
               corroboration_sha256=v1.sha("eu_sparql_dates"),
               corroboration="Cellar end_of_validity of 32018R0674 = 2021-11-11 (provider stores the last day of validity, "
                             "as for the three AFIR Art. 25(1) repeals)",
               applied_in_sql="no")
    return [res]


# ---------------------------------------------------------------- outputs
def csv_text(rows, fields):
    return v1.csv_text(rows, fields)


def snapshot_rows(event, obl):
    used = {event["source_snapshot_sha256"]} | {r["source_snapshot_sha256"] for r in obl}
    return [dict(source_id=SOURCE_ID, snapshot_sha256=r["sha256"], raw_file_path=REL_DIR + "raw/" + r["snapshot_file"],
                 retrieved_at=r["retrieved_at_utc"].rstrip("Z")) for r in sorted(FILES.values(), key=lambda r: r["sha256"])
            if r["sha256"] in used]


def sql_text(event, obl, snaps):
    parts = ["-- Generated by gap-recovery/build_gap_recovery.py. Do not edit.\n"
             "SET XACT_ABORT ON;\nSET NOCOUNT ON;\nBEGIN TRANSACTION;\n",
             f"IF NOT EXISTS (SELECT 1 FROM wds.data_sources WHERE source_id='{SOURCE_ID}')\n"
             f"  INSERT wds.data_sources(source_id,category,dataset_slug,official_url) VALUES('{SOURCE_ID}',"
             f"'policies-and-incentives','{SLUG}',N'https://eur-lex.europa.eu/eli/reg/2024/1679/oj');\n"]
    for s in snaps:
        parts.append(f"IF NOT EXISTS (SELECT 1 FROM wds.source_snapshots WHERE source_id='{SOURCE_ID}' AND snapshot_sha256='{s['snapshot_sha256']}')\n"
                     f"  INSERT wds.source_snapshots(source_id,snapshot_sha256,raw_file_path,retrieved_at) VALUES('{SOURCE_ID}',"
                     f"'{s['snapshot_sha256']}',N'{s['raw_file_path']}','{s['retrieved_at']}');\n")
    parts.append(v1.insert_check("wds.policy_events", ["source_id", "source_snapshot_sha256", "event_code"], event, v1.EVENT_FIELDS))
    for r in obl:
        parts.append(v1.insert_check("wds.charging_obligations", ["source_id", "source_snapshot_sha256", "obligation_id"], r, v1.OBLIGATION_FIELDS))
    for table, count in (("wds.source_snapshots", len(snaps)), ("wds.policy_events", 1), ("wds.charging_obligations", len(obl))):
        parts.append(f"IF (SELECT COUNT(*) FROM {table} WHERE source_id='{SOURCE_ID}')<>{count}\n"
                     f"  THROW 51001, 'Unexpected row count in {table}', 1;\n")
    parts.append(f"COMMIT;\nPRINT 'LOADED gap-recovery events=1 obligations={len(obl)}';\n")
    return "".join(parts)


def build():
    event = tent_event()
    obl = obligations(event)
    screen, citing = screening(obl)
    updates = update_check()
    res = resolutions()
    snaps = snapshot_rows(event, obl)
    corr = {"corrections": [dict(issue=r["issue"], source_id=r["source_id"], source_snapshot_sha256=r["source_snapshot_sha256"],
                                 key={"obligation_id": r["obligation_id"]}, field=r["field"], original_value=r["original_value"],
                                 corrected_value=r["resolved_value"], evidence_sha256=[r["evidence_sha256"], r["corroboration_sha256"]],
                                 applied_in_sql=False, note="Additive date resolution; the v1 row keeps its stored value")
                            for r in res]}
    files = {
        OUT / "gr_events.csv": csv_text([event], v1.EVENT_FIELDS),
        OUT / "gr_obligations.csv": csv_text(obl, v1.OBLIGATION_FIELDS),
        OUT / "gr_snapshots.csv": csv_text(snaps, list(snaps[0])),
        OUT / "gr_screening.csv": csv_text(screen, SCREEN_FIELDS),
        OUT / "gr_update_check.csv": csv_text(updates, UPDATE_FIELDS),
        OUT / "gr_date_resolutions.csv": csv_text(res, list(res[0])),
        CORR_PATH: json.dumps(corr, indent=2, ensure_ascii=False) + "\n",
        SQL_PATH: sql_text(event, obl, snaps),
    }
    return dict(event=event, obligations=obl, screening=screen, citing=citing, updates=updates, resolutions=res,
                snapshots=snaps, files=files)


if __name__ == "__main__":
    b = build()
    OUT.mkdir(exist_ok=True)
    for path, content in b["files"].items():
        path.write_bytes(content.encode("utf-8"))
    print(f"events=1 obligations={len(b['obligations'])} screening={len(b['screening'])} updates={len(b['updates'])} "
          f"resolutions={len(b['resolutions'])} snapshots={len(b['snapshots'])}")
