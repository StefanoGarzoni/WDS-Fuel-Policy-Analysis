"""P05 checks for the additive recovery. `--report` writes processed/S05_GAP_RECOVERY_QA_REPORT.json.

usage:  python -B gap-recovery/test_gap_recovery.py [--report]
"""
import csv, hashlib, io, json, re, sys, unittest
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_gap_recovery as b  # noqa: E402

v1 = b.v1
BUILT = b.build()
REPORT = {}


def disk(name):
    return list(csv.DictReader(io.StringIO((b.OUT / name).read_text(encoding="utf-8"))))


class Checks(unittest.TestCase):
    def test_v1_certified_files_unchanged(self):
        cert = (v1.HERE / "CERTIFICATION.md").read_text(encoding="utf-8")
        pairs = re.findall(r"^\| \[[^\]]+\]\(([^)]+)\) \| `([0-9a-f]{64})` \|", cert, re.M)
        for rel, h in pairs:
            self.assertEqual(hashlib.sha256((v1.HERE / rel.replace("\\", "/")).read_bytes()).hexdigest(), h, rel)
        self.assertEqual(json.loads((v1.HERE / "corrections.json").read_text(encoding="utf-8")), {"corrections": []})
        REPORT["v1_fingerprints_unchanged"] = len(pairs)

    def test_gr_raw_hashes_and_no_unlisted_file(self):
        on_disk = {p.relative_to(b.RAW).as_posix() for p in b.RAW.glob("*/*")}
        self.assertEqual(on_disk, {r["snapshot_file"] for r in b.FILES.values()})
        manifests = sorted(p.name for p in b.RAW.glob("SNAPSHOT_MANIFEST_GR_*.csv"))
        self.assertEqual(len(manifests), 3)
        status = {}
        for f in b.FAILED:
            status[(f["kind"], f["status"])] = status.get((f["kind"], f["status"]), 0) + 1
        # 2 consolidated texts 404 (AFIR-003), 3 update windows over the API limits, sub-article probes ending in 404
        self.assertEqual(status[("eu_consolidated_text", "failed: HTTP 404")], 2)
        self.assertEqual(status[("it_updated", "failed: HTTP 400")], 3)
        self.assertEqual(set(status) - {("it_article", "failed: HTTP 404")},
                         {("eu_consolidated_text", "failed: HTTP 404"), ("it_updated", "failed: HTTP 400")})
        self.assertFalse(any("blocked" in f["status"] for f in b.FAILED))
        REPORT.update(gr_raw_files=len(on_disk), gr_manifests=manifests, gr_failed_rows=len(b.FAILED))

    def test_deterministic_rebuild(self):
        for path, content in BUILT["files"].items():
            self.assertEqual(path.read_bytes(), content.encode("utf-8"), path.name)

    def test_mutation_is_detected(self):
        rows = disk("gr_obligations.csv")
        rows[0]["target_value"] = "2"
        self.assertNotEqual(b.csv_text(rows, v1.OBLIGATION_FIELDS).encode("utf-8"), (b.OUT / "gr_obligations.csv").read_bytes())

    def test_quotes_values_dates_in_snapshot(self):
        body = b.text(b.TENT)
        for r in BUILT["obligations"]:
            self.assertIn(r["quote_original"], body)
            self.assertEqual(r["source_snapshot_sha256"], b.sha(b.TENT))
            if r["metric_code"] != "NONE":
                self.assertIn(r["target_text"], r["quote_original"])
                self.assertGreater(float(r["target_value"]), 0)
            if r["deadline_date"]:
                self.assertIn(r["deadline_text"], r["quote_original"])
                self.assertIn(r["deadline_date"], v1.dates_in(r["quote_original"]))
        REPORT["obligations"] = len(BUILT["obligations"])

    def test_keys_lineage_and_no_collision_with_v1(self):
        rows = BUILT["obligations"]
        keys = {tuple(r[k] for k in ("act_code", "provision", "obligation_type", "scope_code", "metric_code", "period_code", "event_code")) for r in rows}
        self.assertEqual(len(keys), len(rows))
        self.assertEqual(len({r["obligation_id"] for r in rows}), len(rows))
        v1rows = disk_v1 = list(csv.DictReader(io.StringIO((v1.OUT / "afir_obligations.csv").read_text(encoding="utf-8"))))
        self.assertFalse({r["obligation_id"] for r in rows} & {r["obligation_id"] for r in disk_v1})
        self.assertFalse({r["act_code"] for r in rows} & {r["act_code"] for r in v1rows})
        self.assertTrue(all(r["source_id"] == b.SOURCE_ID for r in rows + [BUILT["event"]]))
        self.assertEqual({s["snapshot_sha256"] for s in BUILT["snapshots"]}, {r["source_snapshot_sha256"] for r in rows})

    def test_event_dates(self):
        e = BUILT["event"]
        self.assertTrue(e["enacted_date"] <= e["gazette_publication_date"] <= e["effective_date"])
        self.assertEqual((e["enacted_date"], e["gazette_publication_date"], e["effective_date"]), ("2024-06-13", "2024-06-28", "2024-07-18"))
        self.assertEqual(e["announced_date"], "")
        self.assertTrue(all(r["public_known_date"] == e["gazette_publication_date"] for r in BUILT["obligations"]))
        self.assertTrue("1970-01-01" <= min(r["deadline_date"] or "9999" for r in BUILT["obligations"]))

    def test_corrections_exact_key(self):
        corr = json.loads((b.CORR_PATH).read_text(encoding="utf-8"))["corrections"]
        self.assertEqual(len(corr), 1)
        c = corr[0]
        v1row = {r["obligation_id"]: r for r in csv.DictReader(io.StringIO((v1.OUT / "afir_obligations.csv").read_text(encoding="utf-8")))}[c["key"]["obligation_id"]]
        self.assertEqual((v1row["source_snapshot_sha256"], v1row[c["field"]]), (c["source_snapshot_sha256"], c["original_value"]))
        self.assertEqual((c["issue"], c["corrected_value"], c["applied_in_sql"]), ("AFIR-006", "2021-11-12", False))
        self.assertIn("It shall apply from 12 November 2021.", v1.text("eu_32019R1745"))
        self.assertIn("AFIR-006", (v1.HERE / "DISCREPANCIES.md").read_text(encoding="utf-8"))

    def test_every_candidate_is_screened(self):
        rel = list(csv.DictReader(io.StringIO(b.raw("eu_sparql_relations_32023R1804").decode("utf-8"))))
        legal = {r["celex"] for r in rel if r["celex"][0] == "3"}
        screened = {r["candidate"] for r in BUILT["screening"]}
        v1_acts = set(v1.EU_ACTS)  # keys are bare CELEX numbers
        self.assertEqual(legal - v1_acts - {"32023R1804"} - screened, set())
        it = {s for s in b.FILES if s.startswith("it_dlgs_") and "2023/1804" in b.text(s)}
        self.assertEqual(len(it), 3)
        self.assertEqual(sum(r["candidate"].startswith("D.Lgs.") and r["decision"] == "include" for r in BUILT["screening"]), 0)
        REPORT["eu_legal_acts_related"] = len(legal)
        REPORT["screening_decisions"] = {d: sum(r["decision"] == d for r in BUILT["screening"]) for d in {r["decision"] for r in BUILT["screening"]}}

    def test_update_windows_cover_the_period_and_257_not_updated(self):
        ok = sorted({(r["window_start"], r["window_end"]) for r in BUILT["updates"] if not r["status"].startswith("UNCOVERED")})
        gaps = sorted({(r["window_start"], r["window_end"]) for r in BUILT["updates"] if r["status"].startswith("UNCOVERED")})
        days, day = set(), date(2021, 12, 11)
        while day <= date(2026, 12, 3):
            days.add(day.isoformat()); day += timedelta(1)
        covered = {d for d in days if any(a <= d <= z for a, z in ok)}
        uncovered = {d for d in days if any(a <= d <= z for a, z in gaps)}
        self.assertEqual(days - covered, uncovered)
        self.assertEqual(gaps, [("2025-04-11", "2025-05-10")])
        rows257 = [r for r in BUILT["updates"] if r["act"] == "DECRETO LEGISLATIVO 257/2016"]
        self.assertTrue(all(r["status"] in ("NOT_LISTED",) or r["status"].startswith("UNCOVERED") for r in rows257))
        after = [r for r in BUILT["updates"] if r["last_modified"] > b.V1_IT_RETRIEVED]
        self.assertEqual(after, [])  # no v1 Italian act changed on Normattiva after the v1 acquisition
        REPORT.update(update_days_covered=len(covered), update_days_uncovered=len(uncovered),
                      dlgs_257_2016_listed=sum(r["status"] == "LISTED" for r in rows257))


if __name__ == "__main__":
    report = "--report" in sys.argv
    result = unittest.main(argv=[sys.argv[0]], exit=False, verbosity=1).result
    if report:
        REPORT.update(tests_run=result.testsRun, failures=len(result.failures), errors=len(result.errors))
        (b.OUT / "S05_GAP_RECOVERY_QA_REPORT.json").write_text(json.dumps(REPORT, indent=2, sort_keys=True) + "\n",
                                                                encoding="utf-8", newline="\n")
    sys.exit(not result.wasSuccessful())
