"""S06: build processed CSVs and the SQL loader from the immutable snapshot.

Restriction rows are a manual transcription (below). Each row is checked at build time against
the text of the cited annex (pdftotext 4.00 or compatible must be on PATH). Condition texts and
municipality lists are extracted mechanically. Nothing in raw/ is modified.
"""
import csv, io, re, subprocess
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).parent
RAW = ROOT / "raw"
PROCESSED = ROOT / "processed"
SQL_PATH = ROOT / "load_local_emission_zones_sqlserver.sql"
SOURCE_ID = "POLICIES_AND_INCENTIVES__LOCAL_EMISSION_ZONES"
PAGE_URL = ("https://www.regione.lombardia.it/ambiente-e-territorio/qualita-dell-aria/"
            "misure-permanenti-per-migliorare-la-qualita-dell-aria")
SNAPSHOT = "20261201T170940Z"

FILES = {
    "ANNEX_3606": "08_3_allegato1_dGR_3606_del_28_settembre_2020.pdf",
    "ACT_3606": "07_2_dGR_3606_del_28_settembre_2020.pdf",
    "ACT_1008": "40_8_dgr_n._1008_del_25-9-2023_e_allegati.pdf",
    "ANNEX_2634": "06_1_allegato1_dgr_2634_del_24-6-2024.pdf",
    "ACT_2634": "39_7_DGR_2634_24_giugno_2024_e_allegati.pdf",
    "ACT_4843": "35_2_DGR_4843_del_28-07-2025.pdf",
    "ACT_6846": "03_DGR_6846_del_28_settembre_2026_e_Allegato_1.pdf",
    "FAQ": "34_FAQ_ARIA_aggiornamento_novembre_2026_rev.pdf",
    "ZONE_1": "01_Elenco_Comuni_Fascia_1_settembre_2026.pdf",
    "ZONE_2": "02_Elenco_Comuni_Fascia_2_settembre_2026.pdf",
}

# act_code -> (enacted, stated start of its annex or "", file holding the annex,
#              next acquired act that says it replaces the annex, that act's stated start or "")
ANNEXES = {
    "DGR_3606_2020": ("2020-09-28", "2021-01-11", "ANNEX_3606", "DGR_1008_2023", "2024-04-01"),
    "DGR_1008_2023": ("2023-09-25", "2024-04-01", "ACT_1008", "DGR_2634_2024", "2024-10-01"),
    "DGR_2634_2024": ("2024-06-24", "2024-10-01", "ANNEX_2634", "DGR_4843_2025", ""),
    "DGR_6846_2026": ("2026-09-28", "", "ACT_6846", "", ""),
}

RULE_COLUMNS = ("source_id source_snapshot_sha256 restriction_id jurisdiction_code authority scheme_type act_code "
                "act_section record_type vehicle_category fuel euro_class euro_label_original area_code "
                "area_text_original zone_definition_act days_code all_day time_from time_to season_from_mmdd "
                "season_to_mmdd announced_date enacted_date effective_date effective_basis replaced_by_act "
                "replacement_effective_date evidence_page supporting_snapshot_sha256 quality_flag "
                "retrieved_at_utc").split()
CONDITION_COLUMNS = ("source_id source_snapshot_sha256 jurisdiction_code act_code section_letter condition_type "
                     "text_original enacted_date retrieved_at_utc").split()
ZONE_COLUMNS = ("source_id source_snapshot_sha256 jurisdiction_code zone_code list_position municipality_name_original "
                "province_code list_vintage_original zonation_act_stated retrieved_at_utc").split()


@lru_cache(maxsize=None)
def manifest():
    rows = {}
    for path in sorted(RAW.glob("SNAPSHOT_MANIFEST_*.csv")):
        with open(path, encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                if row["status"] == "ok":
                    rows[row["snapshot_file"]] = row
    return rows


def meta(key):
    return manifest()[f"{SNAPSHOT}/{FILES[key]}"]


@lru_cache(maxsize=None)
def pdf_pages(key, mode="-layout"):
    result = subprocess.run(["pdftotext", mode, "-enc", "UTF-8", str(RAW / SNAPSHOT / FILES[key]), "-"],
                            capture_output=True, check=True)
    return tuple(result.stdout.decode("utf-8").split("\f"))


def flat(text):
    """One line of text without page numbers and signature footers."""
    lines = [line for line in text.replace("\f", "\n").split("\n")
             if not re.fullmatch(r"\s*(\d{1,2}|Documento firmato digitalmente.*)\s*", line)]
    return re.sub(r"\s+", " ", " ".join(lines)).strip()


def annex_text(key):
    text = flat("\f".join(pdf_pages(key)))
    text = text[text.index("MODALITÀ DI LIMITAZIONE"):]
    for end in ("****", "Allegato 2 – d.G.R"):
        if end in text:
            text = text[:text.index(end)]
    return text.strip()


HEADINGS = [("A", r"A\) Misure strutturali"), ("B", r"B\) Ambito di applicazione"),
            ("MOVE_IN", r"[A-G]\) Limitazione chilometrica MOVE-IN"), ("EXCLUSION", r"[A-G]\) Esclusione dalle limitazioni"),
            ("DEROGATION", r"[A-G]\) Deroghe dalle limitazioni"), ("SUSPENSION", r"[A-G]\) Sospensione del provvedimento"),
            ("ENFORCEMENT", r"[A-G]\) Controlli e sanzioni")]
CONDITION_TYPES = {"B": "APPLICATION_AREA", "MOVE_IN": "ALTERNATIVE_MOVE_IN"}


def sections(key):
    text = annex_text(key)
    found = sorted((m.start(), name) for name, pattern in HEADINGS for m in [re.search(pattern, text)] if m)
    ends = [start for start, _ in found[1:]] + [len(text)]
    return {name: text[start:end].strip() for (start, name), end in zip(found, ends)}


def subsections(key):
    a = sections(key)["A"]
    i2, i3 = a.index("A2) motoveicoli"), a.index("A3) autobus")
    return {"A1": a[:i2], "A2": a[i2:i3], "A3": a[i3:]}


def page_of(key, section, quote):
    """1-based page holding the quote, searching from the heading of the given section."""
    heading = {"A1": "A1) autoveicoli", "A2": "A2) motoveicoli", "A3": "A3) autobus"}[section]
    started = in_annex = False
    for number, page in enumerate(pdf_pages(key), 1):
        text = flat(page)
        if "MODALITÀ DI LIMITAZIONE" in text:
            in_annex = True
        if in_annex and not started and heading in text:
            started, text = True, text[text.index(heading):]
        if started and quote in text:
            return number
    # A quote split across two pages is attributed to the page where it starts.
    joined = [flat(p) for p in pdf_pages(key)]
    for number in range(1, len(joined)):
        if quote in joined[number - 1] + " " + joined[number]:
            return number
    raise ValueError(f"{key} {section}: quote not found: {quote}")


WEEKDAYS = "MON_FRI_EXCL_MIDWEEK_HOLIDAYS"
DAY_HOURS = ("nelle giornate dal lunedì al venerdì, escluse quelle festive infrasettimanali, dalle ore 7,30 alle ore 19,30, ")
ALL_YEAR = "dal 1° gennaio al 31 dicembre"
WINTER = "dal 1° ottobre al 31 marzo"

# area_code -> words that the application-area bullet must contain
AREAS = {
    "FASCIA_1_2_MUNICIPALITIES": "nei Comuni appartenenti alle Fasce 1 e 2",
    "FASCIA_1_2_URBAN_AREAS": "nelle aree urbane dei Comuni appartenenti alla Fascia 1 e alla Fascia 2",
    "FASCIA_1_URBAN_AND_FASCIA_2_OVER_30000_URBAN":
        "nelle aree urbane dei Comuni appartenenti alla Fascia 1 e dei Comuni con popolazione superiore a 30.000 abitanti",
    "REGION": "a tutto il territorio regionale",
    "FASCIA_1_MUNICIPALITIES": "nei Comuni appartenenti alla Fascia 1",
}


def area_bullet(key, subject):
    """The bullet of section B whose text matches the vehicle subject."""
    body = sections(key)["B"].split("Il fermo della circolazione")[0]
    bullets = [b.strip(" ;.,") for b in body.split("•")[1:]]
    matches = [b for b in bullets if re.search(subject, b)]
    if len(matches) != 1:
        raise ValueError(f"{key}: {len(matches)} area bullets for {subject}")
    return matches[0]


def car_classes(act):
    """(fuels, euro class, printed label, subject regex of its area bullet, area, season)."""
    if act == "DGR_3606_2020":
        return [
            (("petrol", "diesel"), 0, "Euro 0 benzina o diesel", r"Euro 0 benzina", "FASCIA_1_2_MUNICIPALITIES", None),
            (("petrol", "diesel"), 1, "Euro 1 benzina o diesel", r"Euro 0 benzina", "FASCIA_1_2_MUNICIPALITIES", None),
            (("diesel",), 2, "Euro 2 diesel", r"Euro 0 benzina", "FASCIA_1_2_MUNICIPALITIES", None),
            (("diesel",), 3, "Euro 3 diesel", r"autoveicoli Euro 3", "FASCIA_1_2_URBAN_AREAS", None),
            (("diesel",), 4, "Euro 4 diesel", r"autoveicoli Euro 4", "FASCIA_1_URBAN_AND_FASCIA_2_OVER_30000_URBAN", WINTER),
        ]
    fuels = ("petrol", "natural_gas", "lpg", "diesel")
    return [
        (fuels, 0, "Euro 0 benzina, metano, GPL o diesel", r"Euro 0 benzina", "FASCIA_1_2_MUNICIPALITIES", None),
        (fuels, 1, "Euro 1/I benzina, metano, GPL o diesel", r"Euro 0 benzina", "FASCIA_1_2_MUNICIPALITIES", None),
        (("diesel",), 2, "Euro 2/II diesel", r"Euro 0 benzina", "FASCIA_1_2_MUNICIPALITIES", None),
        (("diesel",), 3, "Euro 3/III diesel", r"autoveicoli Euro 3", "FASCIA_1_2_URBAN_AREAS", None),
        (("diesel",), 4, "Euro 4/IV diesel", r"autoveicoli Euro 4", "FASCIA_1_URBAN_AND_FASCIA_2_OVER_30000_URBAN", None),
    ]


def base_row(act, key, **values):
    row = dict.fromkeys(RULE_COLUMNS, "")
    row.update(source_id=SOURCE_ID, source_snapshot_sha256=meta(key)["sha256"], jurisdiction_code="IT-25",
               authority="Regione Lombardia", scheme_type="REGIONAL_PERMANENT_LIMITATION", act_code=act,
               retrieved_at_utc=meta(key)["retrieved_at_utc"].rstrip("Z"))
    row.update({k: str(v) for k, v in values.items()})
    return row


def annex_rules(act):
    enacted, start, key, replaced_by, replaced_on = ANNEXES[act]
    parts = subsections(key)
    common = dict(enacted_date=enacted, replaced_by_act=replaced_by, replacement_effective_date=replaced_on)
    version = dict(effective_date=start,
                   effective_basis="STATED_ANNEX_START" if start else "BURL_PUBLICATION_DATE_NOT_ACQUIRED")

    def rule(section, category, fuel, euro, label, subject, area, season, all_day, record="ANNEX_RULE", **extra):
        quote = f"“{label}”" if label.startswith("Euro") and section != "A2" else label
        if quote not in parts[section]:
            raise ValueError(f"{act} {section}: label not in annex: {label}")
        bullet = area_bullet(key, subject)
        if AREAS[area] not in bullet:
            raise ValueError(f"{act}: area {area} not supported by: {bullet}")
        return base_row(act, key, act_section=section, record_type=record, vehicle_category=category, fuel=fuel,
                        euro_class=euro, euro_label_original=label, area_code=area, area_text_original=bullet,
                        zone_definition_act="DGR 2578/14" if "2578/14" in bullet else "",
                        days_code="ALL_DAYS" if all_day else WEEKDAYS, all_day=int(all_day),
                        time_from="" if all_day else "07:30", time_to="" if all_day else "19:30",
                        season_from_mmdd="10-01" if season == WINTER else "01-01",
                        season_to_mmdd="03-31" if season == WINTER else "12-31",
                        evidence_page=page_of(key, section, quote), **{**common, **version, **extra})

    rows = []
    for fuels, euro, label, subject, area, season in car_classes(act):
        sentence = DAY_HOURS + (season or ALL_YEAR)
        # The governing time sentence is the last one printed before the class label.
        before = parts["A1"][:parts["A1"].index(f"“{label}”")]
        if before.rfind(DAY_HOURS) != before.rfind(sentence):
            raise ValueError(f"{act}: time regime does not govern {label}")
        rows += [rule("A1", "AUTOVEICOLI_EXCL_TPL_M3", fuel, euro, label, subject, area, season, False)
                 for fuel in fuels]
    # Two-stroke mopeds and motorcycles; the source states no fuel.
    for euro, subject, area, season, all_day in ((0, r"due tempi Euro 0", "REGION", None, True),
                                                 (1, r"due tempi Euro 1", "FASCIA_1_MUNICIPALITIES", WINTER, False)):
        label = f"ciclomotori a due tempi di classe Euro {euro}"
        sentence = "24 ore su 24" if all_day else DAY_HOURS + WINTER
        bullet = [b for b in parts["A2"].split("•") if label in b]
        if len(bullet) != 1 or sentence not in bullet[0]:
            raise ValueError(f"{act}: motorcycle time regime not found")
        rows.append(rule("A2", "MOTORCYCLES_MOPEDS_TWO_STROKE", "not_stated", euro, label, subject, area, season, all_day))
    roman = {0: "0", 1: "1/I", 2: "2/II"} if act != "DGR_3606_2020" else {0: "0", 1: "1", 2: "2"}
    if "(24 ore su 24) permanentemente tutto l’anno" not in parts["A3"]:
        raise ValueError(f"{act}: bus time regime not found")
    rows += [rule("A3", "BUS_M3_TPL", "diesel", euro, f"Euro {roman[euro]} diesel", r"autobus", "REGION", None, True)
             for euro in (0, 1, 2)]
    if act == "DGR_2634_2024":
        for category, text, date in (
                ("M1", "per gli autoveicoli di categoria M1 (autovetture): dal 1° ottobre 2025", "2025-10-01"),
                ("M2_N1_N2", "N1 e N2 (autoveicoli adibiti al trasporto di merci fino a 12 tonn): dal 1° ottobre 2026", "2026-10-01"),
                ("N3_M3", "per tutti gli altri autoveicoli (cat. N3 e M3): dal 1° ottobre 2027", "2027-10-01")):
            if text not in parts["A1"] or DAY_HOURS + ALL_YEAR not in parts["A1"].split("ulteriori limitazioni")[1]:
                raise ValueError(f"Euro 5 calendar text not found: {category}")
            rows.append(rule("A1", category, "diesel", 5, "Euro 5/V diesel", r"autoveicoli Euro 5/V",
                             "FASCIA_1_URBAN_AND_FASCIA_2_OVER_30000_URBAN", None, False, "ANNEX_SCHEDULED_RULE",
                             effective_date=date, effective_basis="STATED_RULE_CALENDAR",
                             quality_flag="PLANNED_DATE_CALENDAR_LATER_CHANGED"))
    return rows


def only_page(key, text):
    found = [number for number, page in enumerate(pdf_pages(key), 1) if text in flat(page)]
    if len(found) != 1:
        raise ValueError(f"{key}: text on pages {found}: {text}")
    return found[0]


def require(key, text):
    if text not in flat("\f".join(pdf_pages(key))):
        raise ValueError(f"{key}: text not found: {text}")


def euro5_later_acts():
    """Euro 5 diesel calendar of DGR 4843/2025 and postponement of DGR 6846/2026."""
    require("ACT_4843", "di posticipare di un anno, in adeguamento alle disposizioni nazionali")
    require("ACT_4843", "aree urbane dei Comuni con popolazione superiore a 100.000 abitanti e individuati")
    require("ACT_4843", "nei Comuni di Milano, Brescia, Monza e Bergamo")
    rows = []
    for category, text, date in (
            ("M1", "per gli autoveicoli di categoria M1 (autovetture): dal 1° ottobre 2026", "2026-10-01"),
            ("M2_N1_N2", "N1 e N2 (autoveicoli adibiti al trasporto di merci fino a 12 tonn): dal 1° ottobre 2027", "2027-10-01"),
            ("N3_M3", "per tutti gli altri autoveicoli (cat. N3 e M3): dal 1° ottobre 2028", "2028-10-01")):
        require("ACT_6846", text)
        rows.append(base_row(
            "DGR_4843_2025", "ACT_6846", act_section="RECITAL_OF_DGR_6846", record_type="SCHEDULE_RESTATED_BY_LATER_ACT",
            vehicle_category=category, fuel="diesel", euro_class=5, euro_label_original="Euro 5/V diesel",
            area_code="URBAN_AREAS_OVER_100000_MILANO_BRESCIA_MONZA_BERGAMO",
            area_text_original="aree urbane dei Comuni con popolazione superiore a 100.000 abitanti (Milano, Brescia, Monza e Bergamo)",
            enacted_date="2025-07-28", effective_date=date, effective_basis="STATED_RULE_CALENDAR",
            replaced_by_act="DGR_6846_2026", evidence_page=only_page("ACT_6846", text), supporting_snapshot_sha256=meta("ACT_4843")["sha256"],
            quality_flag="CALENDAR_FROM_LATER_ACT_ANNEX_NOT_ACQUIRED"))
    require("ACT_6846", "DELIBERA 1. di disporre, in attuazione del decreto-legge approvato nel Consiglio dei Ministri del 24 "
            "settembre 2026, il rinvio delle limitazioni")
    require("ACT_6846", "diesel Euro 5 al 1° ottobre 2027")
    rows.append(base_row(
        "DGR_6846_2026", "ACT_6846", act_section="DELIBERA_1", record_type="POSTPONEMENT",
        vehicle_category="NOT_BROKEN_DOWN", fuel="diesel", euro_class=5, euro_label_original="veicoli diesel Euro 5",
        area_code="NOT_STATED", enacted_date="2026-09-28", effective_date="2027-10-01",
        effective_basis="STATED_POSTPONED_DATE",
        evidence_page=only_page("ACT_6846", "DELIBERA 1. di disporre"),
        quality_flag="NO_CATEGORY_AREA_OR_HOURS_IN_OPERATIVE_POINT"))
    return rows


def rules():
    rows = [row for act in ANNEXES for row in annex_rules(act)] + euro5_later_acts()
    order = {"DGR_3606_2020": 0, "DGR_1008_2023": 1, "DGR_2634_2024": 2, "DGR_4843_2025": 3, "DGR_6846_2026": 4}
    rows.sort(key=lambda r: order[r["act_code"]])
    for number, row in enumerate(rows, 1):
        row["restriction_id"] = f"R{number:03d}"
    return rows


def conditions():
    rows = []
    for act, (enacted, _, key, _, _) in ANNEXES.items():
        for name, text in sections(key).items():
            if name == "A":
                continue
            rows.append(dict(source_id=SOURCE_ID, source_snapshot_sha256=meta(key)["sha256"], jurisdiction_code="IT-25",
                             act_code=act, section_letter=text[0], condition_type=CONDITION_TYPES.get(name, name),
                             text_original=text, enacted_date=enacted,
                             retrieved_at_utc=meta(key)["retrieved_at_utc"].rstrip("Z")))
    return rows


def zone_entries(key):
    """(position, name, province) as printed, from the content-order text of a municipality list."""
    text = "\n".join(pdf_pages(key, "-raw"))
    text = text[text.index("PROVINCIA") + len("PROVINCIA"):]
    text = re.sub(r"\n\d\s*(?=\n|$)", "\n", text)  # single-digit lines are page numbers
    pattern = r"(?:^|\n)\s*(\d+)\s+(.+?)\s+(BG|BS|CO|CR|LC|LO|MB|MI|MN|PV|SO|VA)(?=\s*\n|\s*$)"
    return [(int(n), re.sub(r"\s+", " ", name).strip(), province) for n, name, province in re.findall(pattern, text, re.S)]


def zones():
    rows = []
    for number in (1, 2):
        key = f"ZONE_{number}"
        require(key, "aggiornato a settembre 2026")
        require(key, "DGR n. 5444 del 1/12/2025")
        rows += [dict(source_id=SOURCE_ID, source_snapshot_sha256=meta(key)["sha256"], jurisdiction_code="IT-25",
                      zone_code=f"FASCIA_{number}", list_position=str(position), municipality_name_original=name,
                      province_code=province, list_vintage_original="settembre 2026",
                      zonation_act_stated="DGR 5444/2025", retrieved_at_utc=meta(key)["retrieved_at_utc"].rstrip("Z"))
                 for position, name, province in zone_entries(key)]
    return rows


def csv_text(rows, columns):
    out = io.StringIO()
    writer = csv.DictWriter(out, columns, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


def literal(value):
    return "NULL" if value == "" else "N'" + value.replace("'", "''") + "'"


TABLES = (  # table, columns, key columns, builder
    ("access_restrictions", RULE_COLUMNS, ("restriction_id",), rules),
    ("access_restriction_conditions", CONDITION_COLUMNS, ("act_code", "condition_type"), conditions),
    ("access_restriction_zone_municipalities", ZONE_COLUMNS, ("zone_code", "list_position"), zones),
)


def sql_text(data):
    used = {r["source_snapshot_sha256"] for rows in data.values() for r in rows}
    used |= {r.get("supporting_snapshot_sha256", "") for rows in data.values() for r in rows} - {""}
    by_sha = {}
    for name, row in sorted(manifest().items()):
        by_sha.setdefault(row["sha256"], (name, row))
    parts = [f"""-- Generated by normalize_local_emission_zones.py. Insert-only; a differing stored row aborts the load.
SET NOCOUNT ON; SET XACT_ABORT ON;
BEGIN TRANSACTION;
DECLARE @s varchar(64)='{SOURCE_ID}', @n int;
IF NOT EXISTS(SELECT 1 FROM wds.data_sources WHERE source_id=@s)
 INSERT wds.data_sources(source_id,category,dataset_slug,official_url) VALUES(@s,'policies-and-incentives','local-emission-zones','{PAGE_URL}');
"""]
    for sha in sorted(used):
        name, row = by_sha[sha]
        parts.append(f"IF NOT EXISTS(SELECT 1 FROM wds.source_snapshots WHERE source_id=@s AND snapshot_sha256='{sha}')\n"
                     f" INSERT wds.source_snapshots(source_id,snapshot_sha256,raw_file_path,retrieved_at) VALUES(@s,'{sha}',"
                     f"{literal('raw/' + name)},'{row['retrieved_at_utc'].rstrip('Z')}');\n")
    for number, (table, columns, keys, _) in enumerate(TABLES):
        cols, temp, rows = ",".join(columns), f"#in{number}", data[table]
        parts.append(f"SELECT TOP 0 {cols} INTO {temp} FROM wds.{table};\n")
        for start in range(0, len(rows), 500):
            values = ",\n".join("(" + ",".join(literal(r[c]) for c in columns) + ")" for r in rows[start:start + 500])
            parts.append(f"INSERT {temp}({cols}) VALUES\n{values};\n")
        match = " AND ".join(f"t.{k}=i.{k}" for k in ("source_id", "source_snapshot_sha256") + keys)
        parts.append(f"""INSERT wds.{table}({cols})
SELECT {cols} FROM {temp} i WHERE NOT EXISTS(SELECT 1 FROM wds.{table} t WHERE {match});
PRINT CONCAT('{table} inserted=',@@ROWCOUNT);
-- full-column reconciliation in both directions (EXCEPT treats NULLs as equal)
IF EXISTS(SELECT {cols} FROM {temp} EXCEPT SELECT {cols} FROM wds.{table} WHERE source_id=@s)
 OR EXISTS(SELECT {cols} FROM wds.{table} WHERE source_id=@s EXCEPT SELECT {cols} FROM {temp})
 THROW 51400, 'local-emission-zones reconciliation failed: {table}', 1;
SET @n=(SELECT COUNT(*) FROM wds.{table} WHERE source_id=@s);
IF @n<>{len(rows)} THROW 51401, 'local-emission-zones row count differs: {table}', 1;
PRINT CONCAT('{table} reconciled=',@n);
""")
    parts.append("COMMIT;\n")
    return "".join(parts)


def build():
    return {table: builder() for table, _, _, builder in TABLES}


def outputs(data):
    files = {PROCESSED / f"{table}.csv": csv_text(data[table], columns) for table, columns, _, _ in TABLES}
    files[SQL_PATH] = sql_text(data)
    return files


if __name__ == "__main__":
    built = build()
    PROCESSED.mkdir(exist_ok=True)
    for path, content in outputs(built).items():
        path.write_bytes(content.encode("utf-8"))
    print({table: len(rows) for table, rows in built.items()})
