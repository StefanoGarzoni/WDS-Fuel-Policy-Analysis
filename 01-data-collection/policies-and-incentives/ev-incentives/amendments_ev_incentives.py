"""S06: dated versions created by the 2019-2022 amending acts (see AMENDMENTS_INVENTORY.md).

Used by normalize_ev_incentives.py. Prefix "mNNN" is a file in raw/20261201T152746Z,
"vNNN" in raw/20261201T153545Z. Each value was read in the cited Gazette PDF.
"""

# Same tuple layout as EVENTS in normalize_ev_incentives.py:
# code, type, title, act PDF, page proving the dates, document, enacted, gazette,
# "Pubblicato sul sito" date, MIMIT list date, effective, effective proof
EVENTS = [
    ("LAW_20190628_58", "legge_conversione", "Legge 28 giugno 2019, n. 58 (DL 34/2019, art. 10-bis)", "m016", "m016", "2019-06-28", "", "2019-06-29", "", "", "2019-06-30", "m002"),
    ("DL_20191230_162", "decreto_legge", "Decreto-legge 30 dicembre 2019, n. 162 (art. 12)", "m018", "m018", "2019-12-30", "", "2019-12-31", "", "", "2019-12-31", "m004"),
    # Normattiva dates this version 2020-01-01, before the conversion law was gazetted (EVI-013).
    ("LAW_20200228_8", "legge_conversione", "Legge 28 febbraio 2020, n. 8 (DL 162/2019, art. 12(2-bis))", "m019", "m019", "2020-02-28", "", "2020-02-29", "", "", "2020-01-01", "m005"),
    ("LAW_20200717_77", "legge_conversione", "Legge 17 luglio 2020, n. 77 (DL 34/2020, artt. 44 e 44-bis)", "m021", "m021", "2020-07-17", "", "2020-07-18", "", "", "2020-07-19", "m006"),
    ("DL_20200814_104", "decreto_legge", "Decreto-legge 14 agosto 2020, n. 104 (art. 74)", "m022", "m022", "2020-08-14", "", "2020-08-14", "", "", "2020-08-15", "v006"),
    ("LAW_20201013_126", "legge_conversione", "Legge 13 ottobre 2020, n. 126 (DL 104/2020, art. 74-bis)", "m023", "m023", "2020-10-13", "", "2020-10-13", "", "", "2020-10-14", "m007"),
    ("LAW_20210723_106", "legge_conversione", "Legge 23 luglio 2021, n. 106 (DL 73/2021, art. 73-quinquies)", "m025", "m025", "2021-07-23", "", "2021-07-24", "", "", "2021-07-25", "v002"),
    ("DL_20211021_146", "decreto_legge", "Decreto-legge 21 ottobre 2021, n. 146 (art. 7)", "m028", "m028", "2021-10-21", "", "2021-10-21", "", "", "", ""),
    ("LAW_20211109_156", "legge_conversione", "Legge 9 novembre 2021, n. 156 (DL 121/2021, art. 8)", "m027", "m027", "2021-11-09", "", "2021-11-09", "", "", "2021-11-10", "m008"),
    ("LAW_20211230_234", "legge", "Legge 30 dicembre 2021, n. 234 (art. 1, comma 810 e proroga)", "m029", "m029", "2021-12-30", "", "2021-12-31", "", "", "2022-01-01", "m009"),
    ("DL_20221229_198", "decreto_legge", "Decreto-legge 29 dicembre 2022, n. 198 (art. 12, comma 3)", "m030", "m013", "2022-12-29", "", "2022-12-29", "", "", "2022-12-30", "m013"),
]

# Pages of each Gazette issue that hold the amendment (checked by the tests).
PAGES = {"LAW_20190628_58": (107, 107), "DL_20191230_162": (12, 12), "LAW_20200228_8": (17, 18),
         "LAW_20200717_77": (101, 103), "DL_20200814_104": (38, 39), "LAW_20201013_126": (33, 33),
         "LAW_20210723_106": (51, 52), "DL_20211021_146": (8, 8), "LAW_20211230_234": (154, 154),
         "DL_20221229_198": (13, 13), "LAW_20211109_156": (23, 23)}

# Acts that apply an earlier act's values "alle medesime condizioni" or by reference.
VALUES_FROM = {("DL_20191230_162", "art. 12(1)"): "LAW_20190628_58",
               ("DL_20191230_162", "art. 12(2)"): "LAW_20181230_145",
               ("LAW_20201230_178", "c. 691"): "LAW_20200717_77",
               ("LAW_20211109_156", "art. 8(1-bis)"): "LAW_20201013_126",
               ("LAW_20211230_234", "b-bis extension"): "LAW_20201013_126",
               ("DL_20221229_198", "art. 12(3)"): "DPCM_20220804"}
BY_REFERENCE = "VALUES_BY_REFERENCE"


def add_terms(term):
    relatives = "any buyer"
    moto = "electric or hybrid"
    scrap_old = "Euro 0-3 or mandatory re-plating"

    # c. 1057, year 2019, as replaced by L 58/2019: all L categories, scrappage required.
    term("LAW_20190628_58", "art. 10-bis", "L1e-L7e new", moto, relatives, scrap_old, "percent_of_price",
         percent=30, cap=3000, valid_from="2019-06-30", valid_to="2019-12-31")
    # DL 162/2019 repeats it for 2020 until L 77/2020 replaces c. 1057.
    term("DL_20191230_162", "art. 12(1)", "L1e-L7e new", moto, relatives, scrap_old, "percent_of_price",
         percent=30, cap=3000, valid_from="2020-01-01", valid_to="2020-12-31", superseded_on="2020-07-19", flag=BY_REFERENCE)
    who = "any buyer; at most 500 vehicles per buyer in the year; state-aid rules apply"
    for scrap, percent, cap in (("none", 30, 3000), (scrap_old, 40, 4000)):
        term("LAW_20200717_77", "art. 44-bis", "L1e-L7e new", moto, who, scrap, "percent_of_price",
             percent=percent, cap=cap, valid_from="2020-07-19", valid_to="2020-12-31")
        # Comma 691 of Law 178/2020 repeats c. 1057 for 2021-2026.
        term("LAW_20201230_178", "c. 691", "L1e-L7e new", moto, who, scrap, "percent_of_price",
             percent=percent, cap=cap, valid_from="2021-01-01", valid_to="2026-12-31", flag=BY_REFERENCE)

    # c. 1031 (a)-(b): DL 162/2019 widens scrappage to Euro 0-4; L 8/2020 changes the second band.
    for measure, article, second, start, replaced, flag in (
            ("DL_20191230_162", "art. 12(2)", "CO2 21-70", "2019-12-31", "2020-01-01", BY_REFERENCE),
            ("LAW_20200228_8", "art. 12(2-bis)", "CO2 21-60", "2020-01-01", "", "EFFECTIVE_DATE_CONFLICT")):
        for band, with_, without in (("CO2 0-20", 6000, 4000), (second, 2500, 1500)):
            for scrap, amount in (("Euro 0-4", with_), ("none", without)):
                # The L 8/2020 tables restate band and amount; scrappage wording is DL 162's.
                term(measure, article, "M1 new", band + "; price cap by reference to c. 1031", relatives, scrap, "total", amount,
                     valid_from=start, valid_to="2021-12-31", superseded_on=replaced, flag=flag)

    # DL 34/2020 art. 44(1-bis): extra M1 grants, 1 August - 31 December 2020, on top of c. 1031.
    scrapped = "vehicle registered before 2010 or over 10 years old"
    for measure, article, bands, with_, without, start, replaced, flag in (
            ("LAW_20200717_77", "art. 44(1-bis)", ("0-20", "21-60", "61-110"), (2000, 2000, 1500), (1000, 1000, 750),
             "2020-08-01", "2020-08-15", ""),
            ("DL_20200814_104", "art. 74(1)", ("0-20", "21-60", "61-90", "91-110"), (2000, 2000, 1750, 1500),
             (1000, 1000, 1000, 750), "2020-08-15", "", "AUG_1_14_TABLE_UNCONFIRMED")):
        for position, band in enumerate(bands):
            high = band.startswith(("61", "91"))
            limit = "latest Euro 6; price below EUR 40,000" if high else "price cap by reference to c. 1031"
            for scrap, discount, values in ((scrapped, 2000, with_), ("none", 1000, without)):
                term(measure, article, "M1 new", f"CO2 {band}; {limit}; seller discount at least EUR {discount}",
                     "natural and legal persons", scrap, "additional", values[position],
                     price_cap=40000 if high and measure == "LAW_20200717_77" else "",
                     valid_from=start, valid_to="2020-12-31", superseded_on=replaced, flag=flag)

    # c. 1031(b-bis): electric retrofit, three wordings.
    for measure, article, owner, start, end, replaced, flag in (
            ("LAW_20201013_126", "art. 74-bis", "whoever type-approves the retrofit", "2020-10-14", "2021-12-31", "2021-11-10", ""),
            ("LAW_20211109_156", "art. 8(1-bis)", "vehicle owners installing the retrofit", "2021-11-10", "2021-12-31", "2022-01-01", BY_REFERENCE),
            ("LAW_20211230_234", "b-bis extension", "vehicle owners installing the retrofit", "2022-01-01", "2022-12-31", "", BY_REFERENCE)):
        category = "M1/M2/M3/N1 electric retrofit"
        term(measure, article, category, "retrofit cost", owner, "none", "percent_of_price", percent=60, cap=3500,
             valid_from=start, valid_to=end, superseded_on=replaced, flag=flag)
        term(measure, article, category, "stamp duty and provincial registration tax", owner, "none", "percent_of_taxes",
             percent=60, valid_from=start, valid_to=end, superseded_on=replaced, flag=flag)

    # Law 178/2020 c. 77: 40% for low-ISEE households; re-worded by L 156/2021 (one vehicle each).
    for measure, article, who, start, replaced in (
            ("LAW_20201230_178", "c. 77", "households with ISEE below EUR 30,000", "2021-01-01", "2021-11-10"),
            ("LAW_20211109_156", "art. 8(3-bis)", "one person per household with ISEE below EUR 30,000", "2021-11-10", "")):
        term(measure, article, "M1 new", "battery electric up to 150 kW; share of cost borne by buyer; not cumulable",
             who, "none", "percent_of_price", percent=40, price_cap=30000, valid_from=start, valid_to="2021-12-31",
             superseded_on=replaced, flag="SUBJECT_TO_EU_AUTHORISATION")

    # DL 73/2021 art. 73-quinquies as converted: extends c. 654 and c. 657, adds a used-car grant.
    window = dict(valid_from="2021-07-25", valid_to="2021-12-31")
    used = "used, first registration in Italy; Euro 6; market price"
    for band, amount in (("0-60", 2000), ("61-90", 1000), ("91-160", 750)):
        term("LAW_20210723_106", "art. 73-quinquies(2)d", "M1 used", f"{used}; CO2 {band}", "natural persons",
             "registered before 2011 or over 10 years old", "total", amount, price_cap=25000, **window)


def extend_2021(term, terms):
    """L 106/2021 moves the end of c. 654 and c. 657 from 30 June to 31 December 2021."""
    for row in [r for r in terms if r["measure_code"] == "LAW_20201230_178" and r["article_ref"] in ("c. 654", "c. 657")]:
        term("LAW_20210723_106", "art. 73-quinquies(1) " + row["article_ref"], row["vehicle_category"],
             row["vehicle_condition"], row["beneficiary"], row["scrappage_condition"], row["component"],
             row["amount_eur"], price_cap=row["price_cap_eur"], valid_from="2021-07-25", valid_to="2021-12-31",
             flag="PERIOD_JUL_1_24_UNCONFIRMED")


def add_funding(fund):
    million = 1_000_000
    fund("LAW_20201230_178", "c. 78", "c. 77", 2021, "annual_ceiling", 20 * million)
    fund("LAW_20211109_156", "art. 8(3-bis)", "c. 77", 2021, "annual_ceiling_restated", 20 * million)
    for year, millions in zip(range(2021, 2027), (20, 20, 20, 30, 30, 30)):
        fund("LAW_20201230_178", "c. 691", "c. 1057", year, "annual_ceiling", millions * million)
    fund("DL_20191230_162", "art. 12(1)", "c. 1057", 2020, "annual_ceiling", 8 * million)
    for year, millions in ((2020, 100), (2021, 200)):
        fund("LAW_20200717_77", "art. 44(1)", "c. 1031 fund", year, "fund_increase", millions * million)
    fund("LAW_20200717_77", "art. 44(1-octies)", "art. 44(1-bis)", 2020, "fund_increase", 50 * million)
    fund("DL_20200814_104", "art. 74(2)", "c. 1031 fund", 2020, "fund_increase", 400 * million)
    fund("DL_20200814_104", "art. 74(2)", "art. 44(1-bis)", 2020, "reserved_subset", 300 * million)
    for item, millions in (("art. 44(1-bis) 0-60", 50), ("art. 44(1-bis) 61-90", 150), ("art. 44(1-bis) 91-110", 100)):
        fund("DL_20200814_104", "art. 74(2)", item, 2020, "split_of_reserved_subset", millions * million)
    for year, millions in ((2020, 3), (2021, 12)):
        fund("LAW_20201013_126", "art. 74-bis(3)", "c. 1031(b-bis)", year, "earmark_within_fund", millions * million)
    fund("LAW_20210723_106", "art. 73-quinquies(2)", "all", 2021, "fund_increase", 350 * million)
    for item, millions in (("c. 652 0-60", 60), ("c. 654", 200), ("c. 657", 50), ("art. 73-quinquies(2)d used M1", 40)):
        fund("LAW_20210723_106", "art. 73-quinquies(2)", item, 2021, "annual_ceiling", millions * million)
    fund("LAW_20210723_106", "art. 73-quinquies(2)", "c. 657 battery electric", 2021, "reserved_subset", 15 * million)
    fund("DL_20211021_146", "art. 7(1)", "all", 2021, "fund_increase", 100 * million)
    for item, millions in (("c. 1031 0-60", 65), ("c. 657", 20), ("c. 654", 10), ("art. 73-quinquies(2)d used M1", 5)):
        fund("DL_20211021_146", "art. 7(1)", item, 2021, "annual_ceiling", millions * million)
    fund("DL_20211021_146", "art. 7(1)", "c. 657 battery electric", 2021, "reserved_subset", 15 * million)
    fund("LAW_20211230_234", "c. 810", "c. 1031(b-bis)", 2022, "annual_ceiling", 2 * million)
    for year in (2023, 2024):
        fund("DL_20221229_198", "art. 12(3)", "a", year, "reduction", -40 * million)
        fund("DL_20221229_198", "art. 12(3)", "f-bis", year, "annual_ceiling", 40 * million)


def add_charger_extension(term):
    """DL 198/2022 art. 12(3): the 2022 home-charger grant continues in 2023 and 2024."""
    for condition, who, cap in (("purchase and installation", "natural person applicant", 1500),
                                ("installation on condominium common parts", "domestic users", 8000)):
        term("DL_20221229_198", "art. 12(3)", "home charger", condition, who, "none", "percent_of_price",
             percent=80, cap=cap, valid_from="2023-01-01", valid_to="2024-12-31", flag=BY_REFERENCE)
