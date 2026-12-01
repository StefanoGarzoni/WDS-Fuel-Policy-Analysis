"""Gap-recovery checks. Run: PYTHONDONTWRITEBYTECODE=1 python test_gap_recovery.py [--report]

Proves (1) the S09 v1 fingerprints are untouched, (2) the new raw snapshots match their manifest,
(3) every new amount/percent/date is printed in the cited Gazette text, (4) the date resolutions
are present in their evidence, (5) the build is deterministic.
"""
import csv, hashlib, json, re, sys, unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_gap_recovery as b

EV, RAW = b.EV, b.RAW
TBL = b.tables()
CERT = (EV / "CERTIFICATION.md").read_text(encoding="utf-8")


class Case(unittest.TestCase):
    """Short failure messages: the source texts are megabytes long."""
    def assertIn(self, needle, haystack, msg=None):
        if needle not in haystack:
            self.fail(f"not found: {str(needle)[:150]!r} {msg or ''}")

    def assertRegex(self, text, pattern, msg=None):
        if not re.search(pattern, text):
            self.fail(f"pattern not found: {pattern[:150]!r} {msg or ''}")


def flat(text):
    return " ".join(text.split())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def text_of_issue(path):
    # U+FFFD is the Gazette font's apostrophe (and, in some words, an accented letter); patterns below use apostrophes only.
    return b.pdf_text(b.issue(path)["snapshot_file"])


def base_text(sha256):
    return b.pdf_text(b.BY_SHA[sha256]["snapshot_file"])


class Provenance(Case):
    def test_s09_v1_fingerprints_unchanged(self):
        rows = re.findall(r"\| \[[^\]]+\]\(([^)]+)\) \| `([0-9a-f]{64})` \|", CERT)
        self.assertEqual(len(rows), 19)
        for rel, digest in rows:
            self.assertEqual(sha(EV / rel), digest, rel)

    def test_new_snapshots_match_manifest(self):
        ok = [r for r in b.GR if r["status"] == "ok"]
        self.assertGreater(len(ok), 20)
        stamps = {p.stem.split("_")[-1] for p in b.gr_manifest_paths()}
        for row in ok:  # b.GR is re-hashed on import; also confirm every file sits in its own new stamped folder
            self.assertIn(row["snapshot_file"].split("/")[0], stamps)
            self.assertRegex(row["retrieved_at_utc"], r"^2026-12-0\dT\d\d:\d\d:\d\dZ$")
        self.assertEqual(len({r["snapshot_file"] for r in ok}), len(ok))

    def test_failed_downloads_are_recorded_not_hidden(self):
        failed = [r for r in b.GR if r["status"] != "ok"]
        for row in failed:
            self.assertTrue(row["status"].startswith("failed:") and row["source_url"], row)


class SourceAgreement(Case):
    def setUp(self):
        self.t134 = text_of_issue("2012/08/11/187/so/171")
        self.t228 = text_of_issue("2012/12/29/302/so/212")
        self.t164 = text_of_issue("2014/11/11/262/so/85")

    @staticmethod
    def band(row):
        percent, cap = row["percent_value"], f"{int(row['cap_eur']):,}".replace(",", ".")
        co2 = re.search(r"<= (\d+) g/km", row["vehicle_condition"])[1]
        years = "2013 e 2014" if row["valid_to"].startswith("2014") else "2015"
        return percent, cap, co2, years

    def test_terms_are_printed_in_their_act(self):
        for row in TBL["grant_terms"]:
            percent, cap, co2, years = self.band(row)
            full = rf"{percent} per cento del prezzo di acquisto, nel {years}, fino ad un massimo di {cap} euro, per i veicoli a basse emissioni complessive che producono emissioni di CO ?2? ?non superiori a {co2} g/km"
            letter = row["article_ref"][-1]
            if row["measure_code"] == "LAW_20141111_164":
                # L 164/2014 restates only the percent; the cap is the one of the referenced wording.
                letter_no = "abcdef".index(letter) + 1
                self.assertTrue(re.search(rf"{percent} per cento. sono sostituite dalle seguenti .fino al {percent} per cento", self.t164), row["term_id"])
                self.assertTrue(re.search(full, self.t134), row["term_id"])
                self.assertIn("(fino al)", row["vehicle_condition"])
                self.assertEqual(row["quality_flag"], "VALUES_BY_REFERENCE")
                self.assertTrue(1 <= letter_no <= 6)
            else:
                text = self.t134 if row["measure_code"] == "LAW_20120807_134" else self.t228
                self.assertTrue(re.search(full, text), row["term_id"])

    def test_two_wordings_have_the_stated_conditions(self):
        self.assertIn("a partire dal trentesimo giorno successivo alla data di entrata in vigore del decreto di cui all'articolo 17-undecies, comma 4", self.t228)
        self.assertIn("da almeno dodici mesi", self.t134)
        self.assertTrue(re.search(r"da almeno dodici mesi,. sono soppresse", self.t164))
        self.assertTrue(re.search(r"e risulti immatricolato almeno dieci anni prima della data di acquisto", self.t164))

    def test_funding_is_printed_in_its_act(self):
        for row in TBL["funding"]:
            amount = int(row["amount_eur"]) // 10**6
            if row["measure_code"] == "LAW_20120807_134":
                self.assertTrue(re.search(rf"{amount} milioni di euro", self.t134), row["funding_id"])
            else:
                self.assertTrue(re.search(rf"{amount} milioni di euro per l'anno {row['fiscal_year']}", self.t228), row["funding_id"])
        self.assertIn("50 milioni di euro per l'anno 2013 e di 45 milioni di euro per ciascuno degli anni 2014 e 2015", self.t134)
        self.assertIn("40 milioni di euro per l'anno 2013 e di 35 milioni di euro per l'anno 2014 e 45 milioni di euro per l'anno 2015", self.t228)

    def test_funding_arithmetic(self):
        by = {(r["measure_code"], r["measure_item"], r["fiscal_year"]): int(r["amount_eur"]) for r in TBL["funding"]}
        self.assertEqual(by[("LAW_20120807_134", "2a", "2013")] + by[("LAW_20120807_134", "2b", "2013")], by[("LAW_20120807_134", "1", "2013")])
        self.assertEqual(by[("LAW_20120807_134", "1", "2013")] - by[("LAW_20121224_228", "1", "2013")], 10 * 10**6)
        self.assertEqual(by[("LAW_20120807_134", "1", "2014")] - by[("LAW_20121224_228", "1", "2014")], 10 * 10**6)
        self.assertEqual(by[("LAW_20120807_134", "1", "2015")], by[("LAW_20121224_228", "1", "2015")])


class Dates(Case):
    def test_headings_and_issue_dates(self):
        for event in TBL["normative_events"]:
            issue_date = re.search(r"/gu/(\d{4}/\d\d/\d\d)/", event["event_url"])[1].replace("/", "-")
            self.assertEqual(event["gazette_publication_date"], issue_date, event["event_code"])
            self.assertEqual(event["public_known_date"], issue_date)
            text = base_text(event["source_snapshot_sha256"])
            self.assertIn(b.italian_date(event["document_date"]), text, event["event_code"])
            self.assertEqual(event["enacted_date"], event["document_date"])
            self.assertEqual(event["announced_date"], "")

    def test_entry_into_force(self):
        events = {e["event_code"]: e for e in TBL["normative_events"]}
        for code, path in (("LAW_20120807_134", "2012/08/11/187/so/171"), ("LAW_20141111_164", "2014/11/11/262/so/85")):
            self.assertIn("La presente legge entra in vigore il giorno successivo a quello della sua pubblicazione", text_of_issue(path))
        gazette = {c: e["gazette_publication_date"] for c, e in events.items()}
        self.assertEqual(events["LAW_20120807_134"]["effective_date"], "2012-08-12")
        self.assertEqual(events["LAW_20141111_164"]["effective_date"], "2014-11-12")
        self.assertEqual(gazette["LAW_20141111_164"], "2014-11-11")
        # L 228/2012: in-force date taken from the (non-authentic) Normattiva page of the version it created.
        self.assertIn("Testo in vigore dal: 1-1-2013", base_text(events["LAW_20121224_228"]["effective_evidence_sha256"]))
        self.assertEqual(events["DM_20130111"]["effective_date"], "")  # the decree states none

    def test_date_resolutions_are_in_their_evidence(self):
        rows = b.date_resolutions()
        self.assertGreaterEqual(len(rows), 15)
        keys = [(r["event_code"], r["field"]) for r in rows]
        self.assertEqual(len(keys), len(set(keys)))
        for row in rows:
            text = base_text(row["evidence_sha256"])
            if row["issue_id"] == "ENACTED":
                self.assertIn(b.italian_date(row["resolved_value"]), text, row["event_code"])
        gu26, gu24 = text_of_issue("2026/07/07/155"), text_of_issue("2024/10/01/230")
        self.assertIn("decreto del Presidente del Consiglio dei ministri del 10 giugno 2026", gu26)
        self.assertIn("pubblicato sul sito istituzionale del Ministero delle", gu26)
        self.assertIn("(26A03342)", gu26)
        self.assertIn("Con decreto del direttore generale per la politica industriale", gu24)
        self.assertIn("23 settembre 2024", gu24)
        self.assertIn("24A05100", gu24)
        dpcm = b.pdf_text("20261201T145812Z/025_8d11b91b11a0.pdf")
        self.assertIn("pubblicato nel sito internet istituzionale del Ministero delle imprese e del made in Italy", dpcm)
        self.assertIn("Dell'adozione del presente decreto è dato, altresì, avviso nella Gazzetta Ufficiale", dpcm)
        dd = b.pdf_text("20261201T145812Z/039_f0ab3d14d8f7.pdf")
        self.assertIn("pubblicato sul sito istituzionale del Ministero delle imprese e del made in Italy il 26 giugno 2026", dd)
        self.assertIn("(26 giugno 2026)", dd)
        self.assertIn("25 giugno 2026", dd)  # Corte dei conti registration cited by the later act

    def test_recertified_rows_follow_the_base_filter(self):
        rows = b.recertified()
        counts = Counter(r["table"] for r in rows)
        base_terms = list(csv.DictReader((EV / "processed" / "ev_incentives_grant_terms.csv").open(encoding="utf-8")))
        expected = [r for r in base_terms if r["measure_code"] in {"DPCM_20260610", "DD_20240923"} and r["quality_flag"] in ("", "VALUES_BY_REFERENCE")]
        self.assertEqual(counts["base_grant_terms"], len(expected))
        self.assertEqual(counts["base_events"], 2)
        certified = {(r["table"], r["row_id"]) for r in csv.DictReader((EV / "processed" / "ev_incentives_certified_rows.csv").open(encoding="utf-8"))}
        for row in rows:  # nothing is double counted with the v1 certificate
            self.assertNotIn(({"base_grant_terms": "grant_terms", "base_funding": "funding", "base_events": "normative_events"}[row["table"]], row["row_id"]), certified)


class Scan(Case):
    def test_every_scan_hit_belongs_to_a_covered_act(self):
        hits = b.amendment_scan()
        self.assertGreaterEqual(len(hits), 20)
        self.assertTrue(all(h["inventory_status"] for h in hits))
        self.assertEqual({h["act"] for h in hits} - {"DM_20190320"} - set(a for a, _ in b.CORPUS.values()), set())


class Build(Case):
    def test_natural_keys_unique_and_constraints(self):
        for name, key in (("normative_events", ("event_code",)), ("grant_terms", ("measure_code", "article_ref")),
                          ("funding", ("measure_code", "measure_item", "fiscal_year", "funding_kind"))):
            rows = TBL[name]
            self.assertEqual(len({tuple(r[k] for k in key) for r in rows}), len(rows), name)
        for r in TBL["grant_terms"]:
            self.assertTrue((r["amount_eur"] == "") != (r["percent_value"] == ""))
            self.assertTrue(not r["valid_from"] or r["valid_from"] <= r["valid_to"])
        self.assertEqual((len(TBL["normative_events"]), len(TBL["grant_terms"]), len(TBL["funding"])), (4, 18, 9))
        # a replaced wording is replaced by an act whose effective date equals superseded_on
        eff = {e["event_code"]: e["effective_date"] for e in TBL["normative_events"]}
        self.assertEqual({r["superseded_on"] for r in TBL["grant_terms"] if r["measure_code"] == "LAW_20121224_228"}, {eff["LAW_20141111_164"]})
        self.assertEqual({r["superseded_on"] for r in TBL["grant_terms"] if r["measure_code"] == "LAW_20120807_134"}, {eff["LAW_20121224_228"]})

    def test_deterministic_rebuild(self):
        pairs = (("events", TBL["normative_events"]), ("grant_terms", TBL["grant_terms"]), ("funding", TBL["funding"]), ("program", TBL["program"]))
        for name, rows in pairs:
            self.assertEqual(b.to_csv(rows), (b.OUT / f"gr_{name}.csv").read_bytes(), name)
        self.assertEqual(b.to_csv(b.date_resolutions()), (b.OUT / "gr_date_resolutions.csv").read_bytes())
        self.assertEqual(b.to_csv(b.amendment_scan()), (b.OUT / "gr_amendment_scan.csv").read_bytes())
        self.assertEqual(b.to_csv(b.recertified()), (b.OUT / "gr_recertified_rows.csv").read_bytes())
        self.assertEqual(json.dumps(b.corrections(), indent=1, ensure_ascii=False) + "\n", (b.HERE / "corrections.json").read_text(encoding="utf-8"))
        self.assertEqual(json.loads((EV / "corrections.json").read_text(encoding="utf-8")), [])  # v1 manifest untouched
        self.assertEqual(b.loader(TBL).encode("utf-8-sig"), (b.HERE / "load_gap_recovery_sqlserver.sql").read_bytes())

    def test_sql_expectations_match_the_data(self):
        sql = (b.HERE / "validate_gap_recovery.sql").read_text(encoding="utf-8")
        counts = Counter(r["table"] for r in b.recertified())
        for name, expected in (("gr_policy_events", len(TBL["normative_events"])), ("gr_grant_terms", len(TBL["grant_terms"])),
                               ("gr_funding_lines", len(TBL["funding"])), ("gr_snapshots_registered", len(TBL["snapshots"])),
                               ("additional_certified_grant_terms", counts["base_grant_terms"]),
                               ("additional_certified_funding_lines", counts["base_funding"])):
            self.assertTrue(re.search(rf"'{name}', [A-Z(*)]+, {expected} FROM", sql), name)

    def test_filtered_s08_differs_from_v1_only_in_the_source_filter(self):
        v1 = (b.HERE.parent / "validate_ev_incentives_s08.sql").read_text(encoding="utf-8").splitlines()
        fl = (b.HERE / "validate_ev_incentives_s08_source_filtered.sql").read_text(encoding="utf-8").splitlines()
        self.assertEqual(fl[2:], [l.replace("('2018-12-30');", "('2018-12-30') WHERE source_id=@s;") for l in v1])
        self.assertEqual(sum(a != c for a, c in zip(fl[2:], v1)), 1)

    def test_new_source_id_is_distinct(self):
        self.assertNotEqual(b.SOURCE_ID, "POLICIES_AND_INCENTIVES__EV_INCENTIVES")
        self.assertTrue(all(r["source_id"] == b.SOURCE_ID for rows in TBL.values() for r in rows))
        self.assertLessEqual(len(b.SOURCE_ID), 64)


def BY_SHA_FILE(digest):
    return b.BY_SHA[digest]["snapshot_file"]


if __name__ == "__main__":
    report = "--report" in sys.argv
    if report:
        sys.argv.remove("--report")
    result = unittest.main(exit=False, verbosity=1).result
    if report:
        (b.OUT / "S05_GAP_RECOVERY_QA_REPORT.json").write_text(json.dumps(
            {"tests_run": result.testsRun, "failures": len(result.failures), "errors": len(result.errors)}, indent=1) + "\n", encoding="utf-8")
    sys.exit(0 if result.wasSuccessful() else 1)
