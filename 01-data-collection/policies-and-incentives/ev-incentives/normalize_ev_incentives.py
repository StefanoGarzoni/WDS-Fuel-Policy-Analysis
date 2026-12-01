"""S06: build processed/ CSVs and the SQL loader from the immutable raw snapshots.

Needs `pdftotext` (xpdf/poppler) on PATH. Legal values are transcribed here from the
decrees; test_ev_incentives.py checks each one against the extracted source text.
"""
import csv, hashlib, io, subprocess
from pathlib import Path

import amendments_ev_incentives as amendments

HERE = Path(__file__).parent
SNAP = HERE / "raw" / "20261201T145812Z"
# Second acquisition (laws and earlier decrees): its file prefixes are written "g000".."g004".
GAZETTE = HERE / "raw" / "20261201T151023Z"
# Amending acts and Normattiva versions: hash-verified, not yet normalized.
AMENDMENTS = HERE / "raw" / "20261201T152746Z"
VERSIONS = HERE / "raw" / "20261201T153545Z"
OUT = HERE / "processed"
SOURCE_ID = "POLICIES_AND_INCENTIVES__EV_INCENTIVES"
PROGRAM = "MIMIT_ECOBONUS"
PROGRAM_URL = "https://www.mimit.gov.it/it/incentivi/ecobonus-automotive"


def manifest():
    """Return {file prefix: manifest row}, failing if any raw byte changed."""
    rows = {}
    for folder, mark in ((SNAP, ""), (GAZETTE, "g"), (AMENDMENTS, "m"), (VERSIONS, "v")):
        path = HERE / "raw" / f"SNAPSHOT_MANIFEST_{folder.name}.csv"
        for row in csv.DictReader(path.open(encoding="utf-8")):
            data = (HERE / "raw" / row["snapshot_file"]).read_bytes()
            if hashlib.sha256(data).hexdigest() != row["sha256"] or len(data) != int(row["bytes"]):
                raise ValueError(f"raw snapshot changed: {row['snapshot_file']}")
            rows[mark + row["snapshot_file"].split("/")[1][:3]] = row
    return rows


def pdf_text(prefix, *options):
    folder = {"g": GAZETTE, "m": AMENDMENTS}.get(prefix[0], SNAP)
    path = next(folder.glob(prefix.lstrip("gm") + "_*.pdf"))
    run = subprocess.run(["pdftotext", "-enc", "UTF-8", *options, str(path), "-"],
                         capture_output=True, check=True)
    return run.stdout.decode("utf-8")


# --- Legal events -----------------------------------------------------------------
# code, type, title, act PDF, page proving the dates, document, enacted, gazette,
# "Pubblicato sul sito" date, MIMIT list date, effective, effective proof
EVENTS = [
    ("LAW_20181230_145", "legge", "Legge 30 dicembre 2018, n. 145 (commi 1031-1064)", "g003", "g003", "2018-12-30", "2018-12-30", "2018-12-31", "", "", "2019-01-01", "g003"),
    ("DM_20190320", "decreto_interministeriale", "Decreto interministeriale 20 marzo 2019", "g002", "g002", "2019-03-20", "", "2019-04-06", "", "", "", ""),
    ("LAW_20201230_178", "legge", "Legge 30 dicembre 2020, n. 178 (art. 1, commi 652-659)", "g004", "g004", "2020-12-30", "2020-12-30", "2020-12-30", "", "", "2021-01-01", "g004"),
    ("DPCM_20220804", "dpcm", "DPCM 4 agosto 2022 (modifiche al DPCM 6 aprile 2022)", "g001", "g000", "2022-08-04", "2022-08-04", "2022-10-04", "", "", "", ""),
    ("DPCM_20220406", "dpcm", "DPCM 6 aprile 2022", "066", "023", "2022-04-06", "2022-04-06", "2022-05-16", "", "2022-04-06", "", ""),
    ("CIRC_20220516", "circolare", "Circolare 16 maggio 2022", "061", "000", "2022-05-16", "", "", "", "2022-05-16", "", ""),
    ("CIRC_20221230", "circolare", "Circolare 30 dicembre 2022", "038", "000", "2022-12-30", "", "", "", "2022-12-30", "", ""),
    ("DM_20231017", "decreto_interministeriale", "Decreto interministeriale 17 ottobre 2023", "037", "036", "2023-10-17", "", "2023-12-22", "", "2023-10-17", "", ""),
    ("CIRC_20231228", "circolare", "Circolare 28 dicembre 2023", "035", "000", "2023-12-28", "", "", "", "2023-12-28", "", ""),
    ("DPCM_20240520", "dpcm", "DPCM 20 maggio 2024", "002", "033", "2024-05-20", "2024-05-20", "2024-05-25", "", "", "2024-05-25", "032"),
    ("CIRC_20240527", "circolare", "Circolare 27 maggio 2024", "032", "000", "2024-05-27", "", "", "", "2024-05-27", "", ""),
    ("DD_20240603", "decreto_direttoriale", "Decreto direttoriale 3 giugno 2024", "030", "016", "2024-06-03", "", "2024-06-18", "", "2024-06-03", "", ""),
    ("CIRC_20240613", "circolare", "Circolare 13 giugno 2024", "028", "000", "2024-06-13", "", "", "", "2024-06-13", "", ""),
    ("DD_20240923", "decreto_direttoriale", "Decreto direttoriale 23 settembre 2024", "027", "000", "2024-09-23", "", "", "", "2024-09-24", "", ""),
    ("CIRC_20240924", "circolare", "Circolare 24 settembre 2024", "026", "000", "2024-09-24", "", "", "", "2024-09-24", "", ""),
    ("DPCM_20260610", "dpcm", "DPCM 10 giugno 2026", "025", "024", "2026-06-10", "", "2026-07-07", "2026-06-26", "", "2026-06-26", "039"),
    ("DD_20260727", "decreto_direttoriale", "Decreto direttoriale 27 luglio 2026", "039", "007", "2026-07-27", "", "", "2026-07-28", "", "", ""),
]
# MIMIT's list date usually repeats the act date (6 April for a decree gazetted 16 May), so it
# is used for public_known_date only when nothing proves publication, and is flagged.

# --- Grant terms -------------------------------------------------------------------
terms = []


def term(measure, article, category, condition, beneficiary, scrappage, component,
         amount="", percent="", cap="", price_cap="", valid_from="", valid_to="", flag="", superseded_on=""):
    terms.append(dict(measure_code=measure, article_ref=article, vehicle_category=category,
                      vehicle_condition=condition, beneficiary=beneficiary, scrappage_condition=scrappage,
                      component=component, amount_eur=amount, percent_value=percent, cap_eur=cap,
                      price_cap_eur=price_cap, valid_from=valid_from, valid_to=valid_to, superseded_on=superseded_on, quality_flag=flag))


def build_terms():
    terms.clear()
    # 2019 and 2021 budget laws, original gazette text; later wordings are separate dated rows.
    # DL 162/2019 re-sets c. 1031 from 31 December 2019 (amendments_ev_incentives.py).
    d = dict(valid_from="2019-03-01", valid_to="2021-12-31", superseded_on="2019-12-31")
    m = "LAW_20181230_145"
    for band, with_, without in (("CO2 0-20", 6000, 4000), ("CO2 21-70", 2500, 1500)):
        for scrap, amount in (("Euro 1-4", with_), ("none", without)):
            term(m, "c. 1031", "M1 new", band, "any buyer", scrap, "total", amount, price_cap=50000, **d)
    # c. 1057 names calendar year 2019.
    term(m, "c. 1057", "L1/L3 new", "electric or hybrid, up to 11 kW", "any buyer", "Euro 0-2", "percent_of_price",
         percent=30, cap=3000, valid_from="2019-01-01", valid_to="2019-12-31", superseded_on="2019-06-30")
    m = "LAW_20201230_178"
    d = dict(valid_from="2021-01-01", valid_to="2021-12-31")
    for band in ("CO2 0-20", "CO2 21-60"):
        for scrap, discount, amount in (("below Euro 6, registered before 2011", 2000, 2000), ("none", 1000, 1000)):
            term(m, "c. 652", "M1 new", f"{band}; seller discount at least EUR {discount}; adds to c. 1031 of Law 145/2018; price cap by reference to it (c. 653)",
                 "natural and legal persons", scrap, "additional", amount, **d)
    d = dict(valid_from="2021-01-01", valid_to="2021-06-30")
    term(m, "c. 654", "M1 new", "CO2 61-135; latest Euro 6; seller discount at least EUR 2000", "natural and legal persons",
         "below Euro 6, registered before 2011", "total", 1500, price_cap=40000, **d)
    table = {"battery electric": ((4000, 3200), (5600, 4800), (8000, 6400)),
             "hybrid or alternative fuel": ((2000, 1200), (2800, 2000), (4400, 2800)),
             "other fuels": ((1200, 800), (2000, 1200), (3200, 2000))}
    for index, mass in enumerate(("0-1.999 t", "2-3.299 t", "3.3-3.5 t")):
        for position, scrap in enumerate(("up to Euro 4", "none")):
            for power, values in table.items():
                term(m, "c. 657", "N1 or special M1 new", f"{power}; {mass}", "any buyer", scrap, "total",
                     values[index][position], **d)

    # DPCM 4 agosto 2022 adds to the April decree.
    m = "DPCM_20220804"
    d = dict(valid_to="2022-12-31")
    term(m, "art. 1(1)(a) f-bis", "home charger", "purchase and installation", "natural person applicant", "none",
         "percent_of_price", percent=80, cap=1500, **d)
    term(m, "art. 1(1)(a) f-bis", "home charger", "installation on condominium common parts", "domestic users", "none",
         "percent_of_price", percent=80, cap=8000, **d)
    for letter in "ab":
        term(m, "art. 1(1)(b)1", "M1 new", f"art. 2(1){letter}", "buyers with ISEE below EUR 30,000, one per household",
             "as in art. 2(1)" + letter, "percent_increase", percent=50, **d)
        term(m, "art. 1(1)(b)2", "M1 new", f"art. 2(1){letter}", "legal persons renting cars commercially, 12-month holding",
             "as in art. 2(1)" + letter, "percent_limit_of_grant", percent=50, valid_to="2024-12-31",
             superseded_on="2024-05-25", flag="WORDING_NEEDS_INTERPRETATION")

    # DPCM 6 aprile 2022, art. 2.
    # DPCM 20 maggio 2024 (art. 1) re-sets these incentives for purchases from 25 May 2024.
    d = dict(valid_to="2024-12-31", superseded_on="2024-05-25")
    m, a = "DPCM_20220406", "art. 2(1)"
    for letter, band, price, base, extra in (("a", "CO2 0-20", 35000, 3000, 2000), ("b", "CO2 21-60", 45000, 2000, 2000)):
        who = "natural persons; legal persons for commercial car sharing (art. 2(2))"
        term(m, a + letter, "M1 new", band + "; Euro 6 or higher", who, "none", "base", base, price_cap=price, **d)
        term(m, a + letter, "M1 new", band + "; Euro 6 or higher", who, "below Euro 5", "scrappage_additional", extra, price_cap=price, **d)
    term(m, a + "c", "M1 new", "CO2 61-135; Euro 6 or higher", "natural persons", "below Euro 5", "total", 2000, price_cap=35000, **d)
    term(m, a + "d", "L1e-L7e new", "not covered by letter e; Euro 5 or higher; seller discount at least 5%", "natural persons", "Euro 0-3 or mandatory re-plating", "percent_of_price", percent=40, cap=2500, **d)
    term(m, a + "e", "L1e-L7e new", "electric", "natural persons", "none", "percent_of_price", percent=30, cap=3000, **d)
    term(m, a + "e", "L1e-L7e new", "electric", "natural persons", "Euro 0-3", "percent_of_price", percent=40, cap=4000, **d)
    for category, mass, amount in (("N1 new", "up to 1.5 t", 4000), ("N1 new", "over 1.5 to 3.5 t", 6000),
                                   ("N2 new", "3.5 to 7 t", 12000), ("N2 new", "over 7 to 12 t", 14000)):
        term(m, a + "f", category, f"battery electric; {mass}", "SME freight carriers", "below Euro 4", "total", amount, **d)

    # DPCM 20 maggio 2024. In force 25 May 2024 (circolari 27 May and 13 June 2024).
    d = dict(valid_from="2024-05-25", valid_to="2024-12-31")
    m, a = "DPCM_20240520", "art. 2(1)"
    who = "natural and legal persons except ATECO 45.11.0"
    for letter, band, price, base, extras in (("a", "CO2 0-20", 35000, 6000, (5000, 4000, 3000)),
                                              ("b", "CO2 21-60", 45000, 4000, (4000, 2000, 1500))):
        condition = band + "; Euro 6 or higher"
        term(m, a + letter, "M1 new", condition, who, "none", "base", base, price_cap=price, **d)
        for scrap, extra in zip(("Euro 0-2", "Euro 3", "Euro 4"), extras):
            term(m, a + letter, "M1 new", condition, who, scrap, "scrappage_additional", extra, price_cap=price, **d)
    for scrap, amount in (("Euro 0-2", 3000), ("Euro 3", 2000), ("Euro 4", 1500)):
        term(m, a + "c", "M1 new", "CO2 61-135; Euro 6 or higher", "natural persons", scrap, "total", amount, price_cap=35000, **d)
    who = "natural and legal persons except ATECO 45.40.1"
    term(m, a + "d", "L1e-L7e new", "electric", who, "none", "percent_of_price", percent=30, cap=3000, **d)
    term(m, a + "d", "L1e-L7e new", "electric", who, "Euro 0-3", "percent_of_price", percent=40, cap=4000, **d)
    bands = ("0-1.49 t", "1.50-2.50 t", "2.51-3.49 t", "3.50-4.24 t", "4.25-7.2 t")
    for mass, without, with_, alternative, traditional in zip(
            bands, (2200, 4500, 10000, 14000, 16000), (4000, 8000, 12000, 16000, 18000),
            (1500, 2500, 3000, 4500, 5500), (1000, 1500, 2000, 3500, 4500)):
        for power, scrap, amount in (("BEV/FCEV", "none", without), ("BEV/FCEV", "up to Euro 4", with_),
                                     ("alternative fuels", "up to Euro 4", alternative),
                                     ("traditional fuels", "up to Euro 4", traditional)):
            term(m, a + "e", "N1/N2 new", f"{power}; {mass}", "SME freight carriers", scrap, "total", amount, **d)
    term(m, a + "f", "M1 used", "Euro 6 or higher; CO2 up to 160", "natural persons", "up to Euro 4", "total", 2000, price_cap=25000, **d)
    term(m, a + "h", "L1e-L7e new", "not covered by letter d; Euro 5 or higher; seller discount at least 5%", "natural persons", "Euro 0-3 or mandatory re-plating", "percent_of_price", percent=40, cap=2500, **d)
    for letter, euro5 in (("a", 8000), ("b", 5000)):
        ref = f"art. 2(1){letter}"
        term(m, "art. 3(1)", "M1 new", ref, "natural persons with ISEE below EUR 30,000", "as in " + ref, "percent_increase", percent=25, **d)
        term(m, "art. 3(2)", "M1 new", ref, "natural persons with ISEE below EUR 30,000", "Euro 5", "total", euro5, **d)
    for letter in "abc":
        term(m, "art. 4", "M1 new", f"art. 2(1){letter}", "taxi and NCC operators (de minimis)", "as in art. 2(1)" + letter, "percent_increase", percent=100, **d)
    for fuel, amount in (("LPG", 400), ("methane", 800)):
        term(m, "art. 5(1)", "M1 retrofit", f"{fuel} system; Euro 4 or higher", "natural persons", "none", "total", amount, **d)

    # DPCM 10 giugno 2026. In force 26 June 2026 (decreto direttoriale 27 July 2026).
    d = dict(valid_from="2026-06-26", valid_to="2030-03-31")
    m = "DPCM_20260610"
    bands = ("0-1.49 t", "1.50-2.39 t", "2.40-3.49 t", "3.50-4.24 t", "4.25-7.2 t")
    for mass, without, with_, traditional in zip(bands, (2000, 4500, 10000, 14000, 16000),
                                                 (4000, 8000, 14000, 18000, 20000), (2000, 3000, 4500, 8000, 10000)):
        for power, scrap, amount in (("BEV/FCEV", "none", without), ("BEV/FCEV", "up to Euro 4", with_),
                                     ("traditional fuels", "up to Euro 4", traditional)):
            term(m, "art. 3(1)", "N1/N2 new", f"{power}; {mass}", "SMEs carrying freight", scrap, "total", amount, **d)
    late = dict(valid_from="2027-01-01", valid_to="2030-03-31")
    who = "buyers except vehicle producers and traders (art. 4(2))"
    term(m, "art. 4(1)", "L1e-L7e new", "electric or hybrid", who, "none", "percent_of_price", percent=20, cap=2000, **late)
    term(m, "art. 4(1)", "L1e-L7e new", "electric or hybrid", who, "Euro 0-3 or mandatory re-plating", "percent_of_price", percent=30, cap=3000, **late)
    for fuel, amount in (("LPG", 400), ("methane", 800)):
        term(m, "art. 5(1)", "M1 retrofit", f"{fuel} system; Euro 3 or higher", "natural and legal persons except M1 dealers", "none", "total", amount, **d)
    term(m, "art. 6(1)", "home charger", "purchase and installation", "natural person applicant", "none", "percent_of_price", percent=80, cap=1500, **d)
    term(m, "art. 6(1)", "home charger", "installation on condominium common parts", "domestic users", "none", "percent_of_price", percent=80, cap=8000, **d)
    amendments.add_terms(term)
    amendments.extend_2021(term, terms)
    amendments.add_charger_extension(term)
    for number, row in enumerate(terms, 1):
        row["term_id"] = f"T{number:03d}"
    return terms


# --- Funding -------------------------------------------------------------------------
def build_funding():
    rows = []

    def fund(measure, article, item, year, kind, amount="", share="", base=""):
        rows.append(dict(funding_id=f"F{len(rows) + 1:03d}", measure_code=measure, article_ref=article,
                         measure_item=item, fiscal_year=year, funding_kind=kind, amount_eur=amount,
                         share_percent=share, base_amount_eur=base))

    for year, article, values in ((2022, "art. 3(2)a", (220, 225, 170, 10, 15, 10)),
                                  (2023, "art. 3(2)b", (230, 235, 150, 5, 15, 15)),
                                  (2024, "art. 3(2)c", (245, 245, 120, 5, 15, 20))):
        for letter, millions in zip("abcdef", values):
            fund("DPCM_20220406", article, letter, year, "annual_ceiling", millions * 1_000_000)
    # DPCM 4 agosto 2022 replaces the first sentence of the 2022 ceilings.
    for row in rows:
        if row["fiscal_year"] == 2022:
            row["funding_kind"] = "annual_ceiling_replaced"
        # The 2024 decree preamble reports DL 198/2022 cutting letter a by 40 million in 2023 and 2024.
        elif row["measure_item"] == "a":
            row["funding_kind"] = "annual_ceiling_later_reduced"
    for item, millions in zip(("a", "b", "c", "d", "e", "f", "f-bis"), (200, 205, 170, 10, 15, 10, 40)):
        fund("DPCM_20220804", "art. 1(1)(c)", item, 2022, "annual_ceiling", millions * 1_000_000)
    for year, millions in ((2019, 60), (2020, 70), (2021, 70)):
        fund("LAW_20181230_145", "c. 1041", "c. 1031", year, "annual_ceiling", millions * 1_000_000)
    fund("LAW_20181230_145", "c. 1063", "c. 1057", 2019, "annual_ceiling", 10_000_000)
    fund("LAW_20201230_178", "c. 659", "all (c. 652, 654, 657)", 2021, "refinancing_total", 420_000_000)
    for item, millions in (("c. 652", 120), ("c. 654", 250), ("c. 657", 50)):
        fund("LAW_20201230_178", "c. 659", item, 2021, "annual_ceiling", millions * 1_000_000)
    fund("LAW_20201230_178", "c. 659", "c. 657 battery electric", 2021, "reserved_subset", 10_000_000)
    m = "DPCM_20240520"
    for item, share in (("c", "94.7"), ("d", "5.3")):
        fund(m, "art. 6(1)", item, 2022, "share_of_unused", share=share, base="330278133.53")
    for item, share in (("a", "19.21"), ("b", "9.61"), ("c", "28.55"), ("d", "0.05"), ("e", "16.97"),
                        ("f", "6.40"), ("g", "16.01"), ("art. 5", "3.20")):
        fund(m, "art. 6(2)", item, 2023, "share_of_unused", share=share, base="312264475.31")
    for item, amount in (("a", 180_000_000), ("b", 110_000_000), ("h", 5_000_000), ("d", 15_000_000)):
        fund(m, "art. 6(4)", item, 2024, "reallocation", amount)
    for item, amount in (("a", 10_000_000), ("b", 4_000_000), ("c", 6_000_000)):
        fund(m, "art. 6(5)", item, 2024, "reserved_subset_for_art_4", amount)
    for fuel, share in (("methane", "30"), ("LPG", "70")):
        fund("DD_20240923", "art. 1", f"retrofit {fuel}", 2024, "share_of_residual", share=share)
    # In the 2026 decree, "conto residui 2025" is kept as kind residual_2025 with fiscal_year 2025.
    for article, item, values in (("art. 3(11)", "commercial vehicles", {2025: 40, 2027: 40, 2028: 40, 2029: 40, 2030: 20}),
                                  ("art. 4(5)", "L1e-L7e", {2027: 25, 2028: 25, 2029: 25, 2030: 15}),
                                  ("art. 5(5)", "retrofit", {2026: 4, 2027: 5, 2028: 5, 2029: 5, 2030: 1}),
                                  ("art. 6(2)", "home chargers", {2025: 10, 2026: 5, 2027: 15, 2028: 15, 2029: 15, 2030: 8}),
                                  ("art. 7(4)", "social long-term rental", {2025: 50})):
        for year, millions in values.items():
            fund("DPCM_20260610", article, item, year,
                 "residual_2025" if year == 2025 else "annual_ceiling", millions * 1_000_000)
    amendments.add_funding(fund)
    return rows


def build():
    snapshots = manifest()
    all_events = EVENTS + amendments.EVENTS
    sha = {code: snapshots[pdf]["sha256"] for code, _, _, pdf, *_ in all_events}
    base = {"source_id": SOURCE_ID}
    events = []
    for code, kind, title, pdf, proof, document, enacted, gazette, site, listed, effective, eff_proof in all_events:
        proven = [value for value in (gazette, site) if value]
        public = min(proven) if proven else listed
        basis = "PUBLICATION_STATED" if proven else "MIMIT_LIST_DATE_UNPROVEN"
        events.append({**base, "source_snapshot_sha256": sha[code], "event_code": code, "program_code": PROGRAM,
                       "event_type": kind, "event_title": title, "event_url": snapshots[pdf]["source_url"],
                       "document_date": document, "announced_date": "", "enacted_date": enacted,
                       "effective_date": effective, "gazette_publication_date": gazette,
                       "site_publication_date": site, "mimit_list_date": listed,
                       "public_known_date": public, "public_date_basis": basis,
                       "retrieved_at_utc": snapshots[pdf]["retrieved_at_utc"],
                       "date_evidence_sha256": snapshots[proof]["sha256"],
                       "effective_evidence_sha256": snapshots[eff_proof]["sha256"] if eff_proof else ""})
    program_row = {**base, "source_snapshot_sha256": snapshots["000"]["sha256"], "program_code": PROGRAM,
                   "program_name": "Ecobonus automotive", "program_url": PROGRAM_URL}
    tables = {"program": [program_row], "normative_events": events}
    for name, rows in (("grant_terms", build_terms()), ("funding", build_funding())):
        tables[name] = [{**base, "source_snapshot_sha256": sha[r["measure_code"]], "program_code": PROGRAM, **r}
                        for r in rows]
    used = {r["source_snapshot_sha256"] for rows in tables.values() for r in rows}
    by_sha = {}
    for row in snapshots.values():
        by_sha.setdefault(row["sha256"], row)
    tables["snapshots"] = [{**base, "source_snapshot_sha256": s,
                            "raw_file_path": "01-data-collection/policies-and-incentives/ev-incentives/raw/" + by_sha[s]["snapshot_file"],
                            "retrieved_at_utc": by_sha[s]["retrieved_at_utc"]} for s in sorted(used)]
    return tables


# --- S09 certified scope (CERTIFICATION.md) --------------------------------------------
# Rows touched by an open date or wording issue are loaded but not certified.
UNCERTIFIED_ACTS = {"DPCM_20260610",  # EVI-003: in force before gazette publication
                    "DD_20240923"}    # publication date not proven
UNCONFIRMED_REPLACEMENT_DATES = {"2020-01-01", "2020-08-15"}  # EVI-013, EVI-014


def certified_rows(tables):
    rows = [("grant_terms", r["term_id"]) for r in tables["grant_terms"]
            if r["quality_flag"] in ("", amendments.BY_REFERENCE) and r["measure_code"] not in UNCERTIFIED_ACTS
            and r["superseded_on"] not in UNCONFIRMED_REPLACEMENT_DATES]
    rows += [("funding", r["funding_id"]) for r in tables["funding"] if r["measure_code"] not in UNCERTIFIED_ACTS]
    rows += [("normative_events", e["event_code"]) for e in tables["normative_events"]
             if e["public_date_basis"] == "PUBLICATION_STATED" and e["event_code"] not in UNCERTIFIED_ACTS]
    return [{"table": table, "row_id": row_id} for table, row_id in rows]


def to_csv(rows):
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()


# --- SQL loader ------------------------------------------------------------------------
# csv name -> (table, key columns, {sql column: csv column})
def same(*names):
    return {n: n for n in names}


KEY = {"source_id": "source_id", "source_snapshot_sha256": "source_snapshot_sha256"}
LOADS = [
    ("program", "wds.incentive_programs", ("program_code",),
     {**KEY, **same("program_code", "program_name", "program_url")}),
    ("normative_events", "wds.policy_events", ("event_code",),
     {**KEY, **same("event_code", "program_code", "event_type", "event_title", "event_url", "document_date",
                    "announced_date", "enacted_date", "effective_date", "gazette_publication_date",
                    "site_publication_date", "mimit_list_date", "public_known_date", "public_date_basis", "date_evidence_sha256", "effective_evidence_sha256")}),
    ("grant_terms", "wds.incentive_grant_terms", ("term_id",),
     {**KEY, **same("term_id", "program_code", "measure_code", "article_ref", "vehicle_category", "vehicle_condition",
                    "beneficiary", "scrappage_condition", "component", "amount_eur", "percent_value", "cap_eur",
                    "price_cap_eur", "valid_from", "valid_to", "superseded_on", "quality_flag")}),
    ("funding", "wds.incentive_funding", ("funding_id",),
     {**KEY, **same("funding_id", "program_code", "measure_code", "article_ref", "measure_item", "fiscal_year",
                    "funding_kind", "amount_eur", "share_percent", "base_amount_eur")}),
]


def literal(value):
    return "NULL" if value == "" else "N'" + str(value).replace("'", "''") + "'"


def loader_sql(tables):
    sql = ["-- Generated by normalize_ev_incentives.py from processed/ rows. Do not edit.",
           "SET XACT_ABORT ON;\nSET NOCOUNT ON;\nBEGIN TRANSACTION;",
           f"IF NOT EXISTS (SELECT 1 FROM wds.data_sources WHERE source_id='{SOURCE_ID}')\n"
           f"  INSERT wds.data_sources(source_id,category,dataset_slug,official_url) VALUES('{SOURCE_ID}','policies-and-incentives','ev-incentives',N'{PROGRAM_URL}');"]
    for row in tables["snapshots"]:
        sha = row["source_snapshot_sha256"]
        when = row["retrieved_at_utc"].rstrip("Z")
        sql.append(f"IF NOT EXISTS (SELECT 1 FROM wds.source_snapshots WHERE source_id='{SOURCE_ID}' AND snapshot_sha256='{sha}')\n"
                   f"  INSERT wds.source_snapshots(source_id,snapshot_sha256,raw_file_path,retrieved_at) VALUES('{SOURCE_ID}','{sha}',N'{row['raw_file_path']}','{when}');")
    for name, table, key, columns in LOADS:
        rows = tables[name]
        cols = ",".join(columns)
        keys = ("source_id", "source_snapshot_sha256", *key)
        match = " AND ".join(f"t.{k}=s.{k}" for k in keys)
        # Staging copies the target column types, so comparisons are typed.
        sql.append(f"SELECT {cols} INTO #s_{name} FROM {table} WHERE 1=0;")
        for start in range(0, len(rows), 500):
            values = ",\n".join("(" + ",".join(literal(r[c]) for c in columns.values()) + ")"
                                for r in rows[start:start + 500])
            sql.append(f"INSERT #s_{name}({cols}) VALUES\n{values};")
        sql.append(f"INSERT {table}({cols}) SELECT {cols} FROM #s_{name} s WHERE NOT EXISTS (SELECT 1 FROM {table} t WHERE {match});")
        # Full-row reconciliation in both directions; any conflict or extra row rolls back.
        target = f"SELECT {cols} FROM {table} WHERE source_id='{SOURCE_ID}'"
        sql.append(f"IF EXISTS (SELECT {cols} FROM #s_{name} EXCEPT {target})\n"
                   f"   OR EXISTS ({target} EXCEPT SELECT {cols} FROM #s_{name})\n"
                   f"   OR (SELECT COUNT(*) FROM {table} WHERE source_id='{SOURCE_ID}')<>{len(rows)}\n"
                   f"  THROW 51000, 'Reconciliation failed for {table}', 1;")
        sql.append(f"PRINT 'reconciled {table}: {len(rows)} rows';")
    sql.append("COMMIT TRANSACTION;\n")
    return "\n".join(sql)


def main():
    tables = build()
    for name in ("program", "normative_events", "grant_terms", "funding"):
        file = "ev_incentives_program_snapshot" if name == "program" else "ev_incentives_" + name
        (OUT / f"{file}.csv").write_bytes(to_csv(tables[name]).encode("utf-8"))
        print(name, len(tables[name]))
    print("snapshots", len(tables["snapshots"]))
    (OUT / "ev_incentives_certified_rows.csv").write_bytes(to_csv(certified_rows(tables)).encode("utf-8"))
    # utf-8 with BOM so sqlcmd reads accented text correctly.
    (HERE / "load_ev_incentives_sqlserver.sql").write_bytes(loader_sql(tables).encode("utf-8-sig"))


if __name__ == "__main__":
    main()
