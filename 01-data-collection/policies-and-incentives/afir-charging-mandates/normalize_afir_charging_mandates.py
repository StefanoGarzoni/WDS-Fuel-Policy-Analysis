"""S06: build processed/ CSVs and the SQL loader from the immutable raw snapshots (stdlib only).

Act dates are parsed from the snapshots (OJ headers, Cellar metadata, Normattiva act pages and amendment
notes). Obligations are transcribed below as (anchor, end phrase): the quote is cut from the snapshot text and
every value and date must literally occur inside the quote (or its lead-in). Nothing is imputed.
"""
import csv
import hashlib
import html
import io
import re
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW, OUT = HERE / "raw", HERE / "processed"
SQL_PATH = HERE / "load_afir_charging_mandates_sqlserver.sql"
SOURCE_ID = "POLICIES_AND_INCENTIVES__AFIR_CHARGING_MANDATES"
REL_DIR = "01-data-collection/policies-and-incentives/afir-charging-mandates/"
CELLAR = "http://publications.europa.eu/resource/celex/"
IT_MONTHS = ("gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre").split()
EN_MONTHS = ("January February March April May June July August September October November December").split()
IT_DATE = re.compile(r"(\d{1,2})\s*(?:°|º)?\s*(%s)\s+(\d{4})" % "|".join(IT_MONTHS), re.I)
EN_DATE = re.compile(r"(\d{1,2}) (%s) (\d{4})" % "|".join(EN_MONTHS))


def dates_in(text):
    """ISO dates written as '31 December 2025' or '31 dicembre 2020' in a text, in order of appearance."""
    found = [(m.start(), date(int(y), EN_MONTHS.index(mo) + 1, int(d))) for m in EN_DATE.finditer(text)
             for d, mo, y in [m.groups()]]
    found += [(m.start(), date(int(y), IT_MONTHS.index(mo.lower()) + 1, int(d))) for m in IT_DATE.finditer(text)
              for d, mo, y in [m.groups()]]
    return [d.isoformat() for _, d in sorted(found)]


def dmy(value):
    d, m, y = re.split(r"[./-]", value)
    return date(int(y), int(m), int(d)).isoformat()


def load_manifests():
    """All manifests; failed rows are kept apart (documented blocks), ok rows are re-hashed."""
    files, failed = {}, []
    for path in sorted(RAW.glob("SNAPSHOT_MANIFEST_*.csv")):
        with path.open(encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                if row["status"] != "ok":
                    failed.append(row)
                    continue
                if hashlib.sha256((RAW / row["snapshot_file"]).read_bytes()).hexdigest() != row["sha256"]:
                    raise ValueError("raw file changed: " + row["snapshot_file"])
                stem = Path(row["snapshot_file"]).stem if row["kind"] != "query" else Path(row["snapshot_file"]).name
                if stem in files:
                    raise ValueError("two snapshots named " + stem + ": add an explicit vintage choice")
                files[stem] = row
    return files, failed


FILES, FAILED = load_manifests()
_TEXT = {}


def text(stem):
    if stem not in _TEXT:
        data = (RAW / FILES[stem]["snapshot_file"]).read_bytes()
        body = data.decode("utf-8", "replace")
        body = re.sub(r"<(script|style|head)\b.*?</\1>|<!--.*?-->", " ", body, flags=re.S)
        _TEXT[stem] = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", body))).strip()
    return _TEXT[stem]


def plain(value):
    """Text without the Normattiva '(( ))' amendment marks, for comparing wordings across versions."""
    return re.sub(r"\s+", " ", re.sub(r"\(\(|\)\)", " ", value)).strip()


def sha(stem):
    return FILES[stem]["sha256"]


def cut(stem, anchor, end, after=None):
    """Quote from the first occurrence of anchor (after the `after` marker) to the first following `end`."""
    body = text(stem)
    start = 0
    if after:
        start = body.find(after)
        if start < 0:
            raise ValueError(f"{stem}: marker not found: {after}")
    i = body.find(anchor, start)
    if i < 0:
        raise ValueError(f"{stem}: anchor not found: {anchor}")
    j = body.find(end, i + len(anchor)) if end != anchor else i
    if j < 0:
        raise ValueError(f"{stem}: end not found after anchor: {end}")
    quote = body[i:j + len(end)]
    if len(quote) > 2600:
        raise ValueError(f"{stem}: quote too long ({len(quote)}): {anchor}")
    return quote


def sparql(name):
    with (RAW / FILES[f"eu_sparql_{name}.csv"[:-4]]["snapshot_file"]).open(encoding="utf-8", newline="") as handle:
        return [(r["celex"], r["k"], r["v"]) for r in csv.DictReader(handle)]


# ---------------------------------------------------------------- legal events
EU_ACTS = {  # celex: event_type
    "32014L0094": "eu_directive", "32018R0674": "eu_delegated_act", "32018R0732": "eu_implementing_act",
    "32019R1745": "eu_delegated_act", "32020R0858": "eu_implementing_act", "32021R1444": "eu_delegated_act",
    "32023R1804": "eu_regulation", "32025R0645": "eu_delegated_act", "32025R0655": "eu_implementing_act",
    "32025R0656": "eu_delegated_act", "32025R0671": "eu_delegated_act"}
IT_ACT_PAGES = {"IT_DL_83_2012": "it_DL_83_2012_act", "IT_L_134_2012": "it_L_134_2012_act",
                "IT_DLGS_257_2016": "it_DL_257_2016_act", "IT_DL_76_2020": "it_DL_76_2020_act",
                "IT_DLGS_199_2021": "it_DL_199_2021_act", "IT_DLGS_210_2021": "it_DL_210_2021_act"}
EVENT_FIELDS = ["source_id", "source_snapshot_sha256", "event_code", "event_type", "event_title", "event_url",
                "document_date", "announced_date", "enacted_date", "effective_date", "gazette_publication_date",
                "public_known_date", "public_date_basis", "date_evidence_sha256", "effective_evidence_sha256"]


def event(code, kind, title, stem, url, signed, effective, gazette, date_stem, effective_stem):
    return dict(zip(EVENT_FIELDS, [SOURCE_ID, sha(stem), code, kind, title, url, signed, "", signed, effective,
                                   gazette, gazette, "OFFICIAL_JOURNAL", sha(date_stem),
                                   sha(effective_stem) if effective else ""]))


def header_date(stem):
    """Publication date printed in the header of an Official Journal XHTML rendition (d.m.yyyy)."""
    found = re.search(r"\b(\d{1,2}\.\d{1,2}\.(?:19|20)\d\d)\b", text(stem)[:160])
    return dmy(found[1]) if found else ""


def entry_into_force(stem, gazette):
    """Entry-into-force date computed from the act's own rule and its publication date."""
    body = text(stem)
    if "twentieth day following" in body:
        return (date.fromisoformat(gazette) + timedelta(20)).isoformat()
    if "on the day following that of its publication" in body:
        return (date.fromisoformat(gazette) + timedelta(1)).isoformat()
    raise ValueError(f"{stem}: no entry-into-force rule recognised")


def eu_events():
    dates = {}
    for celex, key, value in sparql("dates"):
        dates.setdefault((celex, key), set()).add(value)
    journal = {c: v for c, _, v in sparql("oj")}
    out = []
    for celex, kind in EU_ACTS.items():
        stem = f"eu_{celex}"
        head = text(stem)[:1500]
        title = re.search(r"((?:COMMISSION )?(?:DELEGATED |IMPLEMENTING )?(?:REGULATION|DIRECTIVE) (?:\(EU\) )?[\w/]+ .*?)(?= \(Text with EEA relevance\)| THE EUROPEAN COMMISSION,)", head)[1].strip()
        signed = dates_in(title)[0]
        if dates[(celex, "document")] != {signed}:
            raise ValueError(f"{celex}: title date {signed} differs from Cellar document date")
        printed = header_date(stem)
        gazette = journal.get(celex) or printed
        if not gazette or (printed and printed != gazette):
            raise ValueError(f"{celex}: publication date {gazette} differs from the printed header {printed}")
        effective = entry_into_force(stem, gazette)
        if effective not in dates[(celex, "entry_into_force")]:
            raise ValueError(f"{celex}: computed entry into force {effective} is not among the Cellar dates")
        out.append(event(f"CELEX_{celex}", kind, title, stem, CELLAR + celex, signed, effective, gazette,
                         "eu_sparql_oj" if celex in journal else stem, stem))
    return out


def it_events():
    out = []
    for code, stem in IT_ACT_PAGES.items():
        body = text(stem)
        head = re.search(r"((?:DECRETO-LEGGE|DECRETO LEGISLATIVO|LEGGE) \d{1,2} (?:%s) \d{4}, n\. \d+)"
                         % "|".join(IT_MONTHS), body)[1]
        effective = dmy(re.search(r"Entrata in vigore del provvedimento: (\d{1,2}/\d{1,2}/\d{4})", body)[1])
        gazette = dmy(re.search(r"\(GU n\.\d+ del (\d\d-\d\d-\d{4})", body)[1])
        out.append(event(code, "it_act", head, stem, FILES[stem]["source_url"], dates_in(head)[0], effective,
                         gazette, stem, stem))
    return out


# ---------------------------------------------------------------- obligations
OBLIGATION_FIELDS = ["source_id", "source_snapshot_sha256", "obligation_id", "act_code", "event_code",
                     "event_snapshot_sha256", "jurisdiction", "territory", "provision", "obligation_type",
                     "addressee", "scope_code", "road_scope", "metric_code", "comparator", "target_value",
                     "target_unit", "target_text", "period_code", "deadline_date", "deadline_text",
                     "application_date", "wording_valid_from", "wording_valid_to", "public_known_date",
                     "quote_original", "condition_note", "quality_flag"]
SPECS = []


def add(act, stem, provision, otype, who, scope, road, quote, *, metric="NONE", cmp="", value="", unit="",
        vtext="", deadline="", dtext="", apply_="", lead=None, note="", flags="", setter=None, versions=None, check=None):
    SPECS.append(dict(act=act, stem=stem, provision=provision, otype=otype, who=who, scope=scope, road=road,
                      quote=quote, metric=metric, cmp=cmp, value=value, unit=unit, vtext=vtext, deadline=deadline,
                      dtext=dtext, apply_=apply_, lead=lead, note=note, flags=flags, setter=setter,
                      versions=versions, check=check))


def metrics(act, stem, provision, otype, who, scope, road, quote, rows, **kw):
    """One obligation row per metric that shares the same quote: rows = [(metric, cmp, value, unit, vtext)]."""
    for metric, cmp, value, unit, vtext in rows:
        add(act, stem, provision, otype, who, scope, road, quote, metric=metric, cmp=cmp, value=value, unit=unit,
            vtext=vtext, **kw)


AFIR, EUA = "eu_32023R1804", "CELEX_32023R1804"
A3 = "Article 3 Targets for recharging infrastructure dedicated to light-duty electric vehicles"
A4 = "Article 4 Targets for recharging infrastructure dedicated to heavy-duty electric vehicles"
A5 = "Article 5 Recharging infrastructure"
EU_FLAG = "OJ_TEXT_AS_ADOPTED"
KW, KM, PT = "kW", "km", "recharging points"
POOL = "POOL_POWER_OUTPUT"
LEAD31 = cut(AFIR, "To that end, Member States shall ensure that, at the end of each year, starting from 2024,",
             "are met cumulatively:", A3)

# ---- AFIR Art. 3: light-duty vehicles
add(EUA, AFIR, "Art. 3(1)(a)", "FLEET_POWER_TARGET", "MEMBER_STATE", "LDV_BEV_FLEET", "All publicly accessible recharging stations dedicated to light-duty vehicles in the Member State territory",
    cut(AFIR, "for each light-duty battery electric vehicle registered in their territory", "recharging stations; and", A3),
    metric="POWER_PER_VEHICLE", cmp="MIN", value="1.3", unit="kW per light-duty battery electric vehicle registered",
    vtext="1,3 kW", dtext="at the end of each year, starting from 2024", lead=LEAD31, flags=EU_FLAG)
add(EUA, AFIR, "Art. 3(1)(b)", "FLEET_POWER_TARGET", "MEMBER_STATE", "LDV_PHEV_FLEET", "All publicly accessible recharging stations dedicated to light-duty vehicles in the Member State territory",
    cut(AFIR, "for each light-duty plug-in hybrid vehicle registered in their territory", "recharging stations.", A3),
    metric="POWER_PER_VEHICLE", cmp="MIN", value="0.8", unit="kW per light-duty plug-in hybrid vehicle registered",
    vtext="0,80 kW", dtext="at the end of each year, starting from 2024", lead=LEAD31, flags=EU_FLAG)

LEAD34A = cut(AFIR, "along the TEN-T core road network, publicly accessible recharging pools dedicated to light-duty electric vehicles",
              "maximum distance of 60 km between them:", A3)
LEAD34B = cut(AFIR, "along the TEN-T comprehensive road network, publicly accessible recharging pools dedicated to light-duty electric vehicles",
              "maximum distance of 60 km between them:", A3)
CORE_L = ("LDV_CORE", "TEN-T core road network, each direction of travel, pools dedicated to light-duty electric vehicles")
COMP_L = ("LDV_COMPREHENSIVE", "TEN-T comprehensive road network, each direction of travel, pools dedicated to light-duty electric vehicles")


def ldv(prov, scope, lead, dl, quote_start, quote_end, pool, pool_t, count, count_t, share=None):
    quote = cut(AFIR, quote_start, quote_end, A3)
    rows = []
    if share:
        rows.append(("COVERAGE_SHARE_OF_NETWORK_LENGTH", "MIN", share[0], "% of the length of the TEN-T comprehensive road network", share[1]))
    rows += [(POOL, "MIN", pool, KW, pool_t), ("INDIVIDUAL_POINT_POWER", "MIN", "150", KW, "150 kW"),
             ("POINT_COUNT_AT_INDIVIDUAL_POWER", "MIN", count, PT, count_t), ("MAX_DISTANCE_BETWEEN_POOLS", "MAX", "60", KM, "60 km")]
    metrics(EUA, AFIR, prov, "NETWORK_POOL_TARGET", "MEMBER_STATE", scope[0], scope[1], quote, rows,
            deadline=dl[0], dtext=dl[1], lead=lead, flags=EU_FLAG)


ldv("Art. 3(4)(a)(i)", CORE_L, LEAD34A, ("2025-12-31", "by 31 December 2025"),
    "by 31 December 2025, each recharging pool offers a power output of at least 400 kW", "of at least 150 kW;", "400", "400 kW", "1", "at least one")
ldv("Art. 3(4)(a)(ii)", CORE_L, LEAD34A, ("2027-12-31", "by 31 December 2027"),
    "by 31 December 2027, each recharging pool offers a power output of at least 600 kW", "of at least 150 kW;", "600", "600 kW", "2", "at least two")
ldv("Art. 3(4)(b)(i)", COMP_L, LEAD34B, ("2027-12-31", "by 31 December 2027"),
    "by 31 December 2027, along at least 50 % of the length of the TEN-T comprehensive road network", "of at least 150 kW;", "300", "300 kW", "1", "at least one", share=("50", "50 %"))
ldv("Art. 3(4)(b)(ii)", COMP_L, LEAD34B, ("2030-12-31", "by 31 December 2030"),
    "by 31 December 2030, each recharging pool offers a power output of at least 300 kW", "of at least 150 kW;", "300", "300 kW", "1", "at least one")
ldv("Art. 3(4)(b)(iii)", COMP_L, LEAD34B, ("2035-12-31", "by 31 December 2035"),
    "by 31 December 2035, each recharging pool offers a power output of at least 600 kW", "of at least 150 kW.", "600", "600 kW", "2", "at least two")

# ---- AFIR Art. 4: heavy-duty vehicles
HDV_ALL = ("HDV_TENT", "TEN-T road network (core and comprehensive), each direction of travel, pools dedicated to heavy-duty electric vehicles")
HDV_CORE = ("HDV_CORE", "TEN-T core road network, each direction of travel, pools dedicated to heavy-duty electric vehicles")
HDV_COMP = ("HDV_COMPREHENSIVE", "TEN-T comprehensive road network, each direction of travel, pools dedicated to heavy-duty electric vehicles")
HDV_PARK = ("HDV_PARKING", "Each safe and secure parking area, stations dedicated to heavy-duty electric vehicles")
HDV_NODE = ("HDV_URBAN_NODE", "Each urban node, points dedicated to heavy-duty electric vehicles")
SHARE_T = "% of the length of the TEN-T road network"
D25, D27, D30 = ("2025-12-31", "by 31 December 2025"), ("2027-12-31", "by 31 December 2027"), ("2030-12-31", "by 31 December 2030")


def hdv(prov, scope, dl, quote, rows, lead=None):
    metrics(EUA, AFIR, prov, "NETWORK_POOL_TARGET", "MEMBER_STATE", scope[0], scope[1], quote, rows,
            deadline=dl[0], dtext=dl[1], lead=lead, flags=EU_FLAG)


hdv("Art. 4(1)(a)", HDV_ALL, D25, cut(AFIR, "by 31 December 2025, along at least 15 % of the length of the TEN-T road network", "of at least 350 kW;", A4),
    [("COVERAGE_SHARE_OF_NETWORK_LENGTH", "MIN", "15", SHARE_T, "15 %"), (POOL, "MIN", "1400", KW, "1 400 kW"),
     ("INDIVIDUAL_POINT_POWER", "MIN", "350", KW, "350 kW"), ("POINT_COUNT_AT_INDIVIDUAL_POWER", "MIN", "1", PT, "at least one")])
LEAD41B = cut(AFIR, "by 31 December 2027, along at least 50 % of the length of the TEN-T road network", "each recharging pool:", A4)
hdv("Art. 4(1)(b)", HDV_ALL, D27, LEAD41B, [("COVERAGE_SHARE_OF_NETWORK_LENGTH", "MIN", "50", SHARE_T, "50 %")])
hdv("Art. 4(1)(b)(i)", HDV_CORE, D27, cut(AFIR, "along the TEN-T core road network, offers a power output of at least 2 800 kW", "of at least 350 kW;", A4),
    [(POOL, "MIN", "2800", KW, "2 800 kW"), ("INDIVIDUAL_POINT_POWER", "MIN", "350", KW, "350 kW"),
     ("POINT_COUNT_AT_INDIVIDUAL_POWER", "MIN", "2", PT, "at least two")], lead=LEAD41B)
hdv("Art. 4(1)(b)(ii)", HDV_COMP, D27, cut(AFIR, "along the TEN-T comprehensive road network, offers a power output of at least 1 400 kW", "of at least 350 kW;", A4),
    [(POOL, "MIN", "1400", KW, "1 400 kW"), ("INDIVIDUAL_POINT_POWER", "MIN", "350", KW, "350 kW"),
     ("POINT_COUNT_AT_INDIVIDUAL_POWER", "MIN", "1", PT, "at least one")], lead=LEAD41B)
hdv("Art. 4(1)(c)", HDV_CORE, D30, cut(AFIR, "by 31 December 2030, along the TEN-T core road network", "of at least 350 kW;", A4),
    [("MAX_DISTANCE_BETWEEN_POOLS", "MAX", "60", KM, "60 km"), (POOL, "MIN", "3600", KW, "3 600 kW"),
     ("INDIVIDUAL_POINT_POWER", "MIN", "350", KW, "350 kW"), ("POINT_COUNT_AT_INDIVIDUAL_POWER", "MIN", "2", PT, "at least two")])
hdv("Art. 4(1)(d)", HDV_COMP, D30, cut(AFIR, "by 31 December 2030, along the TEN-T comprehensive road network", "of at least 350 kW;", A4),
    [("MAX_DISTANCE_BETWEEN_POOLS", "MAX", "100", KM, "100 km"), (POOL, "MIN", "1500", KW, "1 500 kW"),
     ("INDIVIDUAL_POINT_POWER", "MIN", "350", KW, "350 kW"), ("POINT_COUNT_AT_INDIVIDUAL_POWER", "MIN", "1", PT, "at least one")])
hdv("Art. 4(1)(e)", HDV_PARK, D27, cut(AFIR, "by 31 December 2027, in each safe and secure parking area", "of at least 100 kW are deployed;", A4),
    [("MIN_STATIONS_PER_AREA", "MIN", "2", "recharging stations per safe and secure parking area", "at least two"),
     ("INDIVIDUAL_STATION_POWER", "MIN", "100", KW, "100 kW")])
hdv("Art. 4(1)(f)", HDV_PARK, D30, cut(AFIR, "by 31 December 2030, in each safe and secure parking area", "of at least 100 kW are deployed;", A4),
    [("MIN_STATIONS_PER_AREA", "MIN", "4", "recharging stations per safe and secure parking area", "at least four"),
     ("INDIVIDUAL_STATION_POWER", "MIN", "100", KW, "100 kW")])
hdv("Art. 4(1)(g)", HDV_NODE, D25, cut(AFIR, "by 31 December 2025, in each urban node", "of at least 150 kW;", A4),
    [("AGGREGATED_POWER_OUTPUT", "MIN", "900", KW, "900 kW"), ("INDIVIDUAL_STATION_POWER", "MIN", "150", KW, "150 kW")])
hdv("Art. 4(1)(h)", HDV_NODE, D30, cut(AFIR, "by 31 December 2030, in each urban node", "of at least 150 kW.", A4),
    [("AGGREGATED_POWER_OUTPUT", "MIN", "1800", KW, "1 800 kW"), ("INDIVIDUAL_STATION_POWER", "MIN", "150", KW, "150 kW")])

# ---- AFIR Art. 5, 14, 15 (dated operator and Member State duties)
OP_PTS = "All publicly accessible recharging points operated by the operator"
add(EUA, AFIR, "Art. 5(1) second subparagraph", "AD_HOC_PAYMENT_INSTRUMENT", "OPERATOR", "ALL_PUBLIC_POINTS", "Publicly accessible recharging points deployed from the application date",
    cut(AFIR, "At publicly accessible recharging points deployed from 13 April 2024", "widely used in the Union.", A5),
    apply_="2024-04-13", flags=EU_FLAG, note="Payment terminals are listed in the following points (a) to (c); the 50 kW split in point (c) is not extracted.")
add(EUA, AFIR, "Art. 5(1) fourth subparagraph", "AD_HOC_PAYMENT_RETROFIT", "OPERATOR", "POINTS_GE_50KW_TENT_OR_PARKING", "Points of at least 50 kW on the TEN-T road network or on a safe and secure parking area, including points deployed before 13 April 2024",
    cut(AFIR, "From 1 January 2027, operators of recharging points shall ensure", "points (a) or (b).", A5),
    metric="POINT_POWER_THRESHOLD", cmp="MIN", value="50", unit=KW, vtext="50 kW", apply_="2027-01-01", flags=EU_FLAG)
add(EUA, AFIR, "Art. 5(7)", "DIGITAL_CONNECTION", "OPERATOR", "ALL_PUBLIC_POINTS", OP_PTS,
    cut(AFIR, "By 14 October 2024, operators of recharging points shall ensure", "digitally-connected recharging points.", A5),
    deadline="2024-10-14", dtext="By 14 October 2024", flags=EU_FLAG)
add(EUA, AFIR, "Art. 5(10)", "FIXED_CHARGING_CABLE", "OPERATOR", "DC_PUBLIC_POINTS", "All direct current publicly accessible recharging points operated by the operator",
    cut(AFIR, "By 14 April 2025, the operators of publicly accessible recharging points", "have a fixed recharging cable installed.", A5),
    deadline="2025-04-14", dtext="By 14 April 2025", flags=EU_FLAG)
add(EUA, AFIR, "Art. 14(1)", "NATIONAL_POLICY_FRAMEWORK_DRAFT", "MEMBER_STATE", "NATIONAL_POLICY_FRAMEWORK", "National policy framework for alternative fuels infrastructure",
    cut(AFIR, "By 31 December 2024, each Member State shall prepare and transmit to the Commission a draft national policy framework", "deployment of the relevant infrastructure.", "Article 14 National policy frameworks"),
    deadline="2024-12-31", dtext="By 31 December 2024", flags=EU_FLAG)
add(EUA, AFIR, "Art. 15(1)", "NATIONAL_PROGRESS_REPORT", "MEMBER_STATE", "NATIONAL_PROGRESS_REPORT", "National progress report on the national policy framework",
    cut(AFIR, "By 31 December 2027 and every two years thereafter, each Member State shall submit", "implementation of its national policy framework.", "Article 15 National reporting"),
    deadline="2027-12-31", dtext="By 31 December 2027 and every two years thereafter", flags=EU_FLAG,
    note="Recurring: only the first deadline is a date; the two-year repetition is in the deadline text.")

# ---- Directive 2014/94/EU
DIR, EUD = "eu_32014L0094", "CELEX_32014L0094"
add(EUD, DIR, "Art. 3(7)", "NATIONAL_POLICY_FRAMEWORK_NOTIFICATION", "MEMBER_STATE", "NATIONAL_POLICY_FRAMEWORK", "National policy framework for alternative fuels infrastructure",
    cut(DIR, "Member States shall notify their national policy frameworks to the Commission", "by 18 November 2016."),
    deadline="2016-11-18", dtext="by 18 November 2016", flags=EU_FLAG)
add(EUD, DIR, "Art. 4(1)", "PUBLIC_RECHARGING_POINTS_APPROPRIATE_NUMBER", "MEMBER_STATE", "PUBLIC_POINTS_URBAN", "Recharging points accessible to the public in urban/suburban agglomerations, other densely populated areas and networks determined by the Member States",
    cut(DIR, "Member States shall ensure, by means of their national policy frameworks, that an appropriate number of recharging points", "within networks determined by the Member States."),
    deadline="2020-12-31", dtext="by 31 December 2020", flags=EU_FLAG + ",NO_NUMERIC_TARGET")
add(EUD, DIR, "Art. 4(2)", "COMMISSION_ASSESSMENT_EXTRA_POINTS", "COMMISSION", "PUBLIC_POINTS_TENT_URBAN", "Recharging points accessible to the public on the TEN-T Core Network and in urban/suburban agglomerations",
    cut(DIR, "The Commission shall assess the application of the requirements in paragraph 1", "densely populated areas."),
    deadline="2025-12-31", dtext="by 31 December 2025", flags=EU_FLAG + ",NO_NUMERIC_TARGET",
    note="Addressed to the Commission (assessment and possible proposal); it is not a Member State target.")
add(EUD, DIR, "Art. 4(4)", "TECHNICAL_SPECIFICATION_APPLICATION", "MEMBER_STATE", "NEW_OR_RENEWED_POINTS", "Normal and high power recharging points deployed or renewed from the date",
    cut(DIR, "Member States shall ensure that normal power recharging points for electric vehicles", "in force at national level."),
    apply_="2017-11-18", flags=EU_FLAG)
add(EUD, DIR, "Art. 4(9)", "AD_HOC_RECHARGING", "MEMBER_STATE", "ALL_PUBLIC_POINTS", "All recharging points accessible to the public",
    cut(DIR, "All recharging points accessible to the public shall also provide for the possibility", "supplier or operator concerned."),
    flags=EU_FLAG)
add(EUD, DIR, "Art. 11(1)", "TRANSPOSITION_DEADLINE", "MEMBER_STATE", "TRANSPOSITION", "Laws, regulations and administrative provisions necessary to comply with the Directive",
    cut(DIR, "Member States shall bring into force the laws, regulations and administrative provisions", "by 18 November 2016."),
    deadline="2016-11-18", dtext="by 18 November 2016", flags=EU_FLAG)

# ---- Act-level application and repeal dates (separate from entry into force)
APPLY = "This Regulation shall enter into force on the twentieth day"
for celex, art, d in (("32023R1804", "Art. 26", "13 April 2024"), ("32018R0674", "Art. 5", "24 May 2020"),
                      ("32019R1745", "Art. 8", "12 November 2021"), ("32021R1444", "Art. 2", "26 September 2023"),
                      ("32025R0645", "Art. 2", "14 April 2025"), ("32025R0655", "Art. 5", "14 April 2025"),
                      ("32025R0656", "Art. 2", "8 January 2026"), ("32025R0671", "Art. 2", "14 April 2025")):
    add(f"CELEX_{celex}", f"eu_{celex}", art, "ACT_APPLICATION", "ALL", "ACT", "Act as a whole",
        cut(f"eu_{celex}", APPLY, f"from {d}."), apply_=dates_in(d)[0], flags=EU_FLAG,
        note="Application date is separate from the entry-into-force date of the act event.")
add("CELEX_32018R0732", "eu_32018R0732", "Art. 2 second subparagraph", "ACT_APPLICATION", "ALL", "ACT", "Act as a whole",
    cut("eu_32018R0732", "It shall apply from 24 months", "after its entry into force."), flags=EU_FLAG + ",RELATIVE_DATE_NOT_COMPUTED",
    note="Original wording: relative to entry into force; postponed by Implementing Regulation (EU) 2020/858.")
add("CELEX_32018R0732", "eu_32020R0858", "Art. 2 second subparagraph", "ACT_APPLICATION", "ALL", "ACT", "Act as a whole",
    cut("eu_32020R0858", "It shall apply from", "7 December 2020"), apply_="2020-12-07", flags=EU_FLAG,
    setter="CELEX_32020R0858", note="Article 1 of Implementing Regulation (EU) 2020/858 replaces the second subparagraph of Article 2 of Implementing Regulation (EU) 2018/732.")
for celex in ("32014L0094", "32019R1745", "32021R1444"):
    add(f"CELEX_{celex}", AFIR, "Art. 25(1)", "ACT_REPEAL", "ALL", "ACT", "Act as a whole",
        cut(AFIR, "Directive 2014/94/EU and Delegated Regulations (EU) 2019/1745 and (EU) 2021/1444 are repealed", "with effect from 13 April 2024.", "Article 25 Repeal"),
        apply_="2024-04-13", flags=EU_FLAG, setter=EUA, note="One quote repeals three acts; one row per repealed act.")
add("CELEX_32018R0674", "eu_32019R1745", "Art. 7", "ACT_REPEAL", "ALL", "ACT", "Act as a whole",
    cut("eu_32019R1745", "Commission Delegated Regulation (EU) 2018/674 is", "repealed."),
    flags=EU_FLAG + ",NO_DATE_STATED", setter="CELEX_32019R1745",
    note="The text states no repeal date; the provider metadata give an end of validity of 2021-11-11 (AFIR-006).")

# ---- Italy
IT_FLAG = "NON_AUTHENTIC_CONSOLIDATED_TEXT"
S257 = "it_DL_257_2016_f0_a4_s1_p0_v"
add("IT_DLGS_257_2016", S257 + "1", "art. 4 c. 1", "PUBLIC_RECHARGING_POINTS_APPROPRIATE_NUMBER", "STATE", "PUBLIC_POINTS_URBAN", "Public recharging points in urban and suburban agglomerations, other densely populated areas and other networks",
    cut(S257 + "1", "1. Entro il 31 dicembre 2020, è realizzato un numero adeguato di punti di ricarica", "ambiti individuati progressivamente:"),
    deadline="2020-12-31", dtext="Entro il 31 dicembre 2020", flags=IT_FLAG + ",NO_NUMERIC_TARGET", versions="v1v2",
    note="Implements Directive 2014/94/EU art. 4(1) (article heading cites art. 4 paragraphs 1, 3 to 12).")
add("IT_DLGS_257_2016", S257 + "1", "art. 4 c. 5", "TECHNICAL_SPECIFICATION_APPLICATION", "STATE", "NEW_OR_RENEWED_POINTS", "Standard and high power recharging points introduced or renewed from the date",
    cut(S257 + "1", "5. I punti di ricarica di potenza standard per i veicoli elettrici", "all'allegato I, punto 1.2."),
    apply_="2017-11-18", flags=IT_FLAG, versions="v1v2", note="Implements Directive 2014/94/EU art. 4(4).")
add("IT_DLGS_257_2016", S257 + "1", "art. 4 c. 10", "AD_HOC_RECHARGING", "OPERATOR", "ALL_PUBLIC_POINTS", "All public recharging points",
    cut(S257 + "1", "10. Tutti i punti di ricarica accessibili al pubblico prevedono anche modalità di ricarica specifiche", "usufruire del servizio di ricarica."),
    flags=IT_FLAG, versions="v1v2", note="Implements Directive 2014/94/EU art. 4(9).")
add("IT_DLGS_257_2016", S257 + "2", "art. 4 c. 13-bis", "DSO_CONNECTION_RULES", "ARERA", "ALL_POINTS", "Public and private recharging points",
    cut(S257 + "2", "13-bis. L'ARERA, entro nove mesi dall'entrata in vigore del presente comma", "rete di distribuzione dell'energia elettrica."),
    metric="RELATIVE_DEADLINE", cmp="MAX", value="9", unit="months from entry into force of the comma", vtext="nove mesi",
    dtext="entro nove mesi dall'entrata in vigore del presente comma", flags=IT_FLAG + ",RELATIVE_DEADLINE_NOT_COMPUTED",
    setter="IT_DLGS_210_2021", versions="v2")
add("IT_DLGS_257_2016", S257 + "2", "art. 4 c. 13-ter", "DSO_OWNERSHIP_PROHIBITION", "DSO", "ALL_POINTS", "Recharging points for electric vehicles",
    cut(S257 + "2", "13-ter. I gestori dei sistemi di distribuzione di energia elettrica non possono possedere", "ad uso esclusivamente proprio."),
    flags=IT_FLAG, setter="IT_DLGS_210_2021", versions="v2")
S83 = "it_DL_83_2012_f0_a17_s7_p0_v"
add("IT_DL_83_2012", S83 + "1", "art. 17-septies c. 1", "NATIONAL_PLAN_APPROVAL", "STATE", "PNIRE", "National infrastructure plan for recharging electric vehicles (PNIRE)",
    cut(S83 + "1", "1. Al fine di garantire in tutto il territorio nazionale i livelli minimi uniformi", "è approvato il Piano nazionale infrastrutturale per la ricarica dei veicoli alimentati ad energia elettrica,"),
    metric="RELATIVE_DEADLINE", cmp="MAX", value="6", unit="months from entry into force of the conversion law", vtext="sei mesi",
    dtext="entro sei mesi dalla data di entrata in vigore della legge di conversione del presente decreto",
    flags=IT_FLAG + ",RELATIVE_DEADLINE_NOT_COMPUTED", setter="IT_L_134_2012", versions="v1v2v3v4",
    note="The plan texts themselves (DPCM) are not acquired (AFIR-IT-002), so no plan target is stored.")
add("IT_DL_83_2012", S83 + "1", "art. 17-septies c. 2", "NATIONAL_PLAN_UPDATE", "STATE", "PNIRE", "National infrastructure plan for recharging electric vehicles (PNIRE)",
    cut(S83 + "1", "2. Il Piano nazionale è aggiornato entro il 30 giugno di ogni anno", "procedura di cui al comma 1."),
    dtext="entro il 30 giugno di ogni anno", flags=IT_FLAG + ",WORDING_REPEALED", setter="IT_L_134_2012", versions="v1",
    note="Recurring annual deadline, no single date. Repealed by D.Lgs. 257/2016 art. 21 c. 1 from the next article version.")
S76 = "it_DL_76_2020_f0_a57_s1_p0_v"
add("IT_DL_76_2020", S76 + "1", "art. 57 c. 6", "MUNICIPAL_POINT_DENSITY_TARGET", "MUNICIPALITY", "MUNICIPAL_PLAN", "Public-access recharging infrastructure in each municipality",
    cut(S76 + "1", "6. Con propri provvedimenti, adottati in conformità ai rispettivi ordinamenti, i comuni, ai sensi dell' articolo 7", "ogni 1.000 abitanti."),
    metric="POINT_DENSITY", cmp="MIN", value="1", unit="recharging point per 1,000 inhabitants", vtext="almeno un punto di ricarica ogni 1.000 abitanti",
    dtext="entro sei mesi dalla data di entrata in vigore del presente decreto", flags=IT_FLAG + ",WORDING_REPLACED,RELATIVE_DEADLINE_NOT_COMPUTED",
    versions="v1v2v3v4", note="Where possible (\"ove possibile\"). The six-month deadline is relative to entry into force of the decree.",
    check="prevedendo, ove possibile, l'installazione di almeno un punto di ricarica ogni 1.000 abitanti.")
add("IT_DL_76_2020", S76 + "1", "art. 57 c. 12", "ARERA_TARIFF_MEASURES", "ARERA", "EV_CHARGING_TARIFFS", "Electricity supply for vehicle charging",
    cut(S76 + "1", "12. L'Autorità di regolazione per energia reti e ambiente (ARERA), entro centottanta giorni", "clienti domestici residenti."),
    metric="RELATIVE_DEADLINE", cmp="MAX", value="180", unit="days from entry into force of the decree", vtext="centottanta giorni",
    dtext="entro centottanta giorni decorrenti dalla data di entrata in vigore del presente decreto",
    flags=IT_FLAG + ",WORDING_REPLACED,RELATIVE_DEADLINE_NOT_COMPUTED", versions="v1v2v3v4",
    check="entro centottanta giorni decorrenti dalla data di entrata in vigore del presente decreto")
add("IT_DL_76_2020", S76 + "5", "art. 57 c. 7", "MUNICIPAL_POINT_DENSITY_TARGET", "MUNICIPALITY", "MUNICIPAL_PLAN", "Public-access recharging infrastructure in each municipality or aggregation of municipalities",
    cut(S76 + "5", "7. Con propri provvedimenti, adottati in conformità ai rispettivi ordinamenti, i comuni disciplinano la programmazione", "in ambito privato."),
    metric="POINT_DENSITY", cmp="MIN", value="1", unit="recharging point per 6 registered electric vehicles without an available point in the declared zone", vtext="almeno un punto di ricarica ogni sei veicoli elettrici",
    flags=IT_FLAG, setter="IT_DLGS_199_2021", versions="v5v6v7v8v9", note="Optional (\"possono prevedere\"), where technically possible, for vehicles whose owner declared no private access.",
    check="almeno un punto di ricarica ogni sei veicoli elettrici immatricolati")
add("IT_DL_76_2020", S76 + "5", "art. 57 c. 12", "ARERA_TARIFF_MEASURES", "ARERA", "EV_CHARGING_TARIFFS", "Electricity supply for vehicle charging",
    cut(S76 + "5", "12. L'ARERA, entro 180 giorni dalla data di entrata in vigore della presente disposizione", "destinata alla ricarica."),
    metric="RELATIVE_DEADLINE", cmp="MAX", value="180", unit="days from entry into force of the provision", vtext="180 giorni",
    dtext="entro 180 giorni dalla data di entrata in vigore della presente disposizione",
    flags=IT_FLAG + ",RELATIVE_DEADLINE_NOT_COMPUTED", setter="IT_DLGS_199_2021", versions="v5v6v7v8v9",
    check="ARERA, entro 180 giorni dalla data di entrata in vigore della presente disposizione")


def version_dates(stem):
    body = text(stem)
    start = dmy(re.search(r"Testo in vigore dal: (\d{1,2}-\d{1,2}-\d{4})", body)[1])
    end = re.search(r"(?<![a-z])al: (\d{1,2}-\d{1,2}-\d{4})", body[:400])
    return start, dmy(end[1]) if end else ""


def known_date(setter, by_code, stem):
    """Gazzetta date of the act that set the wording; for Italian wording it must be named in the version's note."""
    return by_code[setter]["gazette_publication_date"]


def obligation_rows(events):
    by_code = {e["event_code"]: e for e in events}
    rows = []
    for spec in SPECS:
        italian = spec["act"].startswith("IT_")
        setter = spec["setter"] or spec["act"]
        if setter not in by_code or spec["act"] not in by_code:
            raise ValueError(f"unknown event for {spec['provision']}")
        stem, quote = spec["stem"], spec["quote"]
        scope_text = quote + " " + (spec["lead"] or "")
        if spec["vtext"] and spec["vtext"] not in scope_text:
            raise ValueError(f"{stem} {spec['provision']}: value text not in quote: {spec['vtext']}")
        if spec["dtext"] and spec["dtext"] not in scope_text:
            raise ValueError(f"{stem} {spec['provision']}: deadline text not in quote: {spec['dtext']}")
        for field, key in (("deadline", "deadline"), ("apply_", "application")):
            if spec[field] and spec[field] not in dates_in(scope_text):
                raise ValueError(f"{stem} {spec['provision']}: {key} date {spec[field]} not written in quote")
        valid_from = valid_to = ""
        if italian:
            first = int(spec["versions"].split("v")[1])
            run = [int(v) for v in spec["versions"].split("v")[1:]]
            prefix = stem.rsplit("v", 1)[0] + "v"
            if first != int(stem.rsplit("v", 1)[1]) or run != list(range(first, first + len(run))):
                raise ValueError(f"{stem}: version list is not a run starting at the quoted version")
            phrase = plain(spec.get("check") or quote)
            for v in run:
                if phrase not in plain(text(prefix + str(v))):
                    raise ValueError(f"{prefix}{v}: wording of {spec['provision']} not present")
            nxt = prefix + str(run[-1] + 1)
            if nxt in FILES and phrase in plain(text(nxt)):
                raise ValueError(f"{nxt}: wording continues beyond the listed versions")
            valid_from = version_dates(stem)[0]
            valid_to = version_dates(prefix + str(run[-1]))[1]
        note = spec["note"]
        if spec["lead"]:
            note = (note + " " if note else "") + "Lead-in: " + spec["lead"]
        period = ("D" + spec["deadline"].replace("-", "")) if spec["deadline"] else \
                 ("A" + spec["apply_"].replace("-", "")) if spec["apply_"] else "NONE"
        row = dict.fromkeys(OBLIGATION_FIELDS, "")
        row.update(source_id=SOURCE_ID, source_snapshot_sha256=sha(stem), act_code=spec["act"], event_code=setter,
                   event_snapshot_sha256=by_code[setter]["source_snapshot_sha256"],
                   jurisdiction="IT" if italian else "EU", territory="Italy" if italian else "EU Member States",
                   provision=spec["provision"], obligation_type=spec["otype"], addressee=spec["who"],
                   scope_code=spec["scope"], road_scope=spec["road"], metric_code=spec["metric"],
                   comparator=spec["cmp"], target_value=spec["value"], target_unit=spec["unit"],
                   target_text=spec["vtext"] if spec["metric"] != "NONE" else "", period_code=period,
                   deadline_date=spec["deadline"], deadline_text=spec["dtext"], application_date=spec["apply_"],
                   wording_valid_from=valid_from, wording_valid_to=valid_to,
                   public_known_date=known_date(setter, by_code, stem), quote_original=quote,
                   condition_note=note, quality_flag=spec["flags"])
        if len(note) > 2048:
            raise ValueError("condition_note too long: " + spec["provision"])
        identity = [row[k] for k in ("act_code", "provision", "obligation_type", "scope_code", "metric_code",
                                     "period_code", "event_code")]
        row["obligation_id"] = "OBL_" + hashlib.sha256("|".join(identity).encode()).hexdigest()[:20]
        rows.append(row)
    return rows


# ---------------------------------------------------------------- inventory
EXCLUDED_PROVISIONS = [
    ("CELEX_32023R1804", "Art. 3(2)-(3), 3(5)-(9)", "Request procedure, calculation rules and derogations (traffic thresholds of 8 500 and 3 000 vehicles): conditions on the extracted targets, not targets"),
    ("CELEX_32023R1804", "Art. 4(2)-(6)", "Calculation rules and derogations for heavy-duty pools (2 000 and 800 vehicle thresholds)"),
    ("CELEX_32023R1804", "Art. 5(1) point (c), 5(2)-(6), 5(8), 5(9), 5(11)", "Payment device details, pricing transparency, smart charging (two different 'after' dates) and signposting: qualitative or needing several dated sub-rows; not extracted in this version"),
    ("CELEX_32023R1804", "Art. 6-9, 10-12", "Hydrogen, shore-side electricity, liquefied methane and aircraft supply: not road electric charging"),
    ("CELEX_32023R1804", "Art. 20-21 and Annexes", "Data and technical-specification duties: handled by the delegated and implementing acts"),
    ("CELEX_32014L0094", "Art. 4(5)-(6)", "Shore-side electricity for ships: not road electric charging"),
    ("CELEX_32014L0094", "Art. 4(7), 4(8), 4(10)-(14)", "Metering, supplier choice, price transparency, DSO cooperation, standards: no number or date"),
    ("CELEX_32018R0674", "all provisions", "Technical specifications (L-category recharging points, shore-side electricity): act-level dates only"),
    ("CELEX_32019R1745", "all provisions", "Technical specifications: act-level dates only"),
    ("CELEX_32021R1444", "all provisions", "Standards for electric-bus recharging points: act-level dates only"),
    ("CELEX_32018R0732", "all provisions", "Unit price comparison methodology: act-level dates only"),
    ("CELEX_32025R0645", "all provisions", "Common API technical requirements: act-level dates only"),
    ("CELEX_32025R0655", "all provisions", "Data availability and accessibility specifications: act-level dates only"),
    ("CELEX_32025R0656", "all provisions", "Standards for wireless charging, electric road systems, vehicle-to-grid and hydrogen: act-level dates only"),
    ("CELEX_32025R0671", "all provisions", "Additional data types: act-level dates only"),
    ("IT_DLGS_257_2016", "art. 3, art. 4 c. 2-4, 6, 8-9, 11-13", "Quadro Strategico Nazionale description, designation of areas, optional measures, metering, operator status and price criteria: no number or date to extract"),
    ("IT_DLGS_257_2016", "art. 4 c. 7", "Shore-side electricity for ships (31 December 2025): not road electric charging"),
    ("IT_DLGS_257_2016", "art. 6 and other articles", "Natural gas, LNG, hydrogen and LPG provisions: not electric charging"),
    ("IT_DL_83_2012", "art. 17-septies c. 8-10", "PNIRE funding amounts (EUR 20 million for 2013, 15 million for 2014 and 2015): grants belong to charging-grants"),
    ("IT_DL_83_2012", "art. 17-bis to 17-sexies", "Definitions, regional legislation, standardisation, building simplification and urban planning: no charging target with number or date"),
    ("IT_DL_76_2020", "art. 57 other commi", "Authorisation procedure, fees, platform and definitions: no number or date for a charging target"),
    ("IT_DLGS_199_2021", "art. 45 c. 3", "Platform operation within 90 days: not a charging target"),
    ("IT_DL_133_2014", "art. 39", "Acquired act contains no 'ricarica' string (checked in S05): excluded (AFIR-IT-005)"),
    ("IT_DL_50_2017", "art. 52-bis", "Inserted art. 17-septies c. 4 letter a-bis (interoperability parameters): no number or date"),
    ("IT_L_178_2020", "art. 1 c. 725-727", "Act page only: article 1 not acquired"),
    ("IT_PNIRE_DPCM", "DPCM 2014-09-26 and 2016-04-18", "Not acquired: only the Gazzetta Ufficiale carries them and its reuse terms are unverified (AFIR-IT-002)"),
]
ACQUIRED_ONLY = [  # acquired acts without an event row
    ("IT_L_164_2014", "it_L_164_2014_act", "Conversion law of DL 133/2014: acquired for relevance check only"),
    ("IT_DL_133_2014", "it_DL_133_2014_act", "Decree-law, art. 39 acquired; no charging provision (AFIR-IT-005)"),
    ("IT_DL_50_2017", "it_DL_50_2017_act", "Decree-law, art. 52-bis acquired; no number or date"),
    ("IT_L_96_2017", "it_L_96_2017_act", "Conversion law of DL 50/2017"),
    ("IT_L_178_2020", "it_L_178_2020_act", "Budget law 2021: act page only"),
]


def inventory_rows(events, obligations):
    counts = {}
    for r in obligations:
        counts[r["act_code"]] = counts.get(r["act_code"], 0) + 1
    out = []
    for e in events:
        code = e["event_code"]
        out.append(dict(kind="act", act_code=code, jurisdiction="IT" if code.startswith("IT_") else "EU", event_row="yes",
                        obligation_rows=counts.get(code, 0), title=e["event_title"], note=""))
    for code, stem, note in ACQUIRED_ONLY:
        out.append(dict(kind="act", act_code=code, jurisdiction="IT", event_row="no", obligation_rows=0,
                        title=stem, note=note))
    for code, prov, reason in EXCLUDED_PROVISIONS:
        out.append(dict(kind="excluded_provision", act_code=code, jurisdiction="IT" if code.startswith("IT_") else "EU",
                        event_row="", obligation_rows=0, title=prov, note=reason))
    return out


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
    # reconcile every loaded column; binary collation so that case or accent changes are detected
    def same_col(c):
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


def sql_text(events, obligations):
    used = {e["source_snapshot_sha256"] for e in events}
    for e in events:
        used |= {e["date_evidence_sha256"], e["effective_evidence_sha256"]}
    for r in obligations:
        used |= {r["source_snapshot_sha256"], r["event_snapshot_sha256"]}
    used.discard("")
    parts = ["-- Generated by normalize_afir_charging_mandates.py from processed/ rows. Do not edit.\n"
             "SET XACT_ABORT ON;\nSET NOCOUNT ON;\nBEGIN TRANSACTION;\n",
             f"IF NOT EXISTS (SELECT 1 FROM wds.data_sources WHERE source_id='{SOURCE_ID}')\n"
             f"  INSERT wds.data_sources(source_id,category,dataset_slug,official_url) VALUES('{SOURCE_ID}',"
             "'policies-and-incentives','afir-charging-mandates',N'https://eur-lex.europa.eu/eli/reg/2023/1804/oj/eng');\n"]
    for row in sorted(FILES.values(), key=lambda r: (r["sha256"], r["snapshot_file"])):
        if row["sha256"] in used:
            used.discard(row["sha256"])
            stamp = row["retrieved_at_utc"].rstrip("Z")
            parts.append(f"IF NOT EXISTS (SELECT 1 FROM wds.source_snapshots WHERE source_id='{SOURCE_ID}' AND snapshot_sha256='{row['sha256']}')\n"
                         f"  INSERT wds.source_snapshots(source_id,snapshot_sha256,raw_file_path,retrieved_at) VALUES('{SOURCE_ID}','{row['sha256']}',"
                         f"N'{REL_DIR}raw/{row['snapshot_file']}','{stamp}');\n")
    if used:
        raise ValueError("snapshot hashes without a manifest row: " + ", ".join(sorted(used)))
    for e in events:
        parts.append(insert_check("wds.policy_events", ["source_id", "source_snapshot_sha256", "event_code"], e, EVENT_FIELDS))
    for r in obligations:
        parts.append(insert_check("wds.charging_obligations", ["source_id", "source_snapshot_sha256", "obligation_id"], r, OBLIGATION_FIELDS))
    for table, count in (("wds.policy_events", len(events)), ("wds.charging_obligations", len(obligations))):
        parts.append(f"IF (SELECT COUNT(*) FROM {table} WHERE source_id='{SOURCE_ID}')<>{count}\n"
                     f"  THROW 51001, 'Unexpected row count in {table}', 1;\n")
    parts.append(f"COMMIT;\nPRINT 'LOADED events={len(events)} obligations={len(obligations)}';\n")
    return "".join(parts)


def build():
    events = eu_events() + it_events()
    obligations = obligation_rows(events)
    inventory = inventory_rows(events, obligations)
    files = {
        OUT / "afir_events.csv": csv_text(events, EVENT_FIELDS),
        OUT / "afir_obligations.csv": csv_text(obligations, OBLIGATION_FIELDS),
        OUT / "act_inventory.csv": csv_text(inventory, list(inventory[0])),
        SQL_PATH: sql_text(events, obligations),
    }
    return events, obligations, inventory, files


if __name__ == "__main__":
    events, obligations, inventory, files = build()
    OUT.mkdir(exist_ok=True)
    for path, content in files.items():
        path.write_bytes(content.encode("utf-8"))
    print(f"events={len(events)} obligations={len(obligations)} inventory={len(inventory)}")
