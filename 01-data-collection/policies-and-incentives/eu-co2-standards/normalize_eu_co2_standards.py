"""S06: build processed/ CSVs and the SQL loader from the immutable raw snapshots (stdlib only).

Act dates come from the Official Journal headers and the stored Cellar SPARQL results. Targets are transcribed
below as (anchor, end phrase): the quote is cut from the snapshot text after the enacting formula and every
printed value must literally occur inside the quote. Nothing is imputed or converted.
"""
import csv, hashlib, html, io, re
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW, OUT = HERE / "raw", HERE / "processed"
SQL_PATH = HERE / "load_eu_co2_standards_sqlserver.sql"
SOURCE_ID = "POLICIES_AND_INCENTIVES__EU_CO2_STANDARDS"
REL_DIR = "01-data-collection/policies-and-incentives/eu-co2-standards/"
OFFICIAL_URL = "https://eur-lex.europa.eu/eli/reg/2019/631/oj"
CELLAR = "http://publications.europa.eu/resource/celex/"
ENACT = "HAVE ADOPTED THIS REGULATION"
EN_MONTHS = "January February March April May June July August September October November December".split()
EN_DATE = re.compile(r"(\d{1,2}) (%s) (\d{4})" % "|".join(EN_MONTHS))
ORDINAL = {w: i + 1 for i, w in enumerate(
    "first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth fourteenth "
    "fifteenth sixteenth seventeenth eighteenth nineteenth twentieth".split())}


def load_manifests():
    files = {}
    for path in sorted(RAW.glob("SNAPSHOT_MANIFEST_*.csv")):
        with path.open(encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                if row["status"] != "ok":
                    raise ValueError("failed acquisition row: " + row["source_url"])
                if hashlib.sha256((RAW / row["snapshot_file"]).read_bytes()).hexdigest() != row["sha256"]:
                    raise ValueError("raw file changed: " + row["snapshot_file"])
                stem = Path(row["snapshot_file"]).name if row["kind"] == "query" else Path(row["snapshot_file"]).stem
                if stem in files:
                    raise ValueError("two snapshots named " + stem)
                files[stem] = row
    return files


FILES = load_manifests()
_TEXT = {}


def text(stem):
    if stem not in _TEXT:
        body = (RAW / FILES[stem]["snapshot_file"]).read_bytes().decode("utf-8")
        body = re.sub(r"<(script|style|head)\b.*?</\1>|<!--.*?-->", " ", body, flags=re.S)
        _TEXT[stem] = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", body))).strip()
    return _TEXT[stem]


def sha(stem):
    return FILES[stem]["sha256"]


def cut(stem, anchor, end):
    """Quote from the first occurrence of anchor after the enacting formula to the first following end."""
    body = text(stem)
    start = body.find(ENACT)
    i = body.find(anchor, start)
    if start < 0 or i < 0:
        raise ValueError(f"{stem}: anchor not found: {anchor}")
    j = body.find(end, i + len(anchor))
    if j < 0:
        raise ValueError(f"{stem}: end not found: {end}")
    quote = body[i:j + len(end)]
    if len(quote) > 2000:
        raise ValueError(f"{stem}: quote too long: {anchor}")
    return quote


def sparql(name):
    with (RAW / FILES[f"eu_sparql_{name}"]["snapshot_file"]).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def dmy(value):
    d, m, y = value.split(".")
    return date(int(y), int(m), int(d)).isoformat()


# ---------------------------------------------------------------- legal events
BASE = ["32009R0443", "32011R0510", "32019R0631"]
AMENDERS = sorted({r["amender"] for r in sparql("amenders")})
ACTS = BASE + AMENDERS
EVENT_FIELDS = ["source_id", "source_snapshot_sha256", "event_code", "event_type", "event_title", "event_url",
                "document_date", "announced_date", "enacted_date", "effective_date", "gazette_publication_date",
                "public_known_date", "public_date_basis", "date_evidence_sha256", "effective_evidence_sha256"]
TITLE = re.compile(r"((?:COMMISSION )?(?:DELEGATED |IMPLEMENTING )?REGULATION \((?:EC|EU)\) .*?)"
                   r"(?= \(Text with EEA relevance\)| THE EUROPEAN PARLIAMENT AND THE COUNCIL| THE EUROPEAN COMMISSION,)")


def event_type(title):
    for prefix, kind in (("COMMISSION DELEGATED", "eu_delegated_act"), ("COMMISSION IMPLEMENTING", "eu_implementing_act"),
                         ("COMMISSION REGULATION", "eu_commission_regulation")):
        if title.startswith(prefix):
            return kind
    if "OF THE EUROPEAN PARLIAMENT AND OF THE COUNCIL" in title:
        return "eu_regulation"
    raise ValueError("unknown act type: " + title)


def entry_into_force(stem, gazette):
    m = re.search(r"enter into force on the (?:(\w+) )?day following (?:that of )?its publication", text(stem))
    if not m:
        raise ValueError(f"{stem}: no entry-into-force rule recognised")
    return (date.fromisoformat(gazette) + timedelta(ORDINAL[m[1]] if m[1] else 1)).isoformat()


def eu_events():
    meta = {}
    for r in sparql("dates") + sparql("oj"):
        meta.setdefault((r["celex"], r["k"]), set()).add(r["v"])
    out = []
    for celex in ACTS:
        stem = f"eu_{celex}"
        title = TITLE.search(text(stem)[:2000])[1].strip()
        d, mo, y = EN_DATE.search(title).groups()
        signed = date(int(y), EN_MONTHS.index(mo) + 1, int(d)).isoformat()
        if meta[(celex, "document")] != {signed}:
            raise ValueError(f"{celex}: title date {signed} differs from Cellar document date")
        printed = re.search(r"\b(\d{1,2}\.\d{1,2}\.(?:19|20)\d\d)\b", text(stem)[:160])
        printed = dmy(printed[1]) if printed else ""
        oj = meta.get((celex, "oj_publication"))
        gazette = next(iter(oj)) if oj else printed
        if not gazette or (oj and len(oj) != 1) or (printed and printed != gazette):
            raise ValueError(f"{celex}: publication date {oj} differs from the printed header {printed}")
        effective = entry_into_force(stem, gazette)
        if effective not in meta[(celex, "entry_into_force")]:
            raise ValueError(f"{celex}: computed entry into force {effective} not among Cellar dates")
        out.append(dict(zip(EVENT_FIELDS, [
            SOURCE_ID, sha(stem), f"CELEX_{celex}", event_type(title), title, CELLAR + celex, signed, "", signed,
            effective, gazette, gazette, "OFFICIAL_JOURNAL", sha("eu_sparql_oj") if oj else sha(stem), sha(stem)])))
    return out


# ---------------------------------------------------------------- targets
G = "g CO2/km"
RED = "% reduction of the EU fleet-wide target in 2021"
ZLEV = "% share of the fleet of new vehicles (zero- and low-emission vehicles' benchmark)"
PREM = "EUR per g CO2/km of excess emissions per newly registered vehicle"
# (setting act, act holding the provision, provision, anchor, end, [(category, metric, text, value, unit, from, to)], note)
TARGETS = [
    ("32009R0443", "32009R0443", "Art. 1 (first paragraph, objective)",
     "This Regulation establishes CO 2 emissions performance requirements for new passenger cars in order",
     "as average emissions for the new car fleet.",
     [("M1", "FLEET_OBJECTIVE", "120 g CO 2 /km", 120, G, None, None)],
     "Overall Community objective; Art. 1 adds 10 g CO2/km from additional measures (not a fleet target)."),
    ("32009R0443", "32009R0443", "Art. 1 (first paragraph, average)",
     "This Regulation sets the average CO 2 emissions for new passenger cars at 130 g CO 2 /km",
     "innovative technologies.",
     [("M1", "FLEET_AVERAGE", "130 g CO 2 /km", 130, G, None, None)],
     "No year in this sentence; the phase-in by year is in Article 4 (not normalized)."),
    ("32009R0443", "32009R0443", "Art. 1 (second paragraph)",
     "From 2020 onwards, this Regulation sets a target of 95 g CO 2 /km", "in accordance with Article 13(5).",
     [("M1", "FLEET_AVERAGE", "95 g CO 2 /km", 95, G, 2020, None)], ""),
    ("32014R0333", "32009R0443", "Art. 1 (second paragraph)",
     "From 2020 onwards, this Regulation sets a target of 95 g CO 2 /km for the average emissions of the new car fleet as measured",
     "innovative technologies.",
     [("M1", "FLEET_AVERAGE", "95 g CO 2 /km", 95, G, 2020, None)], "Replacement wording set by Art. 1(1) of Regulation (EU) No 333/2014."),
    ("32011R0510", "32011R0510", "Art. 1(1)",
     "This Regulation sets the average CO 2 emissions for new light commercial vehicles at 175 g CO 2 /km",
     "innovative technologies.",
     [("N1", "FLEET_AVERAGE", "175 g CO 2 /km", 175, G, None, None)],
     "No year in this sentence; the phase-in by year is in Article 4 (not normalized)."),
    ("32011R0510", "32011R0510", "Art. 1(2)",
     "2. From 2020, this Regulation sets a target of 147 g CO 2 /km", "Article 13(1).",
     [("N1", "FLEET_AVERAGE", "147 g CO 2 /km", 147, G, 2020, None)], "Written as subject to confirmation of feasibility."),
    ("32014R0253", "32011R0510", "Art. 1(2)",
     "2. From 2020, this Regulation sets a target of 147 g CO 2 /km", "innovative technologies.",
     [("N1", "FLEET_AVERAGE", "147 g CO 2 /km", 147, G, 2020, None)], "Replacement wording set by Art. 1(1) of Regulation (EU) No 253/2014."),
    ("32019R0631", "32019R0631", "Art. 1(2)",
     "2. From 1 January 2020, this Regulation sets an EU fleet-wide target of 95", "Regulation (EU) 2017/1151.",
     [("M1", "FLEET_WIDE_TARGET", "95 g CO 2 /km", 95, G, 2020, None),
      ("N1", "FLEET_WIDE_TARGET", "147 g CO 2 /km", 147, G, 2020, None)],
     "Measured under Regulation (EC) No 692/2008 until 31 December 2020, under Regulation (EU) 2017/1151 from 1 January 2021."),
    ("32019R0631", "32019R0631", "Art. 1(4)",
     "4. From 1 January 2025, the following EU fleet-wide targets shall apply:", "Part B of Annex I.",
     [("M1", "REDUCTION_VS_2021_TARGET", "15 %", 15, RED, 2025, None),
      ("N1", "REDUCTION_VS_2021_TARGET", "15 %", 15, RED, 2025, None)], ""),
    ("32019R0631", "32019R0631", "Art. 1(5)",
     "5. From 1 January 2030, the following EU fleet-wide targets shall apply:", "Part B of Annex I.",
     [("M1", "REDUCTION_VS_2021_TARGET", "37,5 %", 37.5, RED, 2030, None),
      ("N1", "REDUCTION_VS_2021_TARGET", "31 %", 31, RED, 2030, None)], ""),
    ("32019R0631", "32019R0631", "Art. 1(6)",
     "6. From 1 January 2025, a zero- and low-emission vehicles' benchmark", "respectively.",
     [("M1", "ZLEV_BENCHMARK_SHARE", "15 %", 15, ZLEV, 2025, None),
      ("N1", "ZLEV_BENCHMARK_SHARE", "15 %", 15, ZLEV, 2025, None)], ""),
    ("32019R0631", "32019R0631", "Art. 1(7)",
     "7. From 1 January 2030, the following zero- and low-emission vehicles' benchmarks", "light commercial vehicles.",
     [("M1", "ZLEV_BENCHMARK_SHARE", "35 %", 35, ZLEV, 2030, None),
      ("N1", "ZLEV_BENCHMARK_SHARE", "30 %", 30, ZLEV, 2030, None)], "Paragraph deleted by Regulation (EU) 2023/851."),
    ("32019R0631", "32019R0631", "Art. 8(2)",
     "2. The excess emissions premium under paragraph 1 shall be calculated using the following formula:",
     "number of newly registered vehicles.",
     [("M1", "EXCESS_EMISSIONS_PREMIUM", "EUR 95", 95, PREM, None, None),
      ("N1", "EXCESS_EMISSIONS_PREMIUM", "EUR 95", 95, PREM, None, None)], "Formula: (Excess emissions x EUR 95) x number of newly registered vehicles."),
    ("32023R0851", "32019R0631", "Art. 1(5)",
     "(a) paragraph 5 is amended as follows:", "50 %",
     [("M1", "REDUCTION_VS_2021_TARGET", "55 %", 55, RED, 2030, None),
      ("N1", "REDUCTION_VS_2021_TARGET", "50 %", 50, RED, 2030, None)], "Figures replaced by Art. 1(1)(a) of Regulation (EU) 2023/851."),
    ("32023R0851", "32019R0631", "Art. 1(5a)",
     "5a. From 1 January 2035, the following EU fleet-wide targets shall apply:", "Part B, point 6.1.3, of Annex I.",
     [("M1", "REDUCTION_VS_2021_TARGET", "100 %", 100, RED, 2035, None),
      ("N1", "REDUCTION_VS_2021_TARGET", "100 %", 100, RED, 2035, None)], "Paragraph inserted by Art. 1(1)(b) of Regulation (EU) 2023/851."),
    ("32023R0851", "32019R0631", "Art. 1(6)",
     "6. From 1 January 2025 to 31 December 2029, a zero- and low-emission vehicles' benchmark", "respectively.",
     [("M1", "ZLEV_BENCHMARK_SHARE", "25 %", 25, ZLEV, 2025, 2029),
      ("N1", "ZLEV_BENCHMARK_SHARE", "17 %", 17, ZLEV, 2025, 2029)], "Paragraph replaced by Art. 1(1)(c) of Regulation (EU) 2023/851."),
    ("32025R1214", "32019R0631", "Art. 4(1a)",
     "1a. By way of derogation from paragraph 1, for the three-year period comprising the calendar years 2025 to 2027",
     "do not exceed its specific emissions target over that period.",
     [("M1", "COMPLIANCE_AVERAGING_PERIOD", "three-year period", 3, "calendar years", 2025, 2027),
      ("N1", "COMPLIANCE_AVERAGING_PERIOD", "three-year period", 3, "calendar years", 2025, 2027)],
     "Compliance assessed on the 2025-2027 average instead of each year (paragraph inserted by Regulation (EU) 2025/1214)."),
]
# (act holding the provision, provision) replaced or deleted by a later act: valid_to = day before its entry into force
REPLACED = {("32009R0443", "Art. 1 (second paragraph)", "32009R0443"): "32014R0333",
            ("32011R0510", "Art. 1(2)", "32011R0510"): "32014R0253",
            ("32019R0631", "Art. 1(5)", "32019R0631"): "32023R0851",
            ("32019R0631", "Art. 1(6)", "32019R0631"): "32023R0851",
            ("32019R0631", "Art. 1(7)", "32019R0631"): "32023R0851"}
# evidence that the later act replaces or deletes that provision (checked in its text)
REPLACE_EVIDENCE = {"32014R0333": "in Article 1, the second paragraph is replaced by the following",
                    "32014R0253": "in Article 1, paragraph 2 is replaced by the following",
                    "32023R0851": "(d) paragraph 7 is deleted"}
TARGET_FIELDS = ["source_id", "source_snapshot_sha256", "target_id", "act_code", "event_code", "event_snapshot_sha256",
                 "provision", "vehicle_category", "metric_code", "target_value", "target_unit", "target_text",
                 "period_code", "applies_from_year", "applies_to_year", "wording_valid_from", "wording_valid_to",
                 "wording_ended_known_date",
                 "public_known_date", "quote_original", "condition_note", "quality_flag"]


def num(value):
    return f"{value:.4f}".rstrip("0").rstrip(".")


def printed_number(printed):
    """Number written in the act: '37,5 %' -> 37.5, 'EUR 95' -> 95, 'three-year period' -> 3."""
    if printed == "three-year period":
        return "3"
    token = printed.split()[1] if printed.startswith("EUR ") else printed.split()[0]
    return num(float(token.replace(",", ".")))


def target_rows(events):
    by = {e["event_code"]: e for e in events}
    end_of_validity = {r["celex"]: r["v"] for r in sparql("dates") if r["k"] == "end_of_validity" and r["v"] != "9999-12-31"}
    repealer = {r["celex"]: r["v"] for r in sparql("repeals") if r["k"] == "repealed_by"}
    for later, phrase in REPLACE_EVIDENCE.items():
        if phrase not in text(f"eu_{later}"):
            raise ValueError(f"{later}: replacement evidence not found: {phrase}")
    out = []
    for setter, act, prov, anchor, end, values, note in TARGETS:
        stem, ev = f"eu_{setter}", by[f"CELEX_{setter}"]
        quote = cut(stem, anchor, end)
        later = REPLACED.get((act, prov, setter))
        valid_to = ((date.fromisoformat(by[f"CELEX_{later}"]["effective_date"]) - timedelta(1)).isoformat()
                    if later else end_of_validity.get(act, ""))
        ender = later or (repealer[act] if valid_to else None)
        ended_known = by[f"CELEX_{ender}"]["public_known_date"] if ender else ""
        for cat, metric, printed, value, unit, y0, y1 in values:
            row_note = note
            if printed not in quote or num(value) != printed_number(printed):
                raise ValueError(f"{setter} {prov}: printed value {printed} not in quote or not equal to {value}")
            for y in (y0, y1):
                if y and str(y) not in quote:
                    # an amendment that only replaces figures keeps the year of the provision it amends
                    base = next((cut(f"eu_{a}", an, en) for s, a, p, an, en, *_ in TARGETS if s == a == act and p == prov), "")
                    if str(y) not in base:
                        raise ValueError(f"{setter} {prov}: year {y} not written in the quote or the amended provision")
                    row_note = (row_note + " " if row_note else "") + f"Year {y} is written in the amended provision, not in this quote."
            period = f"Y{y0}" if y0 else "NONE"
            key = "|".join([SOURCE_ID, act, prov, cat, metric, period, ev["event_code"]])
            out.append(dict(zip(TARGET_FIELDS, [
                SOURCE_ID, sha(stem), "FCT_" + hashlib.sha256(key.encode()).hexdigest()[:20], f"CELEX_{act}",
                ev["event_code"], ev["source_snapshot_sha256"], prov, cat, metric, num(value), unit, printed, period,
                y0 or "", y1 or "", ev["effective_date"], valid_to, ended_known, ev["public_known_date"], quote, row_note,
                "OJ_TEXT_AS_ADOPTED"])))
    return out


def inventory_rows(events, targets):
    counts = {}
    for t in targets:
        counts[t["event_code"]] = counts.get(t["event_code"], 0) + 1
    return [dict(act_code=e["event_code"], event_type=e["event_type"], target_rows=counts.get(e["event_code"], 0),
                 title=e["event_title"],
                 note="" if counts.get(e["event_code"]) else "Event only: Commission act amending the regulation; "
                 "its provisions are outside the normalized scope (Art. 1, 4(1a) and 8 figures of the base regulations)")
            for e in events]


def csv_text(rows, fields):
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


# ---------------------------------------------------------------- SQL loader
def literal(value):
    return "NULL" if value in ("", None) else "N'" + str(value).replace("'", "''") + "'"


def insert_check(table, keys, row, columns):
    where = " AND ".join(f"{k}={literal(row[k])}" for k in keys)

    def same_col(c):  # every loaded column reconciled; binary collation detects case or accent changes
        lit = literal(row[c])
        if c == "target_value":
            return f"(({c} IS NULL AND {lit} IS NULL) OR {c}=CAST({lit} AS decimal(18,4)))"
        style = 23 if c.endswith("_date") or c.startswith("wording_valid") else 0
        return f"(({c} IS NULL AND {lit} IS NULL) OR CONVERT(nvarchar(max),{c},{style}) COLLATE Latin1_General_BIN2={lit})"
    same = " AND ".join(same_col(c) for c in columns)
    return (f"IF NOT EXISTS (SELECT 1 FROM {table} WHERE {where})\n"
            f"  INSERT {table}({','.join(columns)}) VALUES({','.join(literal(row[c]) for c in columns)});\n"
            f"IF NOT EXISTS (SELECT 1 FROM {table} WHERE {where} AND {same})\n"
            f"  THROW 51000, 'Stored row differs from normalized file: {table} {row[keys[-1]]}', 1;\n")


def sql_text(events, targets):
    used = set()
    for e in events:
        used |= {e["source_snapshot_sha256"], e["date_evidence_sha256"], e["effective_evidence_sha256"]}
    for t in targets:
        used |= {t["source_snapshot_sha256"], t["event_snapshot_sha256"]}
    parts = ["-- Generated by normalize_eu_co2_standards.py from processed/ rows. Do not edit.\n"
             "SET XACT_ABORT ON;\nSET NOCOUNT ON;\nBEGIN TRANSACTION;\n",
             f"IF NOT EXISTS (SELECT 1 FROM wds.data_sources WHERE source_id='{SOURCE_ID}')\n"
             f"  INSERT wds.data_sources(source_id,category,dataset_slug,official_url) VALUES('{SOURCE_ID}',"
             f"'policies-and-incentives','eu-co2-standards',N'{OFFICIAL_URL}');\n"]
    for row in sorted(FILES.values(), key=lambda r: r["sha256"]):
        if row["sha256"] in used:
            used.discard(row["sha256"])
            parts.append(f"IF NOT EXISTS (SELECT 1 FROM wds.source_snapshots WHERE source_id='{SOURCE_ID}' AND snapshot_sha256='{row['sha256']}')\n"
                         f"  INSERT wds.source_snapshots(source_id,snapshot_sha256,raw_file_path,retrieved_at) VALUES('{SOURCE_ID}','{row['sha256']}',"
                         f"N'{REL_DIR}raw/{row['snapshot_file']}','{row['retrieved_at_utc'].rstrip('Z')}');\n")
    if used:
        raise ValueError("snapshot hashes without a manifest row: " + ", ".join(sorted(used)))
    for e in events:
        parts.append(insert_check("wds.policy_events", ["source_id", "source_snapshot_sha256", "event_code"], e, EVENT_FIELDS))
    for t in targets:
        parts.append(insert_check("wds.fleet_co2_targets", ["source_id", "source_snapshot_sha256", "target_id"], t, TARGET_FIELDS))
    for table, count in (("wds.policy_events", len(events)), ("wds.fleet_co2_targets", len(targets))):
        parts.append(f"IF (SELECT COUNT(*) FROM {table} WHERE source_id='{SOURCE_ID}')<>{count}\n"
                     f"  THROW 51001, 'Unexpected row count in {table}', 1;\n")
    parts.append(f"COMMIT;\nPRINT 'LOADED events={len(events)} targets={len(targets)}';\n")
    return "".join(parts)


def build():
    events = eu_events()
    targets = target_rows(events)
    inventory = inventory_rows(events, targets)
    return events, targets, inventory, {
        OUT / "eu_co2_events.csv": csv_text(events, EVENT_FIELDS),
        OUT / "eu_co2_fleet_targets.csv": csv_text(targets, TARGET_FIELDS),
        OUT / "act_inventory.csv": csv_text(inventory, list(inventory[0])),
        SQL_PATH: sql_text(events, targets),
    }


if __name__ == "__main__":
    events, targets, inventory, files = build()
    OUT.mkdir(exist_ok=True)
    for path, content in files.items():
        path.write_bytes(content.encode("utf-8"))
    print(f"events={len(events)} targets={len(targets)} inventory={len(inventory)}")
