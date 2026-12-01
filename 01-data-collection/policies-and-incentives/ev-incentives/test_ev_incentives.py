"""S05/S06 checks. Run: python test_ev_incentives.py [--report]"""
import json, re, sys, unittest
from collections import Counter
from decimal import Decimal

import amendments_ev_incentives as am
import normalize_ev_incentives as n

TABLES = n.build()
TERMS, FUNDING, EVENTS = TABLES["grant_terms"], TABLES["funding"], TABLES["normative_events"]
DECREE_PDF = {"DPCM_20220406": "066", "DPCM_20240520": "002", "DPCM_20260610": "025", "DPCM_20220804": "g001",
              "LAW_20181230_145": "g003", "LAW_20201230_178": "g004"}
# The law issues are hundreds of pages: read only the pages with the incentive paragraphs.
PAGES = {"LAW_20181230_145": ("-f", "180", "-l", "184"), "LAW_20201230_178": ("-f", "122", "-l", "124")}


def flat(text):
    return " ".join(text.replace("-\n", "").split())


def decree(code):
    """Source text of one decree; the 2024 act is cut out of the full Gazzetta issue."""
    if code in am.PAGES:
        pdf = next(e[3] for e in am.EVENTS if e[0] == code)
        first, last = am.PAGES[code]
        return flat(n.pdf_text(pdf, "-f", str(first), "-l", str(last)))
    text = n.pdf_text(DECREE_PDF[code], *PAGES.get(code, ()))
    if code == "DPCM_20220804":
        start = text.index("sono apportate le seguenti modificazioni")
        text = text[start:text.index("22A05633", start)]
    if code == "DPCM_20240520":
        start = text.index("Art. 1.\nFinalit") if "Art. 1.\nFinalit" in text else text.index("Il presente decreto rimodula")
        text = text[start:text.index("24A02694", start)]
    return flat(text)


def it(value):
    return f"{int(value):,}".replace(",", ".")


class SourceAgreement(unittest.TestCase):
    def test_amounts_and_caps_appear_in_their_decree(self):
        texts = {code: decree(code) for code in [*DECREE_PDF, *am.PAGES]}
        # Comma 691 sits a few pages after the other 2021 paragraphs.
        texts["c691"] = flat(n.pdf_text("g004", "-f", "127", "-l", "128"))
        self.assertIn("anni dal 2021 al 2026", texts["c691"])
        texts["c77"] = flat(n.pdf_text("g004", "-f", "19", "-l", "20"))
        for row in TERMS:
            source = row["measure_code"]
            if row["quality_flag"] == am.BY_REFERENCE:
                source = am.VALUES_FROM[(source, row["article_ref"])]
            elif row["article_ref"].startswith("art. 73-quinquies(1)"):
                source = "LAW_20201230_178"  # same amounts, only the end date moves
            if row["article_ref"] == "c. 77":
                source = "c77"
            text = texts[source]
            for field in ("amount_eur", "cap_eur", "price_cap_eur"):
                if row[field] != "":
                    # One table (used cars, 2021) prints amounts without thousands separators.
                    value = rf"(?:{re.escape(it(row[field]))}|{int(row[field])})"
                    self.assertRegex(text, rf"(?<![\d.]){value}(?!\.?\d)", (row["term_id"], field))
            if row["component"] == "percent_of_price":
                if source in (row["measure_code"], "c77"):
                    self.assertIn(f"{row['percent_value']} per cento", text, row["term_id"])

    def test_commercial_tables_match_cell_by_cell(self):
        """Rebuild both N1/N2 tables from table-mode extraction, independently of the transcription."""
        number = r"\d{1,2}\.\d{3}"
        page = n.pdf_text("002", "-f", "6", "-l", "6", "-table")
        page = page[:page.index("alle persone fisiche che acquistano, anche in locazione finanziaria, veicoli usati")]
        found = [int(v.replace(".", "")) for line in page.splitlines()
                 if "rottamazione " in line and re.search(number, line)
                 for v in re.findall(number, line)]
        rows = [r for r in TERMS if r["measure_code"] == "DPCM_20240520" and r["article_ref"] == "art. 2(1)e"]
        self.assertEqual(found, [r["amount_eur"] for r in rows])
        text = n.pdf_text("025", "-table")
        text = text[text.index("0 - 1,49 t"):]
        text = text[:text.index("2. I contributi")]
        found = [int(v.replace(".", "")) for v in re.findall(number, text)]
        rows = [r for r in TERMS if r["measure_code"] == "DPCM_20260610" and r["article_ref"] == "art. 3(1)"]
        self.assertEqual(found, [r["amount_eur"] for r in rows])

    def test_2021_commercial_table_matches_cell_by_cell(self):
        text = n.pdf_text("g004", "-f", "123", "-l", "123", "-table")
        # The table ends before the right-hand column does, so keep only its 18 cells.
        text = text[text.index("0-1,999"):]
        # The table sits in the left column of a two-column page.
        found = [int(v.replace(".", "")) for line in text.splitlines()
                 for v in re.findall(r"(?<![\d.])(?:\d\.\d{3}|800)(?![\d.])", line[:80])][:18]
        rows = [r for r in TERMS if r["article_ref"] == "c. 657"]
        self.assertEqual(found, [r["amount_eur"] for r in rows])

    def test_effective_dates_are_stated_by_the_cited_documents(self):
        for prefix, phrase in (("032", "a decorrere dal 25 maggio 2024"),
                               ("039", "entrata in vigore del medesimo decreto (26 giugno 2026)")):
            self.assertIn(phrase, flat(n.pdf_text(prefix)))


class Arithmetic(unittest.TestCase):
    def total(self, **where):
        return sum(Decimal(str(r["amount_eur"] or 0)) for r in FUNDING
                   if all(r[k] == v for k, v in where.items()))

    def test_2022_decree_years_total_650_million(self):
        for year in (2022, 2023, 2024):
            self.assertEqual(self.total(measure_code="DPCM_20220406", fiscal_year=year), 650_000_000)

    def test_2024_reallocation_and_shares(self):
        self.assertEqual(self.total(article_ref="art. 6(4)", measure_code="DPCM_20240520"), 310_000_000)
        self.assertEqual(self.total(article_ref="art. 6(5)"), 20_000_000)
        for article in ("art. 6(1)", "art. 6(2)"):
            self.assertEqual(sum(Decimal(r["share_percent"]) for r in FUNDING
                                 if r["article_ref"] == article and r["measure_code"] == "DPCM_20240520"), 100)

    def test_replacement_2022_ceilings_and_2021_refinancing(self):
        self.assertEqual(self.total(measure_code="DPCM_20220804"), 650_000_000)
        self.assertEqual(self.total(article_ref="c. 659", funding_kind="annual_ceiling"), 420_000_000)
        self.assertEqual(self.total(measure_code="LAW_20201230_178", funding_kind="refinancing_total"), 420_000_000)

    def test_2020_and_2021_fund_splits_add_up(self):
        self.assertEqual(self.total(measure_code="DL_20200814_104", funding_kind="split_of_reserved_subset"), 300_000_000)
        self.assertEqual(self.total(measure_code="LAW_20210723_106", funding_kind="annual_ceiling"), 350_000_000)
        self.assertEqual(self.total(measure_code="DL_20211021_146", funding_kind="annual_ceiling"), 100_000_000)

    def test_2023_announcement_is_explained_by_the_amendments(self):
        # 650 (DPCM 2022) - 40 (DL 198/2022) + 20 (Law 178/2020 c. 691) = the 630 million announced.
        c691 = self.total(article_ref="c. 691", fiscal_year=2023)
        cut = self.total(measure_code="DL_20221229_198", measure_item="a", fiscal_year=2023)
        self.assertEqual(self.total(measure_code="DPCM_20220406", fiscal_year=2023) + cut + c691, 630_000_000)

    def test_retrofit_budget_matches_directorial_decree(self):
        share = Decimal("312264475.31") * Decimal("3.20") / 100
        self.assertEqual(share.quantize(Decimal("0.01")), Decimal("9992463.21"))
        self.assertIn("9.992.463,21", flat(n.pdf_text("030")))

    def test_maximum_electric_car_grant_matches_ministry_statement(self):
        base = {r["scrappage_condition"]: r["amount_eur"] for r in TERMS
                if r["measure_code"] == "DPCM_20240520" and r["article_ref"] == "art. 2(1)a"}
        self.assertEqual((base["none"] + base["Euro 0-2"]) * Decimal("1.25"), 13750)
        press = next(n.SNAP.glob("018_*.html")).read_text(encoding="utf-8")
        self.assertIn("13.750", press)


class Integrity(unittest.TestCase):
    def test_natural_keys_are_unique(self):
        term_key = ("measure_code", "article_ref", "vehicle_category", "vehicle_condition", "beneficiary",
                    "scrappage_condition", "component", "cap_eur", "valid_from")
        fund_key = ("measure_code", "article_ref", "measure_item", "fiscal_year", "funding_kind")
        for rows, key in ((TERMS, term_key), (FUNDING, fund_key), (EVENTS, ("event_code",))):
            counts = Counter(tuple(r[k] for k in key) for r in rows)
            self.assertEqual([k for k, c in counts.items() if c > 1], [])

    def test_values_are_in_range_and_each_term_has_one_measure_type(self):
        for r in TERMS:
            percent = r["component"].startswith("percent")
            self.assertEqual(percent, r["percent_value"] != "", r["term_id"])
            self.assertEqual(not percent, r["amount_eur"] != "", r["term_id"])
            if r["valid_from"]:
                self.assertLessEqual(r["valid_from"], r["valid_to"])

    def test_every_fact_references_an_event_with_the_same_snapshot(self):
        keys = {(e["event_code"], e["source_snapshot_sha256"]) for e in EVENTS}
        for r in TERMS + FUNDING:
            self.assertIn((r["measure_code"], r["source_snapshot_sha256"]), keys)

    def test_replaced_2022_terms_stop_when_the_2024_decree_applies(self):
        start = {r["valid_from"] for r in TERMS if r["measure_code"] == "DPCM_20240520"}
        self.assertEqual({r["superseded_on"] for r in TERMS if r["measure_code"] == "DPCM_20220406"}, start)

    def test_a_proven_publication_date_is_never_preempted_by_the_list_date(self):
        for e in EVENTS:
            proven = [d for d in (e["gazette_publication_date"], e["site_publication_date"]) if d]
            self.assertEqual(e["public_known_date"], min(proven) if proven else e["mimit_list_date"], e["event_code"])
            self.assertGreaterEqual(e["public_known_date"], e["document_date"] if e["event_code"] != "DPCM_20260610" else "2026-06-10")

    def test_every_replacement_date_has_an_effective_act(self):
        # wds.incentive_terms_known_at relies on this to shorten a term only once the new act is public.
        effective = {e["effective_date"] for e in EVENTS}
        for r in TERMS:
            if r["superseded_on"]:
                self.assertIn(r["superseded_on"], effective, r["term_id"])

    def test_no_two_wordings_of_the_same_grant_apply_on_the_same_day(self):
        family = lambda r: (r["vehicle_category"], r["vehicle_condition"].split(";")[0], r["component"],
                            r["scrappage_condition"] == "none", r["cap_eur"])
        old = [r for r in TERMS if r["superseded_on"] and r["valid_from"]]
        for a in old:
            for b in TERMS:
                if family(a) == family(b) and b["measure_code"] != a["measure_code"] and b["valid_from"] == a["superseded_on"]:
                    self.assertLess(a["valid_from"], b["valid_from"], (a["term_id"], b["term_id"]))

    def test_unsupported_dates_stay_empty(self):
        for e in EVENTS:
            self.assertEqual(e["announced_date"], "")
            self.assertEqual(bool(e["effective_date"]), bool(e["effective_evidence_sha256"]))

    def test_every_legal_act_linked_by_the_first_snapshot_is_represented(self):
        landing = (n.HERE / "raw" / "mimit-ecobonus-programs_20261129T190809Z.html").read_text(encoding="utf-8")
        linked = re.findall(r'href="(/it/normativa/(?!notifiche)[^"]+|https://www\.gazzettaufficiale\.it/eli/id/[^"]+)"', landing)
        # last URL segment of each act the 29 November landing page links -> normalized event
        expected = {"decreto-direttoriale-27-luglio-2026-ecobonus": "DD_20260727",
                    "circolare-24-settembre-2024-ecobonus-retrofit-disposizioni-procedurali": "CIRC_20240924",
                    "decreto-direttoriale-23-settembre-2024-ecobonus-retrofit-modifiche-alla-ripartizione-delle-risorse": "DD_20240923",
                    "circolare-13-giugno-2024-ecobonus-indicazioni-operative-per-taxi-e-noleggio-con-conducente-ncc": "CIRC_20240613",
                    "decreto-direttoriale-3-giugno-2024-ecobonus-retrofit-impianti-gpl-e-metano": "DD_20240603",
                    "circolare-27-maggio-2024-ecobonus-2024-indicazioni-operative": "CIRC_20240527",
                    "sg": "DPCM_20240520"}
        self.assertEqual({u.rsplit("/", 1)[1] for u in linked}, set(expected))
        self.assertLessEqual(set(expected.values()), {e["event_code"] for e in EVENTS})

    def test_certified_scope_is_reproducible_and_excludes_open_issues(self):
        rows = n.certified_rows(TABLES)
        self.assertEqual((n.OUT / "ev_incentives_certified_rows.csv").read_bytes(), n.to_csv(rows).encode("utf-8"))
        ids = {r["row_id"] for r in rows if r["table"] == "grant_terms"}
        for r in TERMS:
            if r["term_id"] in ids:
                self.assertIn(r["quality_flag"], ("", am.BY_REFERENCE), r["term_id"])
                self.assertNotEqual(r["measure_code"], "DPCM_20260610")

    def test_gazette_dates_match_the_acquired_issue(self):
        """Verified original-source dates: gazette URLs carry the issue date."""
        manifest = n.manifest()
        pdf = {e[0]: e[3] for e in [*n.EVENTS, *am.EVENTS]}
        checked = 0
        for e in EVENTS:
            found = re.search(r"/eli/gu/(\d{4})/(\d{2})/(\d{2})/", manifest[pdf[e["event_code"]]]["source_url"])
            if found:
                self.assertEqual(e["gazette_publication_date"], "-".join(found.groups()), e["event_code"])
                checked += 1
        self.assertGreaterEqual(checked, 14)

    def test_processed_files_are_reproducible(self):
        for name, table in (("grant_terms", TERMS), ("funding", FUNDING), ("normative_events", EVENTS)):
            self.assertEqual((n.OUT / f"ev_incentives_{name}.csv").read_bytes(), n.to_csv(table).encode("utf-8"), name)
        self.assertEqual((n.HERE / "load_ev_incentives_sqlserver.sql").read_bytes(),
                         n.loader_sql(TABLES).encode("utf-8-sig"))


if __name__ == "__main__":
    report = "--report" in sys.argv
    if report:
        sys.argv.remove("--report")
    run = unittest.main(exit=False, verbosity=2).result
    if report:
        (n.OUT / "S05_QA_REPORT.json").write_bytes((json.dumps({
            "source_id": n.SOURCE_ID, "tests_run": run.testsRun, "failures": len(run.failures),
            "errors": len(run.errors), "raw_snapshots_hash_verified": len(n.manifest()),
            "row_counts": {k: len(v) for k, v in TABLES.items()},
        }, indent=2) + "\n").encode("utf-8"))
    sys.exit(not run.wasSuccessful())
