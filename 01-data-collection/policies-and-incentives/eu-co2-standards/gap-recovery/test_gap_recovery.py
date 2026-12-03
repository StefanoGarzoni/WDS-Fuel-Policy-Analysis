"""P05 checks for the eu-co2-standards post-S09 recovery (stdlib unittest).

Run: python -I gap-recovery/test_gap_recovery.py   -> also writes processed/S05_GAP_RECOVERY_QA_REPORT.json
"""
import csv, hashlib, json, re, subprocess, sys, unittest
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
DS = HERE.parent
sys.path.insert(0, str(HERE))
import build_gap_recovery as gr  # noqa: E402
import acquire_gap_recovery as acq  # noqa: E402
v1 = gr.v1

EVENTS, TARGETS, RES, FILES = gr.build()
CERT = dict(re.findall(r"^\| `([\w/.]+)` \| `([0-9a-f]{64})` \|", (DS / "CERTIFICATION.md").read_text(encoding="utf-8"), re.M))


def sha_file(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


class V1Unchanged(unittest.TestCase):
    def test_v1_fingerprints(self):
        for rel in ["processed/eu_co2_events.csv", "processed/eu_co2_fleet_targets.csv", "processed/act_inventory.csv",
                    "load_eu_co2_standards_sqlserver.sql", "validate_eu_co2_standards_s08.sql"]:
            self.assertEqual(sha_file(DS / rel), CERT[rel], rel)
        self.assertEqual(sha_file(DS / "../../database/schema/061_fleet_co2_targets.sql"), CERT["database/schema/061_fleet_co2_targets.sql"])

    def test_v1_corrections_empty_and_v1_suite_passes(self):
        self.assertEqual((DS / "corrections.json").read_text(encoding="utf-8").strip(), "[]")
        r = subprocess.run([sys.executable, "-I", str(DS / "test_eu_co2_standards.py")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])


class Acquisition(unittest.TestCase):
    def test_gap_recovery_manifests_verify(self):
        r = subprocess.run([sys.executable, "-I", str(HERE / "acquire_gap_recovery.py"), "verify"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_amender_list_unchanged_on_2026_12_03(self):  # EUC-007
        new = sorted({r["amender"] for r in gr.sparql("amenders")})
        self.assertEqual(new, sorted(v1.AMENDERS))

    def test_only_2023_1623_states_absolute_fleet_wide_targets(self):  # EUC-004 negative evidence
        hits = [c for c in acq.DECISIONS if "EU fleet-wide target 20" in gr.text(f"eu_{c}.xhtml")]
        self.assertEqual(hits, ["32023D1623"])


class Rebuild(unittest.TestCase):
    def test_outputs_are_byte_identical(self):
        for path, content in FILES.items():
            self.assertEqual(path.read_bytes(), content.encode("utf-8"), path.name)


class Values(unittest.TestCase):
    def test_quotes_values_years(self):
        for t in TARGETS:
            ref = next(r for r in gr.TARGETS if f"CELEX_{r[2]}" == t["event_code"] and r[4] == t["provision"])
            body, sha = gr.source_text(ref[0])
            self.assertIn(t["quote_original"], body[body.find(ref[1]):], t["target_id"])
            self.assertEqual(t["source_snapshot_sha256"], sha)
            self.assertIn(t["target_text"], t["quote_original"])
            self.assertEqual(gr.number(t["target_text"]), t["target_value"])
            for y in (t["applies_from_year"], t["applies_to_year"]):
                if y:
                    self.assertIn(str(y), t["quote_original"])

    def test_expected_scope(self):
        self.assertEqual(len(EVENTS), 10)
        self.assertEqual(Counter(t["metric_code"] for t in TARGETS), Counter(
            {"SUPER_CREDIT_MULTIPLIER": 18, "FLEET_WIDE_TARGET": 4, "RECOMMENDED_COLLECTIVE_TARGET": 3,
             "SUPER_CREDIT_CAP": 2, "SUPER_CREDIT_VEHICLE_CAP": 1}))
        got = {(t["vehicle_category"], t["metric_code"], t["period_code"], t["event_code"]): t["target_value"] for t in TARGETS}
        for k, v in {("M1", "FLEET_WIDE_TARGET", "Y2025", "CELEX_32023D1623"): "93.6",
                     ("M1", "FLEET_WIDE_TARGET", "Y2030", "CELEX_32023D1623"): "49.5",
                     ("N1", "FLEET_WIDE_TARGET", "Y2025", "CELEX_32023D1623"): "153.9",
                     ("N1", "FLEET_WIDE_TARGET", "Y2030", "CELEX_32023D1623"): "90.6",
                     ("M1", "RECOMMENDED_COLLECTIVE_TARGET", "Y2008", "CELEX_31999H0125"): "140",
                     ("M1", "SUPER_CREDIT_MULTIPLIER", "Y2012", "CELEX_32009R0443"): "3.5",
                     ("M1", "SUPER_CREDIT_MULTIPLIER", "Y2021", "CELEX_32019R0631"): "1.67",
                     ("N1", "SUPER_CREDIT_VEHICLE_CAP", "NONE", "CELEX_32011R0510"): "25000"}.items():
            self.assertEqual(got[k], v, k)

    def test_keys_unique_and_lineage(self):
        nat = [(t["act_code"], t["provision"], t["vehicle_category"], t["metric_code"], t["period_code"], t["event_code"]) for t in TARGETS]
        self.assertEqual(len(set(nat)), len(nat))
        self.assertEqual(len({t["target_id"] for t in TARGETS}), len(TARGETS))
        ev = {(e["source_snapshot_sha256"], e["event_code"]) for e in EVENTS}
        for t in TARGETS:
            self.assertEqual(t["source_id"], gr.SOURCE_ID)
            self.assertIn((t["event_snapshot_sha256"], t["event_code"]), ev)

    def test_2019_631_art5_not_amended_later(self):
        for a in ("eu_32023R0851", "eu_32025R1214"):
            body = v1.text(a)
            self.assertIsNone(re.search(r"Article 5\b(?!\(|a)", body[body.find(v1.ENACT):]), a)


class Dates(unittest.TestCase):
    def test_copied_events_equal_v1(self):
        old = {e["event_code"]: e for e in v1.eu_events()}
        for e in EVENTS[:4]:
            self.assertEqual({**e, "source_id": v1.SOURCE_ID}, old[e["event_code"]])

    def test_new_event_dates(self):
        by = {e["event_code"]: e for e in EVENTS}
        for c in ["CELEX_31999H0125", "CELEX_32000H0303", "CELEX_32000H0304", "CELEX_32000D1753", "CELEX_32023D1623"]:
            e = by[c]
            self.assertEqual(gr.META[(c[6:], "document")], {e["enacted_date"]})
            self.assertEqual(gr.META[(c[6:], "oj_publication")], {e["gazette_publication_date"]})
            self.assertEqual(e["effective_date"], "")  # no entry-into-force rule in the text: never imputed
            self.assertLessEqual(e["enacted_date"], e["gazette_publication_date"])
        p = by["COM_2025_0995"]
        self.assertEqual((p["announced_date"], p["enacted_date"], p["public_known_date"]), ("2025-12-16", "", ""))

    def test_all_dates_in_policy_window(self):
        for row in EVENTS + TARGETS:
            for k, v in row.items():
                if k.endswith("_date") or k.startswith("wording_valid"):
                    if v:
                        self.assertTrue("1970-01-01" <= v <= gr.UPPER.isoformat(), (k, v))

    def test_wording_end_published_after_start(self):
        for t in TARGETS:
            self.assertEqual(bool(t["wording_valid_to"]), bool(t["wording_ended_known_date"]))
            if t["wording_valid_to"]:
                self.assertGreater(t["wording_ended_known_date"], t["public_known_date"])
                self.assertGreaterEqual(t["wording_valid_to"], t["wording_valid_from"])


class Resolutions(unittest.TestCase):
    def test_resolutions_and_corrections(self):
        self.assertEqual(Counter(r["status"] for r in RES), Counter({"RESOLVED": 4, "OPEN": 3}))
        old = {e["event_code"]: e for e in v1.eu_events()}
        corr = json.loads(FILES[HERE / "corrections.json"])
        self.assertEqual(len(corr), 4)
        for c in corr:
            e = old[c["key"]["event_code"]]
            self.assertEqual((c["source_id"], c["source_snapshot_sha256"], e["announced_date"]),
                             (v1.SOURCE_ID, e["source_snapshot_sha256"], ""))
            self.assertEqual(c["new_value"], c["evidence"]["printed_date"])
            self.assertEqual(c["new_value"], c["evidence"]["cellar_document_date"])
            self.assertEqual(hashlib.sha256((DS / c["evidence"]["file"]).read_bytes()).hexdigest(), c["evidence"]["sha256"])
            self.assertLessEqual(c["new_value"], e["enacted_date"])
            self.assertFalse(c["applied_in_sql"])


if __name__ == "__main__":
    result = unittest.main(exit=False, verbosity=1).result
    report = {"tests_run": result.testsRun, "failures": len(result.failures), "errors": len(result.errors),
              "events": len(EVENTS), "targets": len(TARGETS), "resolutions": dict(Counter(r["status"] for r in RES)),
              "outputs_sha256": {p.name: hashlib.sha256(c.encode("utf-8")).hexdigest() for p, c in FILES.items()}}
    if result.wasSuccessful():
        (HERE / "processed" / "S05_GAP_RECOVERY_QA_REPORT.json").write_bytes(
            (json.dumps(report, indent=1) + "\n").encode("utf-8"))
    sys.exit(0 if result.wasSuccessful() else 1)
