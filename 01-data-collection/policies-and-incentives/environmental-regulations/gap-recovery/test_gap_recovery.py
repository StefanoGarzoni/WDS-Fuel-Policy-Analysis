"""P05 checks for the additive rows. `--report` writes processed/S05_GAP_RECOVERY_QA_REPORT.json."""
import copy, csv, hashlib, json, re, sys, unittest
from collections import Counter
from pathlib import Path

import build_gap_recovery as b

n = b.n
DS = b.HERE.parent
STAMP = "20261203T161352Z"


def read(path):
    with path.open(encoding="utf-8", newline="") as h:
        return list(csv.DictReader(h))


EV = read(b.OUT / "gr_events.csv")
OB = read(b.OUT / "gr_obligations.csv")
SNAP = read(b.OUT / "gr_snapshots.csv")
SCAN = read(b.OUT / "gr_amendment_scan.csv")
AUTH = read(b.OUT / "gr_authenticity_checks.csv")
V1 = read(n.OUT / "environmental_regulation_obligations.csv")
KEY = ("act_code", "provision", "obligation_type", "scope_code", "emission_class", "period_code", "event_code")


class Checks(unittest.TestCase):
    def test_v1_certified_files_unchanged(self):
        text = (DS / "CERTIFICATION.md").read_text(encoding="utf-8")
        pins = re.findall(r"^\| \[[^\]]+\]\(([^)]+)\) \| `([0-9a-f]{64})` \|", text, re.M)
        self.assertEqual(len(pins), 17)
        for rel, digest in pins:
            self.assertEqual(hashlib.sha256((DS / rel).read_bytes()).hexdigest(), digest, rel)

    def test_v1_rebuild_and_corrections_untouched(self):
        for path, content in n.build()[3].items():
            self.assertEqual(path.read_bytes(), content.encode("utf-8"), path.name)
        self.assertEqual(json.loads((DS / "corrections.json").read_text(encoding="utf-8"))["corrections"], [])

    def test_new_snapshot_manifest_and_attempts(self):
        manifest = read(n.RAW / f"SNAPSHOT_MANIFEST_{STAMP}.csv")
        attempts = read(n.RAW / f"ACQUISITION_ATTEMPTS_{STAMP}.csv")
        self.assertEqual(len(manifest), 54)
        for r in manifest:
            data = (n.RAW / r["snapshot_file"]).read_bytes()
            self.assertEqual((hashlib.sha256(data).hexdigest(), len(data)), (r["sha256"], int(r["bytes"])), r["snapshot_file"])
            self.assertEqual(r["status"], "ok")
        self.assertEqual({p.name for p in (n.RAW / STAMP).iterdir()}, {Path(r["snapshot_file"]).name for r in manifest})
        saved = Counter(a["name"] for a in attempts if a["outcome"] == "saved")
        self.assertEqual(sum(saved.values()), 53)  # the query text itself is saved without a request
        self.assertEqual([a["name"] for a in attempts if a["outcome"] != "saved" and a["http_status"] != "404"], [])
        # every 404 on XHTML was followed by a saved HTML rendition, except the absent robots file
        retried = {a["name"] for a in attempts if a["outcome"] == "HTTP 404"}
        self.assertEqual(retried - set(saved), {"gr_terms_gazzettaufficiale_robots"})

    def test_deterministic_rebuild(self):
        for path, content in b.build().items():
            self.assertEqual(path.read_bytes(), content.encode("utf-8"), path.name)

    def test_quotes_dates_and_shares_in_cited_snapshot(self):
        by_sha = {r["sha256"]: s for s, r in n.FILES.items()}
        for r in OB:
            stem = by_sha[r["source_snapshot_sha256"]]
            self.assertIn(r["quote_original"], b.body(stem))
            if r["application_date"]:
                self.assertIn(r["application_date"], b.dates_in(r["quote_original"], "SOURCE_GLYPH_1G" in r["quality_flag"]))
            if r["min_share_pct"]:
                self.assertIn(r["min_share_pct"].replace(".", ",") + "%", r["quote_original"])
        self.assertEqual({r["act_code"] for r in OB if "SOURCE_GLYPH_1G" in r["quality_flag"]}, {"CELEX_31988L0436"})

    def test_keys_lineage_and_references(self):
        self.assertEqual(len(OB), len({r["obligation_id"] for r in OB}))
        self.assertEqual(len(OB), len({tuple(r[k] for k in KEY) for r in OB}))
        self.assertEqual(len(EV), len({e["event_code"] for e in EV}))
        events = {e["event_code"]: e for e in EV}
        registered = {s["sha256"] for s in SNAP}
        for r in OB:
            self.assertEqual(r["source_id"], b.SOURCE_ID)
            self.assertEqual(events[r["event_code"]]["source_snapshot_sha256"], r["event_snapshot_sha256"])
            self.assertIn(r["source_snapshot_sha256"], registered)
            if r["repeal_evidence_sha256"]:
                self.assertIn(r["repeal_evidence_sha256"], registered)
        for e in EV:
            self.assertIn(e["source_snapshot_sha256"], registered)

    def test_event_dates(self):
        for e in EV:
            self.assertGreaterEqual(e["gazette_publication_date"], e["enacted_date"], e["event_code"])
            self.assertEqual(e["public_known_date"], e["gazette_publication_date"])
            self.assertEqual(e["announced_date"], "")
            self.assertEqual(bool(e["effective_date"]), bool(e["effective_evidence_sha256"]))
            self.assertGreaterEqual(e["enacted_date"], "1970-01-01")
        for r in OB:
            self.assertEqual(r["public_known_date"], {e["event_code"]: e for e in EV}[r["event_code"]]["gazette_publication_date"])
            self.assertTrue(not r["application_date"] or "1970-01-01" <= r["application_date"] <= "2031-12-31")

    def test_quote_wording_supports_the_obligation_type(self):
        verbs = {"EEC_TYPE_APPROVAL_DOCUMENT_REFUSAL": r"non possono più rilasciare il documento",
                 "NEW_TYPE_APPROVAL_REFUSAL": r"negano|devono negare|non concedono più|non rilasciano più|non possono concedere",
                 "NEW_VEHICLE_REGISTRATION_SALE_BAN": r"vietano|negano l'immatricolazione|rifiutano l'immatricolazione",
                 "NEW_VEHICLE_FIRST_REGISTRATION_BAN": r"vietano la prima messa in circolazione",
                 "LIMIT_APPLIES_NEW_TYPES": r"ha effetto a decorrere", "LIMIT_APPLIES_NEW_VEHICLES": r"ha effetto a decorrere",
                 "PUBLIC_PROCUREMENT_MIN_SHARE": r"Obiettivi minimi"}
        for r in OB:
            self.assertRegex(r["quote_original"], verbs[r["obligation_type"]], r["act_code"] + " " + r["provision"])

    def test_repeals_from_repealing_text(self):
        for r in OB:
            if r["act_repeal_date"]:
                self.assertTrue(b.repeal_listed(r["act_code"], b.REPEALS[r["act_code"]][4]), r["act_code"])
                self.assertLess(r["application_date"], r["act_repeal_date"])
        self.assertEqual(sum(1 for r in OB if not r["act_repeal_date"]), 6)  # only the Italian rows

    def test_cross_source_consistency(self):
        """Italian Tabella 3 shares equal the Italy row of Directive (EU) 2019/1161 annex (v1 rows)."""
        eu = {(r["scope_code"], r["period_code"]): float(r["min_share_pct"]) for r in V1 if r["act_code"] == "CELEX_32019L1161"}
        it = {(r["scope_code"], r["period_code"]): float(r["min_share_pct"]) for r in OB if r["act_code"] == "IT_DLGS_187_2021"}
        self.assertEqual(it, eu)
        periods = {(r["period_code"], r["application_date"], r["application_end_date"]) for r in V1 if r["act_code"] == "IT_DLGS_187_2021"}
        self.assertEqual({(r["period_code"], r["application_date"], r["application_end_date"]) for r in OB if r["act_code"] == "IT_DLGS_187_2021"}, periods)

    def test_documented_restatements(self):
        v1 = {(r["obligation_type"], r["scope_code"], r["application_date"]) for r in V1}
        # procurement rows are compared in test_cross_source_consistency
        restated = sorted(f"{r['act_code']} {r['provision']} {r['scope_code']}" for r in OB
                          if r["obligation_type"] != "PUBLIC_PROCUREMENT_MIN_SHARE"
                          and (r["obligation_type"], r["scope_code"], r["application_date"]) in v1)
        self.assertEqual(restated, ["CELEX_32002L0080 art. 2(3)-(4) M_LE2500_N1_I",
                                    "CELEX_32002L0080 art. 2(3)-(4) N1_II_III_M_GT2500"])
        # 2001/27 art. 2(3) repeats the 1999/96 row A ban date for compression-ignition engines (v1 scope HD_CI_GAS)
        self.assertIn(("NEW_VEHICLE_REGISTRATION_SALE_BAN", "HD_CI_GAS", "2001-10-01"), v1)

    def test_scan_covers_every_not_extracted_act(self):
        inventory = read(n.OUT / "act_inventory.csv")
        expected = {r["act_code"][6:] for r in inventory if r["status"] == "NOT_EXTRACTED"}
        self.assertEqual([r["celex"] for r in SCAN if r["celex"] in expected].__len__(), len(expected))
        self.assertEqual({r["celex"] for r in SCAN}, expected)
        acquired = {s[6:] for s in n.FILES if s.startswith("gr_eu_3")}
        self.assertEqual({r["celex"] for r in SCAN if r["snapshot_file"]}, acquired)
        transcribed = {r["celex"] for r in SCAN if r["disposition"].startswith("TRANSCRIBED")}
        self.assertEqual({e["event_code"][6:] for e in EV if e["event_code"].startswith("CELEX_")}, transcribed)

    def test_authenticity_checks(self):
        self.assertEqual(len(AUTH), 5)
        self.assertEqual([a for a in AUTH if a["result"] == "NOT_CONFIRMED"], [])

    def test_mutation_is_caught(self):
        saved = copy.deepcopy(b.SPECS)
        try:
            next(s for s in b.SPECS if s["min_share_pct"] == "45")["min_share_pct"] = "46"
            with self.assertRaises(ValueError):
                b.obligations(b.eu_events())
            b.SPECS[:] = copy.deepcopy(saved)
            b.SPECS[0]["application_date"] = "1975-10-02"
            with self.assertRaises(ValueError):
                b.obligations(b.eu_events())
        finally:
            b.SPECS[:] = saved


if __name__ == "__main__":
    report = "--report" in sys.argv
    if report:
        sys.argv.remove("--report")
    result = unittest.main(exit=False, verbosity=2).result
    if report:
        summary = {"tests_run": result.testsRun, "failures": len(result.failures), "errors": len(result.errors),
                   "events": len(EV), "obligations": len(OB), "snapshots_registered": len(SNAP),
                   "obligations_by_type": dict(sorted(Counter(r["obligation_type"] for r in OB).items())),
                   "obligations_by_jurisdiction": dict(sorted(Counter(r["jurisdiction"] for r in OB).items())),
                   "application_date_range": [min(r["application_date"] for r in OB if r["application_date"]),
                                              max(r["application_date"] for r in OB if r["application_date"])],
                   "scan_by_disposition": dict(sorted(Counter(r["disposition"] for r in SCAN).items())),
                   "authenticity_results": dict(Counter(a["result"] for a in AUTH)), "source_corrections": 0}
        (b.OUT / "S05_GAP_RECOVERY_QA_REPORT.json").write_bytes((json.dumps(summary, indent=2) + "\n").encode())
    sys.exit(not result.wasSuccessful())
