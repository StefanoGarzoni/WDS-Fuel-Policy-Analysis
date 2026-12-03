"""P05: additive rows for the companion source, from raw snapshots only (no network, no SQL).

Run: python -B gap-recovery/build_gap_recovery.py [--check]   (--check compares instead of writing)
Reuses the v1 normalizer for text extraction, quote cutting, date parsing and the loader pattern; v1 outputs
are never written. Gazzetta PDFs are read with `pdftotext -raw -enc UTF-8` (xpdf 4.00 on the build machine).
"""
import csv, io, re, subprocess, sys
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import normalize_environmental_regulations as n  # noqa: E402

OUT = HERE / "processed"
SQL_PATH = HERE / "load_gap_recovery_sqlserver.sql"
SOURCE_ID = "POLICIES_AND_INCENTIVES__ENVIRONMENTAL_REGULATIONS_GAP_RECOVERY"
MONTHS = "|".join(n.MONTHS)
_PDF = {}


def pdf_text(stem, dehyphenate=False):
    key = (stem, dehyphenate)
    if key not in _PDF:
        raw = subprocess.run(["pdftotext", "-raw", "-enc", "UTF-8", str(n.RAW / n.FILES[stem]["snapshot_file"]), "-"],
                             capture_output=True, check=True).stdout.decode("utf-8")
        if dehyphenate:  # join words split at line ends; used only for wording comparisons
            raw = re.sub(r"(?<=\w)- *\r?\n(?=\w)", "", raw)
        _PDF[key] = re.sub(r"\s+", " ", raw).strip()
    return _PDF[key]


def body(stem):
    return pdf_text(stem) if n.FILES[stem]["snapshot_file"].endswith(".pdf") else n.text(stem)


def cut(stem, anchor, end):
    text = body(stem)
    i = text.find(anchor)
    if i < 0 or text.find(anchor, i + 1) >= 0 and not anchor.startswith(("Tabella 3", "Articolo")):
        raise ValueError(f"{stem}: anchor missing or ambiguous: {anchor}")
    j = text.find(end, i + len(anchor))
    if j < 0:
        raise ValueError(f"{stem}: end not found: {end}")
    quote = text[i:j + len(end)]
    if len(quote) > 2600:
        raise ValueError(f"{stem}: quote too long ({len(quote)})")
    return quote


def dates_in(quote, glyph=False):
    # ENV-014: the Cellar HTML of Directive 88/436/EEC prints "1g" where the day ordinal "1°" stands.
    return n.it_dates(quote.replace("1g ", "1° ") if glyph else quote)


# ------------------------------------------------------------------ events
EU_ACTS = ["31974L0290", "31977L0102", "31978L0665", "31983L0351", "31988L0076", "31988L0436", "31993L0059",
           "31996L0044", "31996L0069", "31998L0077", "32001L0027", "32002L0080", "32008R0692"]
EVENT_FIELDS, OBLIGATION_FIELDS = n.EVENT_FIELDS, n.OBLIGATION_FIELDS
TITLE = re.compile(r"((?:REGOLAMENTO|DIRETTIVA|Direttiva|Regolamento)\b[^;]{0,220}? dell?'?\s?\d{1,2}\s*(?:°|º|o\b)?\s*"
                   r"(?:%s) \d{4})" % MONTHS)
DAYS = {"ventesimo": 20, "terzo": 3}


def event(code, kind, title, stem, url, signed, effective, gazette, effective_stem):
    return dict(zip(EVENT_FIELDS, [SOURCE_ID, n.sha(stem), code, kind, title, url, signed, "", signed, effective,
                                   gazette, gazette, "OFFICIAL_JOURNAL", n.sha(stem),
                                   n.sha(effective_stem) if effective else ""]))


def eu_events():
    out = []
    for celex in EU_ACTS:
        stem = f"gr_eu_{celex}"
        text = n.text(stem)
        title = TITLE.search(text)[1]
        signed = n.it_dates(title)[-1]
        printed = re.search(r"Gazzetta ufficiale n\. L \d+ del (\d\d/\d\d/\d{4})", text[:1500])
        gazette = n.dmy(printed[1]) if printed else n.header_date(stem)
        if not gazette or gazette < signed:
            raise ValueError(f"{celex}: no publication date")
        rule = re.search(r"entra in vigore il (ventesimo|terzo) giorno successivo a(?:lla| quello della) (?:sua )?pubblicazione", text)
        effective = (date.fromisoformat(gazette) + timedelta(DAYS[rule[1]])).isoformat() if rule else ""
        out.append(event(f"CELEX_{celex}", "eu_amending_act", title, stem, n.CELLAR + celex, signed, effective, gazette, stem))
    gu = "gr_gu_2021_284_so40"
    text = pdf_text(gu)
    head = re.search(r"DECRETO LEGISLATIVO 8 novembre 2021, n\. 187", text)[0]
    gazette = n.it_dates(re.search(r"Supplemento ordinario alla .{0,3}Gazzetta Ufficiale.{0,3} n\. 284 del (\d{1,2} \w+ \d{4})", text)[1])[0]
    out.append(event("IT_DLGS_187_2021", "it_act_gazzetta", head, gu, n.FILES[gu]["source_url"], n.it_dates(head)[0], "", gazette, gu))
    return out


# ------------------------------------------------------------------ obligations
DOC, TA, BAN, FIRST = ("EEC_TYPE_APPROVAL_DOCUMENT_REFUSAL", "NEW_TYPE_APPROVAL_REFUSAL",
                       "NEW_VEHICLE_REGISTRATION_SALE_BAN", "NEW_VEHICLE_FIRST_REGISTRATION_BAN")
CARS = ("DIR_70_220_SCOPE", "Motor vehicles within the scope of Directive 70/220/EEC as amended")
NEWT = ("NEW_VEHICLE_TYPES_70_220", "New vehicle types within the scope of Directive 70/220/EEC as amended")
DOC_NOTE = "Binding only for the EEC type-approval document; refusing national approval or first entry into service was optional (may refuse/prohibit) and is not encoded"
SPECS = []


def add(celex, provision, kind, scope, applies, anchor, end, *, emission="", act=None, note="", glyph=False,
        flag="ORIGINAL_TEXT_LATER_AMENDMENTS_NOT_APPLIED", period="ALL", until="", pct="", territory=""):
    SPECS.append(dict(event_code=f"CELEX_{celex}" if celex[0].isdigit() else celex, stem=f"gr_eu_{celex}" if celex[0].isdigit() else "gr_gu_2021_284_so40",
                      act_code=act or (f"CELEX_{celex}" if celex[0].isdigit() else celex), provision=provision,
                      obligation_type=kind, scope_code=scope[0], vehicle_scope=scope[1], application_date=applies,
                      anchor=anchor, end=end, emission_class=emission, condition_note=note, glyph=glyph,
                      quality_flag=flag, period_code=period, application_end_date=until, min_share_pct=pct,
                      territory=territory))


add("31974L0290", "art. 2(2) first indent", DOC, CARS, "1975-10-01", "2 . A decorrere dal 1 ottobre 1975", "punt 1.2 , e V ;", note=DOC_NOTE)
add("31974L0290", "art. 2(3) first indent", DOC, ("DIR_70_220_ANNEX_I_3_2_1_2_2_IV_1_5", "Motor vehicle types, for annex I point 3.2.1.2.2 and annex IV point 1.5 of Directive 70/220/EEC as amended"),
    "1976-10-01", "3 . A decorrere dal 1 ottobre 1976", "IV , punto 1.5 ;", note=DOC_NOTE)
add("31977L0102", "art. 2(2) first indent", DOC, CARS, "1977-10-01", "2 . A decorrere dal 1° ottobre 1977", "modificata da ultimo dalla presente direttiva", note=DOC_NOTE)
add("31978L0665", "art. 2(2) first indent", DOC, CARS, "1979-10-01", "2. Con decorrenza dal 1º ottobre 1979", "modificata da ultimo dalla presente direttiva;", note=DOC_NOTE)
add("31983L0351", "art. 2(2) first indent", DOC, CARS, "1984-10-01", "2. A decorrere dal 1o ottobre 1984", "quale modificata dalla presente direttiva,", note=DOC_NOTE)
for code, label, applies in (("CC_GT_2000", "Vehicle types with engine capacity above 2000 cm3", "1988-10-01"),
                             ("CC_LT_1400", "Vehicle types with engine capacity below 1400 cm3", "1990-10-01"),
                             ("CC_1400_2000", "Vehicle types with engine capacity from 1400 to 2000 cm3", "1991-10-01"),
                             ("CC_1400_2000_DI_CI", "Vehicle types of 1400-2000 cm3 with direct-injection compression-ignition engine", "1994-10-01")):
    add("31988L0076", "art. 2(2) first indent", DOC, (code, label), applies, "2. A decorrere dal 1° ottobre 1988 per i tipi di veicoli con cilindrata superiore",
        "modificata dalla presente direttiva.", note=DOC_NOTE + "; footnotes printed inside the paragraph are part of the quote")
add("31988L0436", "art. 2(2) first indent", DOC, ("CI_PARTICULATES", "Vehicle types with compression-ignition engine (particulate emissions)"), "1989-10-01",
    "2. A decorrere dal 1g ottobre 1989", "rinviata al 1g ottobre 1994.", note=DOC_NOTE, glyph=True, flag="ORIGINAL_TEXT_LATER_AMENDMENTS_NOT_APPLIED|SOURCE_GLYPH_1G")
add("31988L0436", "art. 2(2) second subparagraph", DOC, ("CI_DI_PARTICULATES", "Vehicle types with direct-injection compression-ignition engine (particulate emissions)"), "1994-10-01",
    "2. A decorrere dal 1g ottobre 1989", "rinviata al 1g ottobre 1994.", note=DOC_NOTE + "; postponed date for direct injection", glyph=True,
    flag="ORIGINAL_TEXT_LATER_AMENDMENTS_NOT_APPLIED|SOURCE_GLYPH_1G")
S93 = ("DIR_93_59_SCOPE", "Motor vehicle types within the scope of Directive 70/220/EEC as amended by Directive 93/59/EEC")
add("31993L0059", "art. 2(2)", TA, S93, "1993-10-01", "2. A decorrere dal 1o ottobre 1993, gli Stati membri: - non possono più", "nella versione modificata dalla presente direttiva.",
    note="EEC approval no longer granted; national approval must be refused")
add("31993L0059", "art. 2(3)", FIRST, S93, "1994-10-01", "3. A decorrere dal 1o ottobre 1994", "nella versione modificata dalla presente direttiva.")
add("31996L0044", "art. 2", TA, NEWT, "1997-01-01", "Articolo 2 A decorrere dal 1° gennaio 1997", "disposizioni della direttiva 70/220/CEE.",
    note="Technical adaptation (test procedure); derogation under art. 8(2) of Directive 70/156/EEC reserved")
for para, kind, first, second, anchor, end in (
        ("2", TA, "1997-01-01", "1998-01-01", "2. A decorrere dal 1° gennaio 1997 per i veicoli della classe I", "quale modificata dalla presente direttiva."),
        ("3", BAN, "1997-10-01", "1998-10-01", "3. A decorrere dal 1° ottobre 1997 per i veicoli della classe I", "certificato di conformità a norma della direttiva 70/156/CEE")):
    for code, label, applies in (("CLASS_I_96_69", "Vehicles of class I as defined in Directive 70/220/EEC as amended by Directive 96/69/EC", first),
                                 ("CLASS_II_III_96_69", "Vehicles of classes II and III as defined in Directive 70/220/EEC as amended by Directive 96/69/EC", second)):
        add("31996L0069", f"art. 2({para})", kind, (code, label), applies, anchor, end,
            note="Derogation under art. 8(2) of Directive 70/156/EEC reserved")
add("31998L0077", "art. 3(2)(2)", BAN, ("LPG_NG_NEW_VEHICLES", "New vehicles running on LPG or natural gas, or on petrol and LPG or natural gas"), "1999-10-01",
    "2) a decorrere dal 1° ottobre 1999, rifiutano l'immatricolazione", "modificata dalla presente direttiva.")
HDCI = ("HD_CI", "Compression-ignition engines and vehicles driven by them (heavy-duty directive scope)")
add("32001L0027", "art. 2(2)", TA, HDCI, "2001-10-01", "2. A decorrere dal 1o ottobre 2001, gli Stati membri: a) non concedono più", "come modificata dalla presente direttiva.",
    note="EC approval no longer granted and national approval refused; amends Directive 88/77/EEC")
add("32001L0027", "art. 2(3)", BAN, HDCI, "2001-10-01", "3. A decorrere dal 1o ottobre 2001 e fatta eccezione", "come modificata dalla presente direttiva.",
    note="Export and replacement-engine exceptions; restates the Directive 1999/96/EC row A ban date")
add("32001L0027", "art. 2(4)", BAN, ("HD_GAS", "Gas engines and vehicles driven by them (heavy-duty directive scope)"), "2003-10-01",
    "4. A decorrere dal 1o ottobre 2003 e fatta eccezione", "come modificata dalla presente direttiva.", note="Export and replacement-engine exceptions")
add("32002L0080", "art. 2(2)", TA, NEWT, "2003-07-01", "2. Se un nuovo tipo di veicolo non è conforme", "b) l'omologazione nazionale.",
    note="Approvals under art. 8(2) of Directive 70/156/EEC may still be granted")
for code, label, applies in (("M_LE2500_N1_I", "Category M up to 2500 kg and N1 class I", "2006-01-01"),
                             ("N1_II_III_M_GT2500", "N1 classes II and III, and category M above 2500 kg", "2007-01-01")):
    add("32002L0080", "art. 2(3)-(4)", BAN, (code, label), applies, "3. Se i veicoli non sono conformi", "la cui massa massima è superiore a 2500 kg.",
        note="Same dates as the Directive 98/69/EC row B bans; do not count as a separate policy shock")
PM = ("R715_PM_ANNEX_I_T1_T2", "Vehicles subject to the particulate mass limit of Annex I tables 1 and 2 of Regulation (EC) No 715/2007")
for kind, applies in (("LIMIT_APPLIES_NEW_TYPES", "2011-09-01"), ("LIMIT_APPLIES_NEW_VEHICLES", "2013-01-01")):
    add("32008R0692", "art. 10(6), inserted by Reg. (EC) 692/2008 annex XVII", kind, PM, applies, "6. Il limite di emissione di 5,0 mg/km",
        "immessi in circolazione nella Comunità.»", emission="PM 4.5 mg/km", act="CELEX_32007R0715",
        note="The 5.0 mg/km limit keeps the dates of art. 10(1)-(3); the article had not been extracted in v1 for those paragraphs")
TAB3 = ("Tabella 3 - Obiettivi minimi degli appalti pubblici", "38,5% 38,5% 10% 15% 45% 65%")
for code, label, v1, v2 in (("CLEAN_LIGHT", "Clean light-duty vehicles M1, M2 and N1 (Tabella 3)", "38.5", "38.5"),
                            ("CLEAN_TRUCKS_N2_N3", "Clean trucks, categories N2 and N3 (Tabella 3)", "10", "15"),
                            ("CLEAN_BUSES_M3", "Clean buses, category M3 (Tabella 3)", "45", "65")):
    for period, applies, stop, pct in (("P1", "", "2025-12-31", v1), ("P2", "2026-01-01", "2030-12-31", v2)):
        add("IT_DLGS_187_2021", "art. 4 c. 1-2 and annex Tabella 3", "PUBLIC_PROCUREMENT_MIN_SHARE", (code, label), applies, *TAB3,
            period=period, until=stop, pct=pct, territory="Italy", flag="AUTHENTIC_GAZZETTA_TEXT|TABLE_COLUMN_ORDER",
            note="Columns read in printed order: light P1, P2; trucks P1, P2; buses P1, P2. Bus footnote (half zero-emission) not encoded; P1 has no start date in art. 4")

# act -> (repeal date, evidence stem, anchor, end, number that must be listed in the evidence)
REPEAL_715 = ("2013-01-02", "eu_32007R0715", "1. Le seguenti direttive sono abrogate", "direttiva 2004/3/CE.")
REPEALS = {f"CELEX_{c}": (*REPEAL_715, f"{num}/") for c, num in (
    ("31974L0290", "74/290"), ("31977L0102", "77/102"), ("31978L0665", "78/665"), ("31983L0351", "83/351"),
    ("31988L0076", "88/76"), ("31988L0436", "88/436"), ("31993L0059", "93/59"), ("31996L0044", "96/44"),
    ("31996L0069", "96/69"), ("31998L0077", "98/77"), ("32002L0080", "2002/80"))}
REPEALS["CELEX_32001L0027"] = ("2006-11-09", "eu_32005L0055", "Le direttive elencate nell", "allegato IX, parte B.", "2001/27/CE")
REPEALS["CELEX_32007R0715"] = ("2030-07-01", "eu_32024R1257", "1. Il regolamento (CE) n. 715/2007 è abrogato", "a decorrere dal 1 o luglio 2030.", "715/2007")


def repeal_listed(act, number):
    """The repealed act must be named in the repealing text (art. 17 list of 715/2007; annex IX part A of 2005/55)."""
    if act == "CELEX_32001L0027":
        annex = n.text("eu_32005L0055")
        return number in annex[annex.rfind("PARTE A Direttive abrogate"):annex.rfind("PARTE B Termini")]
    return number in n.cut(*REPEALS[act][1:4])


def obligations(events):
    by = {e["event_code"]: e for e in events}
    rows = []
    for s in SPECS:
        quote = cut(s["stem"], s["anchor"], s["end"])
        if s["obligation_type"] != "PUBLIC_PROCUREMENT_MIN_SHARE" and s["application_date"] not in dates_in(quote, s["glyph"]):
            raise ValueError(f"{s['stem']} {s['provision']}: {s['application_date']} not in quote")
        if s["min_share_pct"] and s["min_share_pct"].replace(".", ",").removesuffix(",0") + "%" not in quote:
            raise ValueError(f"share {s['min_share_pct']} not in quote")
        repeal = REPEALS.get(s["act_code"])
        if repeal and not (repeal[0] in n.it_dates(n.cut(*repeal[1:4])) and repeal_listed(s["act_code"], repeal[4])):
            repeal = None  # not named by the repealing text read: no repeal date is set
        row = {k: s.get(k, "") for k in OBLIGATION_FIELDS}
        e = by[s["event_code"]]
        row.update(source_id=SOURCE_ID, source_snapshot_sha256=n.sha(s["stem"]), event_snapshot_sha256=e["source_snapshot_sha256"],
                   jurisdiction="IT" if s["act_code"].startswith("IT_") else "EU", territory=s["territory"] or "EU Member States",
                   act_repeal_date=repeal[0] if repeal else "", repeal_evidence_sha256=n.sha(repeal[1]) if repeal else "",
                   wording_valid_from="", wording_valid_to="", public_known_date=e["gazette_publication_date"], quote_original=quote)
        identity = [row[k] for k in ("act_code", "provision", "obligation_type", "scope_code", "emission_class", "period_code", "event_code")]
        row["obligation_id"] = "OBL_" + n.hashlib.sha256(("GR|" + "|".join(identity)).encode()).hexdigest()[:20]
        rows.append(row)
    return rows


# ------------------------------------------------------------------ scan of all acquired related acts
DISPOSITION = {
    **{c: ("TRANSCRIBED", "Binding dated vehicle provisions transcribed; permissive provisions not encoded") for c in EU_ACTS if c != "32008R0692"},
    "32008R0692": ("TRANSCRIBED_PARTLY", "Only annex XVII point 1 (new art. 10(6) of Regulation 715/2007) transcribed; the implementing provisions (art. 17 dates for OBD/E85 obligations) are deferred (P03)"),
    "31989L0458": ("TEXT_NOT_AVAILABLE", "The Cellar HTML holds only the title and OJ reference (no operative text); not replaced by another route"),
    "31989L0491": ("NO_DATED_OBLIGATION", "Technical adaptation; only a transposition deadline"),
    "31996L0001": ("NO_DATED_OBLIGATION", "Amends Directive 88/77/EEC; articles state only transposition and entry into force"),
    "31999L0102": ("DEFERRED_OBD", "Dates concern on-board diagnostics in annex text (ENV-009 exclusion kept)"),
    "32001L0001": ("DEFERRED_OBD", "Replaces annex point 8.1: on-board diagnostics dates (ENV-009 exclusion kept)"),
    "32001L0100": ("NO_DATED_OBLIGATION", "Articles state only transposition and entry into force; changes are in the annex"),
    "32003L0076": ("NO_DATED_OBLIGATION", "Annex amendment; only an application date for transposed provisions"),
    "32005L0078": ("DEFERRED_IMPLEMENTING", "Implementing measures of Directive 2005/55/EC (durability, OBD, in-service); no change to its art. 2 dates found"),
    "32006L0051": ("DEFERRED_IMPLEMENTING", "Amends annexes of 2005/55/EC and 2005/78/EC; no change to art. 2 dates found"),
    "32008L0074": ("DEFERRED_IMPLEMENTING", "Replaces art. 1 definitions and annexes of 2005/55/EC; no change to art. 2 dates found"),
    "32006L0096": ("NO_DATED_OBLIGATION", "Accession adaptation (Bulgaria, Romania)"),
    "32007L0046": ("OUT_OF_SCOPE_FRAMEWORK", "Type-approval framework directive; dates are framework transition dates, not emission obligations"),
    "32018R0858": ("OUT_OF_SCOPE_FRAMEWORK", "Type-approval framework; deletes administrative provisions of 715/2007 and 595/2009, art. 10 and art. 8 untouched"),
    "32011R0566": ("NO_CHANGE_TO_EXTRACTED_DATES", "Repair-information and technical amendments; art. 10 mentions refer to Regulation 692/2008"),
    "32012R0459": ("NOT_TRANSCRIBED_RELATIVE_DATES", "Adds art. 10(7) of 715/2007: optional particle-number limit for three years after the Euro 6 dates (relative dates); annex table 2 replaced"),
    "32011R0582": ("NO_CHANGE_TO_EXTRACTED_DATES", "Implementing act of 595/2009; annex XV replaces annex I limit table only"),
    "32014R0133": ("NO_CHANGE_TO_EXTRACTED_DATES", "Replaces annex I of 595/2009; art. 8 untouched"),
    "32019R1242": ("OUT_OF_SCOPE_CO2", "Heavy-duty CO2 standards; inserts arts 5a-5c of 595/2009 (environmental performance of O3/O4), not pollutant dates"),
    "32024D1254": ("NO_DATED_OBLIGATION", "Reporting and vocabulary amendments of Directive 2009/33/EC"),
}
for c in ("32002L0051", "32003L0077", "32005L0030", "32006L0027", "32006L0072", "32009L0108", "32013L0060",
          "32014R0134", "32019R0129", "32020R1694"):
    DISPOSITION[c] = ("DEFERRED_TWO_THREE_WHEEL", "Amends the two/three-wheel acts (97/24/EC or 168/2013); timetables deferred (ENV-009, P03)")
for c in ("32024R1252", "32024R1689", "32024R2838", "32024R2847", "32026R1738"):
    DISPOSITION[c] = ("OUT_OF_SCOPE_HORIZONTAL", "Horizontal act that amends Regulation 168/2013 incidentally; no vehicle emission date")
TREATIES = ("11972BN01/10/PT1A16", "11994NN01/11/C1", "12003TN02/01/A")


def scan_rows():
    inventory = {r["act_code"]: r for r in csv.DictReader(io.StringIO((n.OUT / "act_inventory.csv").read_text(encoding="utf-8")))}
    rows = []
    for code, inv in inventory.items():
        if inv["status"] != "NOT_EXTRACTED":
            continue
        celex = code[6:]
        stem = f"gr_eu_{celex}"
        if celex in TREATIES:
            rows.append(dict(celex=celex, related_base_acts=inv["related_base_acts"], snapshot_file="", sha256="", rendition="",
                             operative_dated_phrases="", operative_binding_phrases="", disposition="EXCLUDED_ACCESSION_TREATY",
                             reason="Accession act; not acquired (P02)"))
            continue
        text = n.text(stem)
        start = max(text.find("HA ADOTTATO"), text.find("HANNO ADOTTATO"), 0)
        op = text[start:]
        disposition, reason = DISPOSITION[celex]
        rows.append(dict(celex=celex, related_base_acts=inv["related_base_acts"], snapshot_file=n.FILES[stem]["snapshot_file"],
                         sha256=n.sha(stem), rendition=Path(n.FILES[stem]["snapshot_file"]).suffix[1:],
                         operative_dated_phrases=len(re.findall(r"(?:[Aa] decorrere|[Cc]on decorrenza) dal \d", op)),
                         operative_binding_phrases=len(re.findall(r"non possono più|rifiutano|vietano|negano|non rilasciano più|non concedono più", op)),
                         disposition=disposition, reason=reason))
    return rows


# ------------------------------------------------------------------ authenticity checks of v1 Italian rows (ENV-001)
def flat(s):
    """Typographic normalization for wording comparison: Normattiva (( )) marks, apostrophes, quotes, spaces."""
    s = s.replace("((", "").replace("))", "").replace("’", "'")
    return re.sub(r"\s+", " ", re.sub("[«»“”]", '"', s)).strip()


def authenticity_rows():
    v1 = list(csv.DictReader(io.StringIO((n.OUT / "environmental_regulation_obligations.csv").read_text(encoding="utf-8"))))
    gu23, gu26, gu21 = (flat(pdf_text(s, dehyphenate=True)) for s in ("gr_gu_2023_213", "gr_gu_2026_225", "gr_gu_2021_284_so40"))
    out = []
    for r in v1:
        if r["act_code"] == "IT_DL_121_2023" and r["event_code"] == "IT_DL_121_2023":
            identical = flat(r["quote_original"]) in gu23
            result = "WORDING_IDENTICAL_AFTER_TYPOGRAPHIC_NORMALIZATION" if identical else "NOT_CONFIRMED"
            stem, evidence = "gr_gu_2023_213", flat(r["quote_original"]) if identical else ""
        elif r["act_code"] == "IT_DL_121_2023" and r["event_code"] == "IT_DL_167_2026":
            evidence = flat("le parole: «a decorrere dal 1° ottobre 2026» sono sostituite dalle seguenti: «a decorrere dal 1° ottobre 2027»")
            result = "DATE_CONFIRMED_BY_AMENDING_TEXT" if evidence in gu26 and r["application_date"] == "2027-10-01" else "NOT_CONFIRMED"
            stem = "gr_gu_2026_225"
        elif r["act_code"] == "IT_DLGS_187_2021":
            evidence = "aggiudicati sino al 31 dicembre 2025 per il primo periodo di riferimento, e tra il 1° gennaio 2026 e il 31 dicembre 2030, per il secondo periodo di riferimento"
            result = "PERIOD_CONFIRMED" if evidence in gu21 and r["application_end_date"] in ("2025-12-31", "2030-12-31") else "NOT_CONFIRMED"
            stem = "gr_gu_2021_284_so40"
        else:
            continue
        out.append(dict(v1_obligation_id=r["obligation_id"], act_code=r["act_code"], event_code=r["event_code"], provision=r["provision"],
                        v1_application_date=r["application_date"], v1_application_end_date=r["application_end_date"],
                        gazzetta_snapshot_sha256=n.sha(stem), result=result, gazzetta_text=evidence))
    return out


# ------------------------------------------------------------------ outputs
def csv_text(rows, fields):
    return n.csv_text(rows, fields)


def sql_text(events, obligations):
    used = {e["source_snapshot_sha256"] for e in events} | {e["effective_evidence_sha256"] for e in events}
    used |= {r["source_snapshot_sha256"] for r in obligations} | {r["repeal_evidence_sha256"] for r in obligations}
    used.discard("")
    snaps = sorted((r for r in n.FILES.values() if r["sha256"] in used), key=lambda r: r["sha256"])
    parts = ["-- Generated by gap-recovery/build_gap_recovery.py. Do not edit.\nSET XACT_ABORT ON;\nSET NOCOUNT ON;\nBEGIN TRANSACTION;\n",
             f"IF NOT EXISTS (SELECT 1 FROM wds.data_sources WHERE source_id='{SOURCE_ID}')\n"
             f"  INSERT wds.data_sources(source_id,category,dataset_slug,official_url) VALUES('{SOURCE_ID}',"
             "'policies-and-incentives','environmental-regulations-gap-recovery',N'https://publications.europa.eu/');\n"]
    for r in snaps:
        parts.append(f"IF NOT EXISTS (SELECT 1 FROM wds.source_snapshots WHERE source_id='{SOURCE_ID}' AND snapshot_sha256='{r['sha256']}')\n"
                     f"  INSERT wds.source_snapshots(source_id,snapshot_sha256,raw_file_path,retrieved_at) VALUES('{SOURCE_ID}','{r['sha256']}',"
                     f"N'{n.REL_DIR}raw/{r['snapshot_file']}','{r['retrieved_at_utc'].rstrip('Z')}');\n")
    for e in events:
        parts.append(n.insert_check("wds.policy_events", ["source_id", "source_snapshot_sha256", "event_code"], e, EVENT_FIELDS))
    for r in obligations:
        parts.append(n.insert_check("wds.vehicle_regulation_obligations", ["source_id", "source_snapshot_sha256", "obligation_id"],
                                    {**r, "min_share_pct": f"{float(r['min_share_pct']):.2f}" if r["min_share_pct"] else ""}, OBLIGATION_FIELDS))
    for table, count in (("wds.source_snapshots", len(snaps)), ("wds.policy_events", len(events)),
                         ("wds.vehicle_regulation_obligations", len(obligations))):
        parts.append(f"IF (SELECT COUNT(*) FROM {table} WHERE source_id='{SOURCE_ID}')<>{count}\n  THROW 51001, 'Unexpected row count in {table}', 1;\n")
    parts.append(f"COMMIT;\nPRINT 'LOADED snapshots={len(snaps)} events={len(events)} obligations={len(obligations)}';\n")
    return "".join(parts), snaps


def build():
    events = eu_events()
    obls = obligations(events)
    sql, snaps = sql_text(events, obls)
    snap_rows = [{k: r[k] for k in ("snapshot_file", "sha256", "bytes", "retrieved_at_utc", "source_url")} for r in snaps]
    scan, auth = scan_rows(), authenticity_rows()
    return {
        OUT / "gr_events.csv": csv_text(events, EVENT_FIELDS),
        OUT / "gr_obligations.csv": csv_text(obls, OBLIGATION_FIELDS),
        OUT / "gr_snapshots.csv": csv_text(snap_rows, list(snap_rows[0])),
        OUT / "gr_amendment_scan.csv": csv_text(scan, list(scan[0])),
        OUT / "gr_authenticity_checks.csv": csv_text(auth, list(auth[0])),
        SQL_PATH: sql,
    }


if __name__ == "__main__":
    files = build()
    if "--check" in sys.argv:
        diff = [p.name for p, c in files.items() if not p.exists() or p.read_bytes() != c.encode("utf-8")]
        print("differs:", diff)
        sys.exit(1 if diff else 0)
    OUT.mkdir(exist_ok=True)
    for path, content in files.items():
        path.write_bytes(content.encode("utf-8"))
    print({p.name: c.count("\n") for p, c in files.items()})
