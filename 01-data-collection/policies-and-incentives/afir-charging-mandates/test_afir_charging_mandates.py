"""S05/S06 checks. `--report` writes processed/S05_QA_REPORT.json (run from this folder, or by path)."""
import csv
import json
import re
import sys
import unittest
from datetime import date

import acquire_afir_charging_mandates as acq
import normalize_afir_charging_mandates as n


def read(name):
    with (n.OUT / name).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


EVENTS = read("afir_events.csv")
ROWS = read("afir_obligations.csv")
INVENTORY = read("act_inventory.csv")
EV = {e["event_code"]: e for e in EVENTS}
KEY = ("act_code", "provision", "obligation_type", "scope_code", "metric_code", "period_code", "event_code")
WORDS = {"at least one": 1, "at least two": 2, "at least four": 4, "sei mesi": 6, "nove mesi": 9, "centottanta giorni": 180,
         "almeno un punto di ricarica ogni 1.000 abitanti": 1, "almeno un punto di ricarica ogni sei veicoli elettrici": 1}
REPORT = {}


def number(text):
    if text in WORDS:
        return WORDS[text]
    return float(re.match(r"\d[\d ]*(?:,\d+)?", text)[0].replace(" ", "").replace(",", "."))


def rows(**match):
    return [r for r in ROWS if all(r[k] == v for k, v in match.items())]


class Checks(unittest.TestCase):
    def test_raw_hashes_and_deterministic_rebuild(self):
        self.assertEqual(len(n.load_manifests()[0]), len(n.FILES))  # re-hashes every manifest file
        for path, content in n.build()[3].items():
            self.assertEqual(path.read_bytes(), content.encode("utf-8"), path.name)

    def test_every_raw_file_is_in_a_manifest_and_acquire_verify_passes(self):
        on_disk = {p.relative_to(n.RAW).as_posix() for p in n.RAW.glob("*/*")}
        self.assertEqual(on_disk, {r["snapshot_file"] for r in n.FILES.values()})
        self.assertEqual(acq.verify(), 0)  # hashes, unlisted files, regenerated queries, reproduced request URLs
        REPORT["raw_files"] = len(on_disk)

    def test_blocked_requests_are_exactly_the_documented_ones(self):
        failed = {(r["source_url"], r["status"]) for r in n.FAILED}
        self.assertEqual(failed, {
            (acq.CELLAR + "02023R1804-20230922", "failed: HTTP Error 404: "),
            (acq.CELLAR + "02014L0094-20141117", "failed: HTTP Error 404: "),
            ("https://www.gazzettaufficiale.it/informazioni/note-legali", "failed: rejected or empty response")})
        self.assertEqual(len(n.FAILED), 5)  # two 404 rows in the first EU manifest, two in the retry, one Gazzetta
        REPORT["failed_manifest_rows"] = len(n.FAILED)

    def test_keys_and_references(self):
        self.assertEqual(len(EVENTS), len(EV))
        self.assertEqual(len(ROWS), len({r["obligation_id"] for r in ROWS}))
        self.assertEqual(len(ROWS), len({tuple(r[k] for k in KEY) for r in ROWS}))
        for r in ROWS:
            self.assertIn(r["act_code"], EV)
            self.assertEqual(EV[r["event_code"]]["source_snapshot_sha256"], r["event_snapshot_sha256"])
            self.assertEqual(r["source_id"], n.SOURCE_ID)
        self.assertTrue(all(e["source_id"] == n.SOURCE_ID and len(e["source_snapshot_sha256"]) == 64 for e in EVENTS))
        REPORT["events"], REPORT["obligations"] = len(EVENTS), len(ROWS)

    def test_quotes_values_and_dates_are_in_the_cited_snapshot(self):
        by_sha = {r["sha256"]: s for s, r in n.FILES.items()}
        for r in ROWS:
            body = n.text(by_sha[r["source_snapshot_sha256"]])
            self.assertIn(r["quote_original"], body, r["provision"])
            scope = r["quote_original"] + " " + r["condition_note"]
            if r["metric_code"] != "NONE":
                self.assertIn(r["target_text"], scope, r["provision"])
                self.assertGreater(float(r["target_value"]), 0)
            else:
                self.assertEqual((r["target_value"], r["comparator"], r["target_text"]), ("", "", ""))
            if r["deadline_text"]:
                self.assertIn(r["deadline_text"], scope, r["provision"])
            if r["deadline_date"]:
                self.assertEqual(n.dates_in(r["deadline_text"]), [r["deadline_date"]], r["provision"])
            if r["application_date"]:
                self.assertIn(r["application_date"], n.dates_in(r["quote_original"] + " " + r["condition_note"]), r["provision"])
            self.assertFalse(r["deadline_date"] and r["application_date"], "one date field per row")
        for e in EVENTS:
            self.assertEqual(e["announced_date"], "")  # no proposal text was acquired

    def test_value_text_matches_stored_value(self):
        for r in ROWS:
            if r["metric_code"] == "NONE" or r["target_text"] in WORDS:
                continue
            self.assertAlmostEqual(number(r["target_text"]), float(r["target_value"]), msg=r["provision"])
        # the words map to the stored values
        for r in ROWS:
            if r["target_text"] in WORDS and r["target_text"] != "almeno un punto di ricarica ogni 1.000 abitanti" \
                    and not r["target_text"].startswith("almeno un punto"):
                self.assertEqual(WORDS[r["target_text"]], float(r["target_value"]), r["provision"])

    def test_event_dates(self):
        # build() already refused: title date != Cellar document date; printed date != Cellar OJ date;
        # computed entry into force not among the Cellar dates
        e = EV["CELEX_32023R1804"]
        self.assertEqual((e["document_date"], e["gazette_publication_date"], e["effective_date"]), ("2023-09-13", "2023-09-22", "2023-10-12"))
        e = EV["CELEX_32014L0094"]
        self.assertEqual((e["document_date"], e["gazette_publication_date"], e["effective_date"]), ("2014-10-22", "2014-10-28", "2014-11-17"))
        app = rows(act_code="CELEX_32023R1804", obligation_type="ACT_APPLICATION")
        self.assertEqual([r["application_date"] for r in app], ["2024-04-13"])
        for e in EVENTS:  # gazette >= document date, entry into force >= gazette
            self.assertLessEqual(e["document_date"], e["gazette_publication_date"], e["event_code"])
            self.assertLessEqual(e["gazette_publication_date"], e["effective_date"], e["event_code"])
        REPORT["entry_into_force_matches_provider_dates"] = 11

    def test_missing_provider_publication_dates_are_read_from_headers(self):  # AFIR-001
        journal = {c for c, _, _ in n.sparql("oj")}
        missing = sorted(set(n.EU_ACTS) - journal)
        self.assertEqual(missing, ["32025R0645", "32025R0655", "32025R0656", "32025R0671"])
        got = {c: EV["CELEX_" + c]["gazette_publication_date"] for c in missing}
        self.assertEqual(got, {"32025R0645": "2025-06-18", "32025R0655": "2025-04-03",
                               "32025R0656": "2025-06-18", "32025R0671": "2025-06-18"})
        # the entry into force computed from these dates is among the provider's dates (build checks it)
        REPORT["AFIR-001_header_dates"] = got

    def test_application_before_entry_into_force_is_documented(self):  # AFIR-005
        early = sorted(r["act_code"] for r in ROWS if r["obligation_type"] == "ACT_APPLICATION" and r["application_date"]
                       and r["application_date"] < EV[r["act_code"]]["effective_date"])
        self.assertEqual(early, ["CELEX_32025R0645", "CELEX_32025R0655", "CELEX_32025R0671"])
        before_pub = sorted(r["act_code"] for r in ROWS if r["obligation_type"] == "ACT_APPLICATION" and r["application_date"]
                            and r["application_date"] < EV[r["act_code"]]["gazette_publication_date"])
        self.assertEqual(before_pub, ["CELEX_32025R0645", "CELEX_32025R0671"])
        REPORT["AFIR-005_application_before_entry_into_force"] = early
        REPORT["AFIR-005_application_before_publication"] = before_pub

    def test_repeal_dates(self):
        rep = {r["act_code"]: r for r in rows(obligation_type="ACT_REPEAL")}
        self.assertEqual({k: v["application_date"] for k, v in rep.items()},
                         {"CELEX_32014L0094": "2024-04-13", "CELEX_32019R1745": "2024-04-13",
                          "CELEX_32021R1444": "2024-04-13", "CELEX_32018R0674": ""})
        cellar = {(c, k): v for c, k, v in n.sparql("dates") if k == "end_of_validity"}
        for code in ("32014L0094", "32019R1745", "32021R1444"):  # provider stores the last day of validity
            self.assertEqual(date.fromisoformat(cellar[(code, "end_of_validity")]).toordinal() + 1,
                             date.fromisoformat("2024-04-13").toordinal())
        self.assertEqual(cellar[("32018R0674", "end_of_validity")], "2021-11-11")  # AFIR-006: text states no date

    def test_amending_wording_in_later_consolidated_texts(self):
        """Cross-source: the quoted AFIR and Directive wording against the later (non-authentic) consolidated texts."""
        afir = [n.plain(n.text(s)) for s in ("eu_02023R1804-20250414", "eu_02023R1804-20260108")]
        direct = n.plain(n.text("eu_02014L0094-20211112"))
        result = {"AFIR_rows_total": 0, "AFIR_rows_absent_from_consolidated": [], "Directive_rows_absent": []}
        for r in ROWS:
            if r["act_code"] == "CELEX_32023R1804" and r["obligation_type"] != "ACT_APPLICATION" and r["event_code"] == "CELEX_32023R1804":
                result["AFIR_rows_total"] += 1
                if not all(n.plain(r["quote_original"]) in c for c in afir):
                    result["AFIR_rows_absent_from_consolidated"].append(r["provision"])
            if r["act_code"] == "CELEX_32014L0094" and r["obligation_type"] not in ("ACT_REPEAL",):
                if n.plain(r["quote_original"]) not in direct:
                    result["Directive_rows_absent"].append(r["provision"])
        REPORT["consolidated_comparison"] = result
        self.assertEqual(result["AFIR_rows_absent_from_consolidated"], [], result)
        self.assertEqual(result["Directive_rows_absent"], [], result)

    def test_directive_and_italian_implementation_agree(self):
        """RQ2: the Italian art. 4 cites the Directive and repeats its dates."""
        head = n.text("it_DL_257_2016_f0_a4_s1_p0_v1")
        self.assertIn("Attuazione dell' articolo 4, paragrafi 1, 3 , 4 , 5 , 6 , 7 , 8 , 9 , 10 , 11 e 12 della direttiva 2014/94/UE", head)
        it1 = rows(act_code="IT_DLGS_257_2016", provision="art. 4 c. 1")[0]
        eu1 = rows(act_code="CELEX_32014L0094", provision="Art. 4(1)")[0]
        self.assertEqual(it1["deadline_date"], eu1["deadline_date"])
        it5 = rows(act_code="IT_DLGS_257_2016", provision="art. 4 c. 5")[0]
        eu4 = rows(act_code="CELEX_32014L0094", provision="Art. 4(4)")[0]
        self.assertEqual(it5["application_date"], eu4["application_date"])
        self.assertLessEqual(EV["CELEX_32014L0094"]["gazette_publication_date"], EV["IT_DLGS_257_2016"]["gazette_publication_date"])

    def test_targets_do_not_decrease_over_time(self):
        groups = {}
        for r in ROWS:
            if r["jurisdiction"] == "EU" and r["deadline_date"] and r["metric_code"] not in ("NONE",) and r["comparator"] == "MIN":
                groups.setdefault((r["scope_code"], r["metric_code"]), []).append((r["deadline_date"], float(r["target_value"]), r["provision"]))
        checked = 0
        for key, vals in groups.items():
            vals.sort()
            for a, b in zip(vals, vals[1:]):
                self.assertLessEqual(a[1], b[1], (key, a, b))
                checked += 1
        self.assertGreater(checked, 10)
        REPORT["monotonic_pairs_checked"] = checked

    def test_italian_wording_versions_and_amending_acts(self):
        by_sha = {r["sha256"]: s for s, r in n.FILES.items()}
        for r in (x for x in ROWS if x["jurisdiction"] == "IT"):
            stem = by_sha[r["source_snapshot_sha256"]]
            self.assertIn("NON_AUTHENTIC_CONSOLIDATED_TEXT", r["quality_flag"])
            note = n.text(stem + "_updates") if stem + "_updates" in n.FILES else ""
            setter = EV[r["event_code"]]
            if r["event_code"] != r["act_code"]:
                # the amendment note of the quoted version names the setting act and its Gazzetta date
                title = setter["event_title"]
                self.assertIn(title.split(", n.")[0].replace("DECRETO-LEGGE", "DECRETO-LEGGE"), note)
                g = n.dmy(re.search(r"G\.U\. (\d\d/\d\d/\d{4})", note[note.find(title.split(", n.")[0]):])[1])
                self.assertEqual(g, setter["gazette_publication_date"], (r["provision"], note[:200]))
            self.assertTrue(r["wording_valid_from"])
        # intervals of the same obligation key do not overlap
        keyed = {}
        for r in (x for x in ROWS if x["jurisdiction"] == "IT"):
            keyed.setdefault((r["act_code"], r["provision"], r["obligation_type"], r["metric_code"]), []).append(r)
        for vals in keyed.values():
            vals.sort(key=lambda r: r["wording_valid_from"])
            for a, b in zip(vals, vals[1:]):
                self.assertTrue(a["wording_valid_to"] and a["wording_valid_to"] < b["wording_valid_from"], (a["provision"],))

    def test_excluded_acquired_acts_are_justified(self):
        for stem in ("it_DL_133_2014_f0_a39_s1_p0_v1", "it_DL_133_2014_f0_a39_s1_p0_v2"):
            self.assertNotIn("ricarica", n.text(stem).lower())  # AFIR-IT-005
        acts = {r["act_code"] for r in INVENTORY if r["kind"] == "act"}
        pages = {s for s, r in n.FILES.items() if r["kind"] == "it_act"}
        self.assertEqual(len(pages), 11)
        self.assertEqual(len([a for a in acts if a.startswith("IT_")]), 11)
        self.assertEqual(len([a for a in acts if a.startswith("CELEX_")]), 11)
        for r in INVENTORY:
            if r["kind"] == "excluded_provision":
                self.assertTrue(r["note"])

    def test_reuse_and_authenticity_statements_in_the_snapshots(self):
        self.assertIn("Decision 2011/833/EU", n.text("eurlex_legal_notice"))
        self.assertIn("carattere non autentico", n.text("www_normattiva_it_staticPage_legal"))
        self.assertIn("CC-BY 3.0", n.text("mit_gov_it_note_legali"))
        self.assertNotIn("/ricerca/", " ".join(r["source_url"] for r in n.FILES.values()))  # disallowed search path never requested
        self.assertIn("It shall apply from 13 April 2024", n.text("eu_32023R1804"))


if __name__ == "__main__":
    if "--report" in sys.argv:
        sys.argv.remove("--report")
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(Checks)
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        REPORT.update(tests_run=result.testsRun, failures=len(result.failures), errors=len(result.errors))
        (n.OUT / "S05_QA_REPORT.json").write_text(json.dumps(REPORT, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        sys.exit(0 if result.wasSuccessful() else 1)
    unittest.main()
