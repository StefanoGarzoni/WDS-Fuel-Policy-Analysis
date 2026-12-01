"""S06: build processed/ CSVs and the SQL loader from the immutable raw snapshots (stdlib only).

Act dates are parsed from the snapshots (Cellar metadata, OJ headers, Normattiva pages and
amendment notes). Obligations are transcribed below as (anchor, end phrase): the quote is cut
from the snapshot text, and every application date and share must be literally inside it.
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
SQL_PATH = HERE / "load_environmental_regulations_sqlserver.sql"
SOURCE_ID = "POLICIES_AND_INCENTIVES__ENVIRONMENTAL_REGULATIONS"
REL_DIR = "01-data-collection/policies-and-incentives/environmental-regulations/"
MONTHS = ("gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre "
          "novembre dicembre").split()
IT_DATE = re.compile(r"(\d{1,2})\s*(?:°|º|o\b)?\s*(%s)\s+(\d{4})" % "|".join(MONTHS), re.I)


def it_dates(text):
    return [date(int(y), MONTHS.index(m.lower()) + 1, int(d)).isoformat() for d, m, y in IT_DATE.findall(text)]


def dmy(value):
    d, m, y = re.split(r"[./-]", value)
    return date(int(y), int(m), int(d)).isoformat()


def load_manifests():
    rows = []
    for path in sorted(RAW.glob("SNAPSHOT_MANIFEST_*.csv")):
        with path.open(encoding="utf-8", newline="") as handle:
            rows += list(csv.DictReader(handle))
    files = {}
    for row in rows:
        if row["status"] != "ok":
            raise ValueError("failed snapshot in manifest: " + row["source_url"])
        if hashlib.sha256((RAW / row["snapshot_file"]).read_bytes()).hexdigest() != row["sha256"]:
            raise ValueError("raw file changed: " + row["snapshot_file"])
        stem = Path(row["snapshot_file"]).stem if row["kind"] != "query" else Path(row["snapshot_file"]).name
        if stem in files:
            raise ValueError("two snapshots named " + stem + ": add an explicit vintage choice")
        files[stem] = row
    return files


FILES = load_manifests()
_TEXT = {}


def text(stem):
    if stem not in _TEXT:
        data = (RAW / FILES[stem]["snapshot_file"]).read_bytes()
        try:
            body = data.decode("utf-8")
        except UnicodeDecodeError:
            body = data.decode("cp1252")
        body = re.sub(r"<(script|style|head)\b.*?</\1>|<!--.*?-->", " ", body, flags=re.S)
        _TEXT[stem] = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", body))).strip()
    return _TEXT[stem]


def sha(stem):
    return FILES[stem]["sha256"]


def cut(stem, anchor, end):
    """Quote from the first occurrence of anchor to the first following occurrence of end."""
    body = text(stem)
    i = body.find(anchor)
    if i < 0:
        raise ValueError(f"{stem}: anchor not found: {anchor}")
    j = body.find(end, i + len(anchor) if end != anchor else i)
    if j < 0:
        raise ValueError(f"{stem}: end not found after anchor: {end}")
    quote = body[i:j + len(end)]
    if len(quote) > 2600:
        raise ValueError(f"{stem}: quote too long ({len(quote)}): {anchor}")
    return quote


def sparql(name):
    with (RAW / FILES[f"eu_sparql_{name}"]["snapshot_file"]).open(encoding="utf-8", newline="") as handle:
        return [(r["celex"], r["k"], r["v"]) for r in csv.DictReader(handle)]


# ---------------------------------------------------------------- legal events
EU_BASE = ("31970L0220 31988L0077 31991L0441 31991L0542 31994L0012 31997L0024 31998L0069 31999L0096 "
           "32005L0055 32007R0715 32009L0033 32009R0595 32013R0168 32019L1161 32024R1257").split()
EU_CHECKED = ["32026R1214", "32026R1216"]
CELLAR = "http://publications.europa.eu/resource/celex/"
IT_ACT_PAGES = {"IT_L_190_2014": "it_L_190_2014_act", "IT_DL_121_2021": "it_DL_121_2021_act",
                "IT_DLGS_187_2021": "it_DL_187_2021_act", "IT_DL_121_2023": "it_DL_121_2023_act",
                "IT_DL_167_2026": "it_DL_167_2026_act", "IT_L_210_2026": "it_L_210_2026_act"}
KINDS = {"DECRETO-LEGGE": "DL", "LEGGE": "L", "L.": "L", "DECRETO LEGISLATIVO": "DLGS"}
# the lookbehind stops "D.L. <date>, n. X" (a decree-law) from also being read as law "L. ... n. X"
NOTE = re.compile(r"(?<![.\w])(DECRETO-LEGGE|DECRETO LEGISLATIVO|LEGGE|L\.) (\d{1,2}°? (?:%s) \d{4}) ?, n\. ?(\d+),? ?"
                  r"\(in (?:SO n\. ?\d+, relativo alla )?G\.U\. (\d\d/\d\d/\d{4})" % "|".join(MONTHS))
# article versions whose amendment note names the act(s) that set that wording
SETTER_PAGES = ([f"it_DL_121_2023_art1_s0_v{v}_updates" for v in (2, 3, 4, 5)]
                + [f"it_DL_121_2021_art4_s0_v{v}_updates" for v in (2, 3, 4, 5, 6, 7)]
                + ["it_L_190_2014_art1_s3_v45_updates"])


def noted_acts(stem):
    """(event_code, title, signature date, gazette date) for every act an amendment note names."""
    body = text(stem)
    body = body[body.find("Aggiornamenti all'articolo"):]
    out = {}
    for kind, signed, number, gazette in NOTE.findall(body):
        day = it_dates(signed)[0]
        name = {"L.": "LEGGE"}.get(kind, kind)
        out[f"IT_{KINDS[kind]}_{number}_{day[:4]}"] = (f"{name} {signed}, n. {number}", day, dmy(gazette))
    return out


EVENT_FIELDS = ["source_id", "source_snapshot_sha256", "event_code", "event_type", "event_title", "event_url",
                "document_date", "announced_date", "enacted_date", "effective_date", "gazette_publication_date",
                "public_known_date", "public_date_basis", "date_evidence_sha256", "effective_evidence_sha256"]


def event(code, kind, title, stem, url, signed, effective, gazette, date_stem, effective_stem):
    return dict(zip(EVENT_FIELDS, [SOURCE_ID, sha(stem), code, kind, title, url, signed, "", signed, effective,
                                   gazette, gazette, "OFFICIAL_JOURNAL", sha(date_stem),
                                   sha(effective_stem) if effective else ""]))


def header_date(stem):
    """Publication date printed at the top of an Official Journal XHTML rendition, if any."""
    found = re.search(r"\b(\d{1,2}\.\d{1,2}\.(?:19|20)\d\d)\b", text(stem)[:120])
    return dmy(found[1]) if found else ""


def eu_events():
    dates = {}
    for celex, key, value in sparql("dates"):
        dates.setdefault((celex, key), set()).add(value)
    journal = {c: v for c, _, v in sparql("oj")}
    out = []
    for celex in EU_BASE + EU_CHECKED:
        stem = f"eu_{celex}"
        title = re.search(r"((?:REGOLAMENTO|DIRETTIVA|Direttiva|Regolamento)\b[^;]{0,220}? del \d{1,2}"
                          r"\s*(?:°|º|o\b)?\s*(?:%s) \d{4})" % "|".join(MONTHS), text(stem))[1]
        signed = it_dates(title)[-1]
        if celex in EU_BASE:
            if dates[(celex, "document")] != {signed}:
                raise ValueError(f"{celex}: title date {signed} differs from Cellar document date")
            printed = header_date(stem)
            gazette = journal.get(celex) or printed
            if not gazette or (printed and printed != gazette):
                raise ValueError(f"{celex}: publication date {gazette} differs from the printed header {printed}")
            # Cellar lists application dates under the same property; entry into force is the earliest.
            effective, effective_stem = min(dates[(celex, "entry_into_force")]), "eu_sparql_dates"
            out.append(event(f"CELEX_{celex}", "eu_act_adopted", title, stem, CELLAR + celex, signed,
                             effective, gazette, "eu_sparql_oj" if celex in journal else stem, effective_stem))
        else:
            gazette = header_date(stem)
            out.append(event(f"CELEX_{celex}", "eu_amendment_checked", title, stem, CELLAR + celex, signed,
                             "", gazette, stem, None))
    return out


def it_events():
    out = {}
    for code, stem in IT_ACT_PAGES.items():
        body = text(stem)
        head = re.search(r"((?:DECRETO-LEGGE|DECRETO LEGISLATIVO|LEGGE) \d{1,2} (?:%s) \d{4}, n\. \d+)"
                         % "|".join(MONTHS), body)[1]
        effective = dmy(re.search(r"Entrata in vigore del provvedimento: (\d{1,2}/\d{1,2}/\d{4})", body)[1])
        gazette = dmy(re.search(r"\(GU n\.\d+ del (\d\d-\d\d-\d{4})", body)[1])
        out[code] = event(code, "it_act", head, stem, FILES[stem]["source_url"], it_dates(head)[0],
                          effective, gazette, stem, stem)
    for stem in SETTER_PAGES:
        for code, (title, signed, gazette) in noted_acts(stem).items():
            if code in out:
                if (out[code]["enacted_date"], out[code]["gazette_publication_date"]) != (signed, gazette):
                    raise ValueError(f"{code}: conflicting dates in {stem}")
                continue
            out[code] = event(code, "it_amending_act", title, stem, FILES[stem]["source_url"], signed, "",
                              gazette, stem, None)
    return [out[k] for k in sorted(out)]


# ---------------------------------------------------------------- obligations
OBLIGATIONS = []
LD_A = ("M_LE2500_N1_I", "Category M up to 2500 kg and N1 class I")
LD_B = ("N1_II_III_M_GT2500", "N1 classes II and III, and category M above 2500 kg")
HD_CI = ("HD_CI", "Compression-ignition engines and vehicles driven by them (heavy-duty directive scope)")
HD_CIG = ("HD_CI_GAS", "Compression-ignition or gas engines and vehicles driven by them (heavy-duty directive scope)")


def add(act, stem, provision, kind, scope, applies, anchor, end, *, emission="", period="ALL", until="",
        pct="", territory="", note="", flag="ORIGINAL_TEXT_LATER_AMENDMENTS_NOT_APPLIED", setter=None, known=None):
    OBLIGATIONS.append(dict(act_code=act, stem=stem, provision=provision, obligation_type=kind,
                            scope_code=scope[0], vehicle_scope=scope[1], application_date=applies,
                            anchor=anchor, end=end, emission_class=emission, period_code=period,
                            application_end_date=until, min_share_pct=pct, territory=territory,
                            condition_note=note, quality_flag=flag, setter=setter, known=known))


def eu(celex, *args, **kwargs):
    add(f"CELEX_{celex}", f"eu_{celex}", *args, **kwargs)


TA, BAN = "NEW_TYPE_APPROVAL_REFUSAL", "NEW_VEHICLE_REGISTRATION_SALE_BAN"
CARS = ("DIR_70_220_SCOPE", "Motor vehicles within the scope of Directive 70/220/EEC as amended")
eu("31991L0441", "art. 2(2)", TA, CARS, "1992-07-01", "2. A decorrere dal 1o luglio 1992", "direttiva 70/220/CEE, nella versione modificata dalla presente direttiva.",
   note="EEC and national type approval of a vehicle type")
eu("31991L0441", "art. 2(3)", "NEW_VEHICLE_FIRST_REGISTRATION_BAN", CARS, "1992-12-31", "3. A decorrere dal 31 dicembre 1992", "modificata nella presente direttiva.")
eu("31991L0542", "art. 2(2) first indent", TA, HD_CI, "1992-07-01", "2. Gli Stati membri non possono più rilasciare un'omologazione CE", "valori limite fissati nella riga A,", emission="row A")
eu("31991L0542", "art. 2(2) second indent", TA, HD_CI, "1995-10-01", "- a decorrere dal 1o ottobre 1995", "allegato I della direttiva 88/77/CEE.", emission="row B")
eu("31991L0542", "art. 2(4) first indent", BAN, HD_CI, "1993-10-01", "4. Ad eccezione dei veicoli e dei motori ad accensione spontanea destinati", "valori limite stabiliti nella riga A,", emission="row A",
   note="Also bans use; export engines and vehicles excepted")
eu("31991L0542", "art. 2(4) second indent", BAN, HD_CI, "1996-10-01", "- a decorrere dal 1o ottobre 1996", "allegato I della direttiva 88/77/CEE.", emission="row B",
   note="Also bans use; export engines and vehicles excepted")
LD94 = ("DIR_70_220_SCOPE", CARS[1])
eu("31994L0012", "art. 2(2)", TA, LD94, "1996-01-01", "2. A decorrere dal 1° gennaio 1996", "quale modificata dalle presente direttiva.",
   note="National derogation under art. 8(2) of Directive 70/156/EEC reserved")
eu("31994L0012", "art. 2(3)", BAN, LD94, "1997-01-01", "3. A decorrere dal 1° gennaio 1997", "quale modificata dalla presente direttiva.",
   note="National derogation under art. 8(2) of Directive 70/156/EEC reserved")
for para, kind, row, first, second, anchor in (
        ("2", TA, "row A", "2000-01-01", "2001-01-01", "2. Fatte salve le disposizioni dell'articolo 7, a decorrere dal 1° gennaio 2000"),
        ("3", BAN, "row A", "2001-01-01", "2002-01-01", "3. A decorrere dal 1° gennaio 2001, per i veicoli della categoria M"),
        ("4", TA, "row B", "2005-01-01", "2006-01-01", "4. Fatte salve le disposizioni dell'articolo 7, a decorrere dal 1° gennaio 2005"),
        ("5", BAN, "row B", "2006-01-01", "2007-01-01", "5. A decorrere dal 1° gennaio 2006, per i veicoli della categoria M")):
    for scope, applies in ((LD_A, first), (LD_B, second)):
        eu("31998L0069", f"art. 2({para})", kind, scope, applies, anchor, f"valori limite {'elencati' if para == '3' else 'indicati'} al rigo {row[-1]}", emission=row,
           note="Derogations under art. 7 of the Directive and art. 8(2) of Directive 70/156/EEC reserved; art. 2(6) category rule not encoded")
eu("31998L0069", "art. 2(7)(a)", BAN, ("M1_N1_I_96_69_NOTE", "M1 and N1 class I approved under the Directive 96/69/EC footnoted limits; excludes more than six seats and mass above 2500 kg"),
   "2001-01-01", "7. Gli Stati membri devono: - non considerare più validi", "massa massima superiore a 2 500 kg, e b)", emission="96/69/EC footnote (1)")
eu("31998L0069", "art. 2(7)(b)", BAN, ("N1_II_III_96_69_NOTE", "N1 classes II and III, more than six seats, or mass above 2500 kg, approved under the Directive 96/69/EC footnoted limits"),
   "2002-01-01", "b) a decorrere dal 1° gennaio 2002, per i veicoli delle classi II e III", "massa massima superiore a 2 500 kg.", emission="96/69/EC footnote (1)")
for para, kind, row, applies, anchor in (
        ("2", TA, "row A", "2000-10-01", "2. A decorrere dal 1o ottobre 2000, gli Stati membri"),
        ("3", BAN, "row A", "2001-10-01", "3. A decorrere dal 1o ottobre 2001"),
        ("4", TA, "row B1", "2005-10-01", "4. A decorrere dal 1o ottobre 2005, gli Stati membri"),
        ("5", BAN, "row B1", "2006-10-01", "5. A decorrere dal 1o ottobre 2006"),
        ("6", TA, "row B2", "2008-10-01", "6. A decorrere dal 1o ottobre 2008"),
        ("7", BAN, "row B2", "2009-10-01", "7. A decorrere dal 1o ottobre 2009")):
    eu("31999L0096", f"art. 2({para})", kind, HD_CIG, applies, anchor, f"valori limite fissati nella riga {row.split()[1]} delle tabelle", emission=row,
       note="Export and replacement-engine exceptions apply to bans" if kind == BAN else "")
for para, kind, row, applies, anchor in (
        ("5", TA, "row B1", "2005-10-01", "5. A decorrere dal 1 o ottobre 2005, per i tipi di motori"),
        ("6", BAN, "row B1", "2006-10-01", "6. A decorrere dal 1 o ottobre 2006, ad eccezione"),
        ("7", TA, "row B2", "2008-10-01", "7. A decorrere dal 1 o ottobre 2008, per i tipi"),
        ("8", BAN, "row B2", "2009-10-01", "8. A decorrere dal 1 o ottobre 2009, ad eccezione")):
    eu("32005L0055", f"art. 2({para})", kind, HD_CIG, applies, anchor,
       "b) rifiutano l'omologazione nazionale." if kind == TA else "motori nuovi ad accensione spontanea o a gas.",
       emission=row, note="Recast of dates also set by Directive 1999/96/EC; do not count both as separate policy shocks")
R715_A = ("R715_GENERAL", "Vehicles in scope of the Regulation, except N1 classes II and III and N2")
R715_B = ("R715_N1_II_III_N2", "N1 classes II and III and category N2")
R715_B3 = ("R715_N1_II_III_N2_SOCIAL", "N1 classes II and III, category N2 and vehicles for specific social needs")
for para, kind, row, first, second, scope2, anchor, end in (
        ("2", TA, "other than Euro 6", "2009-09-01", "2010-09-01", R715_B, "2. A decorrere dal 1 o settembre 2009", "tabella 2 dell'allegato I."),
        ("3", BAN, "other than Euro 6", "2011-01-01", "2012-01-01", R715_B3, "3. A decorrere dal 1 o gennaio 2011", "l'entrata in servizio di tali veicoli."),
        ("4", TA, "Euro 6", "2014-09-01", "2015-09-01", R715_B, "4. A decorrere dal 1 o settembre 2014", "tabella 2 dell'allegato I."),
        ("5", BAN, "Euro 6", "2015-09-01", "2016-09-01", R715_B, "5. A decorrere dal 1 o settembre 2015", "l'entrata in servizio di tali veicoli.")):
    for scope, applies in ((R715_A, first), (scope2, second)):
        eu("32007R0715", f"art. 10({para})", kind, scope, applies, anchor, end, emission=row)
HDR = ("R595_SCOPE", "Vehicles and engines in scope of Regulation (EC) No 595/2009")
eu("32009R0595", "art. 8(1)", TA, HDR, "2012-12-31", "1. A decorrere dal 31 dicembre 2012", "alle relative misure di attuazione.", emission="Euro VI")
eu("32009R0595", "art. 8(2)", BAN, HDR, "2013-12-31", "2. A decorrere dal 31 dicembre 2013", "l’entrata in servizio.", emission="Euro VI",
   note="The quote stops before the next sentence: from the same date new non-conforming engines may not be sold or used, except replacement engines for vehicles in service")
for para, kind, code, label, applies, note in (
        ("4", TA, "M1_N1", "New types of categories M1 and N1", "2026-11-29", ""),
        ("5", BAN, "M1_N1", "New vehicles of categories M1 and N1", "2027-11-29", ""),
        ("6", TA, "M2_M3_N2_N3_O3_O4", "New types of categories M2, M3, N2, N3, O3 and O4", "2028-05-29", ""),
        ("7", BAN, "M2_M3_N2_N3_O3_O4", "New vehicles of categories M2, M3, N2, N3, O3 and O4", "2029-05-29", "Art. 10(8) derogation for certain M2/M3 until 31 December 2029"),
        ("9", BAN, "M1_N1_SMALL_VOLUME", "New M1 and N1 vehicles of small-volume manufacturers", "2030-07-01", ""),
        ("10", BAN, "M2_M3_N2_N3_SMALL_VOLUME", "New M2, M3, N2 and N3 vehicles of small-volume manufacturers", "2031-07-01", "")):
    day = date.fromisoformat(applies)
    eu("32024R1257", f"art. 10({para})", kind, (code, label), applies,
       f"{para}. A decorrere dal {'1 o' if day.day == 1 else day.day} {MONTHS[day.month - 1]} {day.year}",
       "batteria.", emission="Euro 7", note=note,
       flag="AMENDMENTS_2026R1214_2026R1216_CHECKED_ANNEX_ONLY")
eu("32009L0033", "art. 5(1)", "PUBLIC_PROCUREMENT_CRITERIA", ("ROAD_VEHICLE_PURCHASES", "Road transport vehicles bought by contracting authorities, entities and operators in scope"),
   "2010-12-04", "1. Gli Stati membri assicurano che, a decorrere dal 4 dicembre 2010", "le opzioni di cui al paragrafo 3.",
   note="Member State duty; superseded in content by Directive (EU) 2019/1161")
P1, P2 = ("2021-08-02", "2025-12-31"), ("2026-01-01", "2030-12-31")
for code, label, v1, v2, anchor, end in (
        ("CLEAN_LIGHT", "Clean light-duty vehicles (Annex table 3)", "38.5", "38.5", "Italia 38,5 % 38,5 %", "Italia 38,5 % 38,5 %"),
        ("CLEAN_TRUCKS_N2_N3", "Clean trucks, categories N2 and N3 (Annex table 4)", "10", "15", "Italia 10 % 15 % 45 % 65 %", "Italia 10 % 15 % 45 % 65 %"),
        ("CLEAN_BUSES_M3", "Clean buses, category M3 (Annex table 4)", "45", "65", "Italia 10 % 15 % 45 % 65 %", "Italia 10 % 15 % 45 % 65 %")):
    for period, (start, stop), pct in (("P1", P1, v1), ("P2", P2, v2)):
        eu("32019L1161", "art. 5(1) and annex", "PUBLIC_PROCUREMENT_MIN_SHARE", (code, label), start, anchor, end, period=period,
           until=stop, pct=pct, territory="Italy",
           note="Share of vehicles in contracts awarded in the period; table 4 footnotes on bus sub-targets not encoded",
           flag="PERIOD_DATES_FROM_ART_5_1")
# Italy
IT_FLAG = "NON_AUTHENTIC_CONSOLIDATED_TEXT"
add("IT_L_190_2014", "it_L_190_2014_art1_s3_v1", "art. 1 c. 232", "CIRCULATION_BAN",
    ("BUS_M2_M3_PETROL_DIESEL", "Petrol or diesel motor vehicles of categories M2 and M3"), "2019-01-01",
    "232. A decorrere dal 1º gennaio 2019", "destinati a usi particolari.", emission="Euro 0", territory="Italy",
    note="Exclusions to be set by ministerial decree for historic or special-use vehicles", flag=IT_FLAG, setter="IT_L_190_2014")
add("IT_L_190_2014", "it_L_190_2014_art1_s3_v45", "art. 1 c. 232", "CIRCULATION_BAN",
    ("BUS_M2_M3_PETROL_DIESEL", "Petrol or diesel motor vehicles of categories M2 and M3"), "2019-01-01",
    "232. A decorrere dal 1º gennaio 2019", "nelle isole minori)) .", emission="Euro 0", territory="Italy",
    note="Adds a possible exclusion until 31 December 2020 for dimension-specific local-transit vehicles on minor islands",
    flag=IT_FLAG, setter="IT_L_157_2019", known="it_L_190_2014_art1_s3_v45_updates")
TPL = ("TPL_BUS_M2_M3_PETROL_DIESEL", "Petrol or diesel M2 and M3 vehicles used for local public transport")
for version, klass, applies, setter, note in (
        (2, "Euro 1", "2022-06-30", "IT_L_156_2021", ""),
        (2, "Euro 2", "2023-01-01", "IT_L_156_2021", ""),
        (2, "Euro 3", "2024-01-01", "IT_L_156_2021", "Later text adds regional exemption lists for Euro 3 vehicles (version 5)"),
        (3, "Euro 2", "2024-01-01", "IT_DL_198_2022", "Separate Euro 2 date deleted; the sentence then dates Euro 2 and Euro 3 together"),
        (6, "Euro 2", "2024-01-31", "IT_DL_215_2023", "Adds regional exemption requests for Euro 2 vehicles for 2024 only")):
    end = {(2, "Euro 1"): "a decorrere dal 30 giugno 2022", (2, "Euro 2"): "a decorrere dal 1° gennaio 2023",
           (2, "Euro 3"): "ed Euro 3 a decorrere dal 1° gennaio 2024", (3, "Euro 2"): "a decorrere dal 1° gennaio 2024",
           (6, "Euro 2"): "((a decorrere dal 31 gennaio 2024))"}[(version, klass)]
    add("IT_DL_121_2021", f"it_DL_121_2021_art4_s0_v{version}", "art. 4 c. 3-bis", "CIRCULATION_BAN", TPL, applies,
        "3-bis. In tutto il territorio nazionale è vietata la circolazione", end, emission=klass, territory="Italy",
        note=note, flag=IT_FLAG + ("|EXEMPTIONS_NOT_ENCODED"), setter=setter, known=f"it_DL_121_2021_art4_s0_v{version}_updates")
REGIONS = "Piemonte, Lombardia, Veneto, Emilia-Romagna"
E5 = ("DIESEL_CARS_N1_N2_N3", "Diesel passenger cars and N1, N2, N3 commercial vehicles")
for version, applies, anchor, end, setter, note in (
        (1, "2024-10-01", "2. Nelle more dell'aggiornamento", "esclusivamente a far data dal 1° ottobre 2024.", "IT_DL_121_2023",
         "Option, seasonal 1 October to 31 March; priority for urban areas of municipalities above 30000 inhabitants with further conditions"),
        (4, "2024-10-01", "2. Nelle more dell'aggiornamento", "esclusivamente a far data dal 1° ottobre 2024.", "IT_L_105_2025",
         "Option, seasonal 1 October to 31 March; version 4 shows the priority population threshold as 100000")):
    add("IT_DL_121_2023", f"it_DL_121_2023_art1_s0_v{version}", "art. 1 c. 2 first sentence", "REGIONAL_SEASONAL_LIMIT_PERMITTED",
        E5, applies, anchor, end, emission="Euro 5", territory=REGIONS, note=note, flag=IT_FLAG, setter=setter,
        known=None if version == 1 else f"it_DL_121_2023_art1_s0_v{version}_updates")
for version, applies, anchor, setter, note in (
        (1, "2025-10-01", "A decorrere dal 1° ottobre 2025, la limitazione", "IT_DL_121_2023", ""),
        (4, "2026-10-01", "A decorrere ((dal 1° ottobre 2026))", "IT_L_105_2025",
         "Same version lets regions omit the limit after the date by adopting compensating measures, and allow earlier introduction"),
        (5, "2027-10-01", "((a decorrere dal 1° ottobre 2027))", "IT_DL_167_2026",
         "Compensating-measure alternative retained; converted without amendment by Law 210/2026")):
    add("IT_DL_121_2023", f"it_DL_121_2023_art1_s0_v{version}", "art. 1 c. 2 fourth sentence", "REGIONAL_PLAN_LIMIT_REQUIRED",
        E5, applies, anchor, "del presente comma.", emission="Euro 5", territory=REGIONS, note=note, flag=IT_FLAG,
        setter=setter, known=None if version == 1 else f"it_DL_121_2023_art1_s0_v{version}_updates")
CVD = ("CLEAN_VEHICLE_CONTRACTS", "Road vehicles in public contracts within art. 2 of the decree")
for period, applies, stop, anchor, end in (
        ("P1", "", "2025-12-31", "2. Gli obiettivi minimi di cui al comma 1", "aggiudicati sino al 31 dicembre 2025 per il primo periodo di riferimento"),
        ("P2", "2026-01-01", "2030-12-31", "2. Gli obiettivi minimi di cui al comma 1", "per il secondo periodo di riferimento.")):
    add("IT_DLGS_187_2021", "it_DL_187_2021_art4_s0_v1", "art. 4 c. 1-2", "PUBLIC_PROCUREMENT_MIN_SHARE", CVD, applies, anchor, end,
        period=period, until=stop, territory="Italy",
        note="Applies to tenders launched after the decree entered into force (art. 2 c. 2); shares are only an image in the source",
        flag=IT_FLAG + "|TARGET_VALUES_GRAPHIC_NOT_TRANSCRIBED", setter="IT_DLGS_187_2021")

# act -> (date from which the repealing act repeals it, evidence snapshot, anchor, end)
REPEALS = {
    **{f"CELEX_{c}": ("2013-01-02", "eu_32007R0715", "1. Le seguenti directive sono abrogate".replace("directive", "direttive"), "direttiva 2004/3/CE.")
       for c in ("31970L0220", "31991L0441", "31994L0012", "31998L0069")},
    **{f"CELEX_{c}": ("2006-11-09", "eu_32005L0055", "Le directive elencate nell".replace("directive", "direttive"), "allegato IX, parte B.")
       for c in ("31988L0077", "31991L0542", "31999L0096")},
    "CELEX_31997L0024": ("2016-01-01", "eu_32013R0168", "1. Fatto salvo l’articolo 77", "con effetto dal 1 o gennaio 2016."),
    "CELEX_32005L0055": ("2013-12-31", "eu_32009R0595", "1. Le direttive 80/1269/CEE, 2005/55/CE", "a decorrere dal 31 dicembre 2013."),
    "CELEX_32007R0715": ("2030-07-01", "eu_32024R1257", "1. Il regolamento (CE) n. 715/2007 è abrogato", "a decorrere dal 1 o luglio 2030."),
    "CELEX_32009R0595": ("2031-07-01", "eu_32024R1257", "Il regolamento (CE) n. 595/2009 è abrogato", "a decorrere dal 1 o luglio 2031."),
}
OBLIGATION_FIELDS = ["source_id", "source_snapshot_sha256", "obligation_id", "act_code", "event_code",
                     "event_snapshot_sha256", "jurisdiction", "territory", "provision", "obligation_type",
                     "scope_code", "vehicle_scope", "emission_class", "period_code", "application_date",
                     "application_end_date", "min_share_pct", "act_repeal_date", "repeal_evidence_sha256",
                     "wording_valid_from", "wording_valid_to", "public_known_date", "quote_original",
                     "condition_note", "quality_flag"]


def obligation_rows(events):
    by_code = {e["event_code"]: e for e in events}
    rows = []
    for spec in OBLIGATIONS:
        italian = spec["act_code"].startswith("IT_")
        setter = spec["setter"] or spec["act_code"]
        quote = cut(spec["stem"], spec["anchor"], spec["end"])
        written = it_dates(quote)
        if spec["obligation_type"] != "PUBLIC_PROCUREMENT_MIN_SHARE" and spec["application_date"] not in written:
            raise ValueError(f"{spec['stem']} {spec['provision']}: {spec['application_date']} not written in quote")
        for territory in spec["territory"].split(", "):
            if italian and territory not in ("", "Italy") and territory not in text(spec["stem"]):
                raise ValueError(f"{spec['stem']}: territory {territory} not in snapshot")
        repeal = REPEALS.get(spec["act_code"])
        if repeal:
            if repeal[0] not in it_dates(cut(repeal[1], repeal[2], repeal[3])):
                raise ValueError(f"repeal date {repeal[0]} not written in {repeal[1]}")
        wording_from = known = ""
        if italian:
            wording_from = dmy(re.search(r"Testo in vigore dal: (\d{1,2}-\d{1,2}-\d{4})", text(spec["stem"]))[1])
        if spec["known"]:
            noted = noted_acts(spec["known"])
            if setter not in noted:
                raise ValueError(f"{spec['known']} does not name {setter}")
            known = max(v[2] for v in noted.values())
        else:
            known = by_code[setter]["gazette_publication_date"]
        row = {k: spec.get(k, "") for k in OBLIGATION_FIELDS}
        row.update(source_id=SOURCE_ID, source_snapshot_sha256=sha(spec["stem"]), event_code=setter,
                   event_snapshot_sha256=by_code[setter]["source_snapshot_sha256"],
                   jurisdiction="IT" if italian else "EU", territory=spec["territory"] or "EU Member States",
                   act_repeal_date=repeal[0] if repeal else "",
                   repeal_evidence_sha256=sha(repeal[1]) if repeal else "",
                   wording_valid_from=wording_from, wording_valid_to="", public_known_date=known,
                   quote_original=quote)
        identity = [row[k] for k in ("act_code", "provision", "obligation_type", "scope_code",
                                     "emission_class", "period_code", "event_code")]
        row["obligation_id"] = "OBL_" + hashlib.sha256("|".join(identity).encode()).hexdigest()[:20]
        rows.append(row)
    # A wording ends the day before the next recorded wording of the same obligation starts.
    chains = {}
    for row in rows:
        if row["jurisdiction"] == "IT":
            chains.setdefault(tuple(row[k] for k in ("act_code", "provision", "obligation_type", "scope_code",
                                                     "emission_class", "period_code")), []).append(row)
    for chain in chains.values():
        chain.sort(key=lambda r: r["wording_valid_from"])
        for earlier, later in zip(chain, chain[1:]):
            earlier["wording_valid_to"] = (date.fromisoformat(later["wording_valid_from"]) - timedelta(1)).isoformat()
    return rows


# ---------------------------------------------------------------- inventory
def inventory_rows(events, obligations):
    counts = {}
    for row in obligations:
        counts[row["act_code"]] = counts.get(row["act_code"], 0) + 1
    setters = {r["event_code"] for r in obligations}
    reasons = {
        "CELEX_31970L0220": "Only permissive (may not refuse) provisions on the dated articles read; no binding restriction extracted",
        "CELEX_31988L0077": "Dated provisions read are permissive (Member States may refuse); no binding restriction extracted",
        "CELEX_31997L0024": "Two- and three-wheel emission requirements sit in chapter annexes; not transcribed",
        "CELEX_32013R0168": "Euro 4 and Euro 5 timetable is in annex IV, later amended; not transcribed",
        "CELEX_32026R1214": "Replaces annex III table 4 of Regulation (EU) 2024/1257 only; no date obligation",
        "CELEX_32026R1216": "Replaces annex IV table 2 of Regulation (EU) 2024/1257 only; no date obligation",
    }
    rows = []
    for e in events:
        code = e["event_code"]
        if counts.get(code):
            status, reason = "OBLIGATIONS_EXTRACTED", ""
        elif code in setters:
            status, reason = "SETS_EXTRACTED_WORDING", ""
        else:
            status = "EVENT_ONLY"
            reason = reasons.get(code, ("Named by an amendment note of an acquired article version; no extracted row names it as wording setter "
                                       "(a change it introduced, if any, is attributed to the latest-published act of that note)"))
        rows.append({"act_code": code, "inventory_group": "event_loaded", "status": status,
                     "obligation_rows": counts.get(code, 0), "related_base_acts": "", "reason": reason})
    related = {}
    for base, relation, other in sparql("relations"):
        related.setdefault(other, []).append(f"{relation}:{base}")
    loaded = {e["event_code"] for e in events}
    for other in sorted(related):
        if f"CELEX_{other}" not in loaded:
            rows.append({"act_code": f"CELEX_{other}", "inventory_group": "cellar_related", "status": "NOT_EXTRACTED",
                         "obligation_rows": 0, "related_base_acts": " ".join(sorted(related[other])),
                         "reason": "Recorded by Cellar as amending or repealing a base act; text not acquired and effect not verified"})
    return rows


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
    same = " AND ".join(
        f"(({c} IS NULL AND {literal(row[c])} IS NULL) OR CONVERT(nvarchar(max),{c},23) COLLATE Latin1_General_BIN2={literal(row[c])})"
        for c in columns)
    return (f"IF NOT EXISTS (SELECT 1 FROM {table} WHERE {where})\n"
            f"  INSERT {table}({','.join(columns)}) VALUES({','.join(literal(row[c]) for c in columns)});\n"
            f"IF NOT EXISTS (SELECT 1 FROM {table} WHERE {where} AND {same})\n"
            f"  THROW 51000, 'Stored row differs from normalized file: {table} {row[keys[-1]]}', 1;\n")


def sql_text(events, obligations):
    used = {e["source_snapshot_sha256"] for e in events}
    for e in events:
        used |= {e["date_evidence_sha256"], e["effective_evidence_sha256"]}
    for r in obligations:
        used |= {r["source_snapshot_sha256"], r["repeal_evidence_sha256"]}
    parts = ["-- Generated by normalize_environmental_regulations.py from processed/ rows. Do not edit.\n"
             "SET XACT_ABORT ON;\nSET NOCOUNT ON;\nBEGIN TRANSACTION;\n",
             f"IF NOT EXISTS (SELECT 1 FROM wds.data_sources WHERE source_id='{SOURCE_ID}')\n"
             f"  INSERT wds.data_sources(source_id,category,dataset_slug,official_url) VALUES('{SOURCE_ID}',"
             "'policies-and-incentives','environmental-regulations',N'https://www.normattiva.it/');\n"]
    for row in sorted(FILES.values(), key=lambda r: r["sha256"]):
        if row["sha256"] in used:
            used.discard(row["sha256"])
            stamp = row["retrieved_at_utc"].rstrip("Z")
            parts.append(f"IF NOT EXISTS (SELECT 1 FROM wds.source_snapshots WHERE source_id='{SOURCE_ID}' AND snapshot_sha256='{row['sha256']}')\n"
                         f"  INSERT wds.source_snapshots(source_id,snapshot_sha256,raw_file_path,retrieved_at) VALUES('{SOURCE_ID}','{row['sha256']}',"
                         f"N'{REL_DIR}raw/{row['snapshot_file']}','{stamp}');\n")
    for e in events:
        parts.append(insert_check("wds.policy_events", ["source_id", "source_snapshot_sha256", "event_code"], e, EVENT_FIELDS))
    for r in obligations:
        parts.append(insert_check("wds.vehicle_regulation_obligations", ["source_id", "source_snapshot_sha256", "obligation_id"],
                                  {**r, "min_share_pct": f"{float(r['min_share_pct']):.2f}" if r["min_share_pct"] else ""}, OBLIGATION_FIELDS))
    for table, count in (("wds.policy_events", len(events)), ("wds.vehicle_regulation_obligations", len(obligations))):
        parts.append(f"IF (SELECT COUNT(*) FROM {table} WHERE source_id='{SOURCE_ID}')<>{count}\n"
                     f"  THROW 51001, 'Unexpected row count in {table}', 1;\n")
    parts.append(f"COMMIT;\nPRINT 'LOADED events={len(events)} obligations={len(obligations)}';\n")
    return "".join(parts)


def build():
    events = eu_events() + it_events()
    obligations = obligation_rows(events)
    inventory = inventory_rows(events, obligations)
    files = {
        OUT / "environmental_regulation_events.csv": csv_text(events, EVENT_FIELDS),
        OUT / "environmental_regulation_obligations.csv": csv_text(obligations, OBLIGATION_FIELDS),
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
