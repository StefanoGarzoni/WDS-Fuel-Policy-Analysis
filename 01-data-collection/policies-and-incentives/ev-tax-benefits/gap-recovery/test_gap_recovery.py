"""P05 regression tests for the ev-tax-benefits gap recovery. Run: python -I gap-recovery/test_gap_recovery.py -v
Writes processed/S05_GAP_RECOVERY_QA_REPORT.json with the result of every test.
"""
import csv, hashlib, io, json, re, subprocess, sys, unittest
from datetime import date
from pathlib import Path

GR = Path(__file__).resolve().parent
DS = GR.parent
sys.path.insert(0, str(GR))
import build_gap_recovery as b  # noqa: E402

OUT = b.build()
BEN = list(csv.DictReader(io.StringIO(OUT["processed/gr_policy_benefits.csv"])))
EV = list(csv.DictReader(io.StringIO(OUT["processed/gr_policy_events.csv"])))
RES = list(csv.DictReader(io.StringIO(OUT["processed/gr_date_resolutions.csv"])))
V2_FINGERPRINTS = {"processed/policy_benefits.csv": "0a413818364f6c9979f13e0313e4f7e7e10b3edb75bbd179ef7d03157264df03",
                   "processed/policy_events.csv": "dc296b6a5a9266e54ce379b9bacf40cf3de5f1082d875839cb59df5ad66e3c81",
                   "load_ev_tax_benefits_sqlserver.sql": "838e668b072199ebc878a7a0fed60a28f5f3ebf401c7dd862622614aed79f5a3"}


def sha(data):
    return hashlib.sha256(data).hexdigest()


class Certified(unittest.TestCase):
    def test_v2_files_unchanged(self):
        for rel, expected in V2_FINGERPRINTS.items():  # S06 fingerprints are LF bytes (DISC-EVT-008)
            self.assertEqual(sha((DS / rel).read_bytes().replace(b"\r\n", b"\n")), expected, rel)
        self.assertEqual(json.loads((DS / "corrections.json").read_text(encoding="utf-8"))["corrections"], [])
        self.assertEqual(sorted(p.name for p in (DS / "raw").iterdir() if p.is_dir()),
                         ["20261202T142812Z", "20261202T151342Z"])


class Snapshot(unittest.TestCase):
    def test_manifest_hashes_sizes_and_blocks(self):
        rows = list(csv.DictReader(io.StringIO((GR / f"raw/SNAPSHOT_MANIFEST_{b.STAMP}.csv").read_text(encoding="utf-8"))))
        ok = [r for r in rows if r["status"] == "ok"]
        self.assertEqual(len(ok), 12)
        for r in ok:
            data = (GR / "raw" / r["snapshot_file"]).read_bytes()
            self.assertEqual((sha(data), len(data)), (r["sha256"], int(r["bytes"])), r["snapshot_file"])
            self.assertRegex(r["retrieved_at_utc"], r"^2026-12-03T\d\d:\d\d:\d\dZ$")
        self.assertEqual({p.name for p in (GR / "raw" / b.STAMP).iterdir()}, {r["snapshot_file"].split("/")[1] for r in ok})
        self.assertEqual({r["source_url"].split("/")[2] for r in rows if r["status"].startswith("blocked")},
                         {"www.legifrance.gouv.fr", "normelombardia.consiglio.regione.lombardia.it", "www.recht.bund.de"})


class Outputs(unittest.TestCase):
    def test_outputs_are_reproducible(self):
        for rel, content in OUT.items():
            self.assertEqual((GR / rel).read_bytes(), content.encode("utf-8"), rel)

    def test_mutation_is_detected(self):
        stored = (GR / "processed/gr_policy_benefits.csv").read_text(encoding="utf-8")
        self.assertNotEqual(stored.replace(",7,", ",9,", 1), OUT["processed/gr_policy_benefits.csv"])

    def test_counts_keys_and_lineage(self):
        self.assertEqual((len(BEN), len(EV), len(RES)), (2, 2, 9))
        key = ("source_id", "jurisdiction_code", "act_code", "provision", "text_version_label", "powertrain")
        self.assertEqual(len({tuple(r[k] for k in key) for r in BEN}), 2)
        shas = {r["sha256"] for r in b.MANIFEST.values()}
        for r in BEN + EV:
            self.assertEqual(r["source_id"], b.SOURCE_ID)
            self.assertIn(r["source_snapshot_sha256"], shas)
        sql = OUT["load_gap_recovery_sqlserver.sql"]
        for r in BEN + EV:
            self.assertIn(r["source_snapshot_sha256"], sql)
        self.assertIn("'ev-tax-benefits-gap-recovery'", sql)


class Values(unittest.TestCase):
    def test_every_text_part_is_in_its_snapshot(self):
        for r in BEN:
            stem = next(s for s, m in b.MANIFEST.items() if m["sha256"] == r["source_snapshot_sha256"])
            for part in r["text_original"].split(" [...] "):
                self.assertIn(part, b.text(stem), r["benefit_code"])
            for phrase in (r["vehicle_scope_original"], r["benefit_value_original"], r["duration_original"]):
                self.assertIn(phrase, r["text_original"])

    def test_typed_values_are_stated(self):
        words = {"7": "sette anni", "8": "otto anni"}
        for r in BEN:
            self.assertEqual(r["payable_share"], "0")
            self.assertIn(words[r["duration_years"]], r["duration_original"])
            self.assertIn("rottamazione", r["text_original"])
            self.assertIn("CONDITIONAL_ON_SCRAPPING_EURO0_4", r["quality_flag"])
            self.assertEqual(r["eligibility_from"], "")  # "successivamente alla data di entrata in vigore": not a printed date

    def test_campania_chain_is_contiguous_and_evidenced(self):
        old, new = sorted(BEN, key=lambda r: r["valid_from"])
        self.assertEqual((old["valid_from"], old["valid_to"], new["valid_from"], new["valid_to"]),
                         ("2020-08-18", "2023-12-31", "2024-01-01", ""))
        self.assertIn("quindici giorni dopo la sua pubblicazione", old["text_original"])
        self.assertIn("gennaio 2024.", new["text_original"])
        # an end date taken from a later act is known only from that act's retrieval
        self.assertGreaterEqual(old["retrieved_at_utc"], b.MANIFEST["cam_lr24_2023_vigente"]["retrieved_at_utc"][:-1])
        ev = {e["event_code"]: e for e in EV}
        self.assertEqual(ev["IT72_LR_36_2020"]["effective_date"], old["valid_from"])
        self.assertEqual(ev["IT72_LR_24_2023"]["effective_date"], new["valid_from"])

    def test_event_dates_ordered_and_in_range(self):
        for e in EV:
            dates = [e[c] for c in ("enacted_date", "gazette_publication_date", "effective_date") if e[c]]
            self.assertEqual(dates, sorted(dates), e["event_code"])
            self.assertEqual(e["announced_date"], "")
            for d in dates:
                self.assertTrue(date(1970, 1, 1) <= date.fromisoformat(d) <= date(2026, 12, 3))
        self.assertEqual(next(e for e in EV if e["event_code"] == "IT72_LR_24_2023")["gazette_publication_date"], "")


class Resolutions(unittest.TestCase):
    def test_fills_are_exact_key_and_quoted(self):
        v2 = {r["event_code"]: r for r in csv.DictReader(io.StringIO((DS / "processed/policy_events.csv").read_text(encoding="utf-8")))}
        corr = json.loads(OUT["corrections.json"])
        self.assertFalse(corr["applied_in_sql"])
        self.assertEqual(len(corr["corrections"]), len(RES))
        for r, c in zip(RES, corr["corrections"]):
            row = v2[r["event_code"]]
            self.assertEqual(row[r["field"]], "")  # only NULL fills, never an overwrite
            self.assertEqual(c["key"]["source_snapshot_sha256"], row["source_snapshot_sha256"])
            self.assertIn(r["quote"], b.text(Path(r["evidence_snapshot"]).stem))
            if r["field"] != "public_date_basis":
                self.assertEqual(r["resolved_value"], row["effective_date"])  # acts in force on publication day
            self.assertEqual(r["issue_id"], "DISC-EVT-010")


if __name__ == "__main__":
    result = unittest.main(exit=False, verbosity=2).result
    failed = {t.id() for t, _ in result.failures + result.errors}
    names = sorted(t.id() for suite in unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__]) for t in suite)
    report = {"command": "python -I gap-recovery/test_gap_recovery.py -v", "tests_run": result.testsRun,
              "passed": [n for n in names if n not in failed], "failed": sorted(failed),
              "row_counts": {"gr_policy_benefits": len(BEN), "gr_policy_events": len(EV), "gr_date_resolutions": len(RES)}}
    (GR / "processed/S05_GAP_RECOVERY_QA_REPORT.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8",
                                                                   newline="\n")
    sys.exit(1 if failed else 0)
