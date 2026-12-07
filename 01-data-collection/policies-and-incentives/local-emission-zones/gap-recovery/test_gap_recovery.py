"""P05 regression for the gap recovery. Run from the dataset folder:
python -B -m unittest -v gap-recovery/test_gap_recovery.py      (needs pdftotext; writes the QA report with --report)
"""
import csv, hashlib, io, json, re, sys, unittest
from collections import Counter
from pathlib import Path

GR = Path(__file__).resolve().parent
sys.path.insert(0, str(GR))
import build_gap_recovery as g  # noqa: E402

n, DS = g.n, g.DS
DATA = g.build()
RULES, CONDS = DATA["access_restrictions"], DATA["access_restriction_conditions"]


def v1(table):
    return list(csv.DictReader(io.StringIO((DS / "processed" / f"{table}.csv").read_text(encoding="utf-8"))))


V1_RULES, V1_CONDS = v1("access_restrictions"), v1("access_restriction_conditions")


def text(rows, act, kind):
    return next(r["text_original"] for r in rows if r["act_code"] == act and r["condition_type"] == kind)


class V1Unchanged(unittest.TestCase):
    def test_v1_fingerprints_and_empty_corrections(self):
        cert = (DS / "CERTIFICATION.md").read_text(encoding="utf-8")
        pairs = re.findall(r"^\| \[[^\]]+\]\(([^)]+)\) \| `([0-9a-f]{64})` \|", cert, re.M)
        self.assertEqual(len(pairs), 15)
        for rel, digest in pairs:
            self.assertEqual(hashlib.sha256((DS / rel).read_bytes()).hexdigest(), digest, rel)
        self.assertEqual(json.loads((DS / "corrections.json").read_text(encoding="utf-8"))["corrections"], [])


class Provenance(unittest.TestCase):
    def test_snapshot_matches_manifest_and_nothing_unlisted(self):
        with open(g.MANIFEST, encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        stored = {r["snapshot_file"]: r for r in rows if r["status"] == "ok"}
        for name, r in stored.items():
            data = (GR / "raw" / name).read_bytes()
            self.assertEqual((hashlib.sha256(data).hexdigest(), len(data)), (r["sha256"], int(r["bytes"])), name)
        on_disk = {p.relative_to(GR / "raw").as_posix() for p in (GR / "raw").glob("*/*")}
        self.assertEqual(on_disk, set(stored))
        self.assertEqual((len(rows), len(stored)), (5, 4))
        failed = [r for r in rows if r["status"] != "ok"]
        self.assertEqual(failed[0]["final_url"], "https://www.regione.lombardia.it/404")  # LEZ-002 URL is gone

    def test_official_act_is_the_exact_start_of_the_municipal_copy(self):
        self.assertGreater(g.check_authenticity(), 19000)

    def test_cover_letter_sends_the_act(self):
        letter = n.flat("\f".join(n.pdf_pages("LETTER")))
        self.assertIn("ha approvato la delibera n. 4843 del 28 luglio 2025 (in Allegato)", letter)
        self.assertIn("AI COMUNI DI FASCIA 1", letter)

    def test_lineage(self):
        copy = g.copy_meta()["sha256"]
        act = n.meta("ACT_4843")["sha256"]
        self.assertEqual({r["source_snapshot_sha256"] for r in RULES + CONDS}, {copy})
        self.assertEqual({r["supporting_snapshot_sha256"] for r in RULES}, {act})
        self.assertEqual({sha for sha, _, _ in g.snapshots()}, {copy, act})
        self.assertEqual({r["source_id"] for r in RULES + CONDS}, {g.SOURCE_ID})


class Normalized(unittest.TestCase):
    def test_deterministic_rebuild(self):
        for path, content in g.outputs(DATA).items():
            self.assertEqual(path.read_bytes(), content.encode("utf-8"), path.name)

    def test_mutation_is_detected(self):
        path = g.PROCESSED / "gr_access_restrictions.csv"
        altered = path.read_bytes().replace(b"07:30", b"08:30", 1)
        self.assertNotEqual(altered, g.outputs(DATA)[path].encode("utf-8"))

    def test_counts_keys_and_unproven_dates(self):
        self.assertEqual(Counter(r["record_type"] for r in RULES), {"ANNEX_RULE": 16, "ANNEX_SCHEDULED_RULE": 3})
        self.assertEqual(len(CONDS), 6)
        key = ("act_code", "record_type", "vehicle_category", "fuel", "euro_class", "area_code")
        self.assertEqual(len({tuple(r[k] for k in key) for r in RULES}), 19)
        self.assertEqual(len({r["condition_type"] for r in CONDS}), 6)
        self.assertEqual({r["announced_date"] for r in RULES}, {""})
        for r in RULES:
            if r["record_type"] == "ANNEX_RULE":
                self.assertEqual((r["effective_date"], r["effective_basis"]), ("", "BURL_PUBLICATION_DATE_NOT_ACQUIRED"))

    def test_each_label_is_on_its_cited_page(self):
        pages = n.pdf_pages("ANNEX_4843")
        for r in RULES:
            p = int(r["evidence_page"])
            self.assertIn(r["euro_label_original"], " ".join(n.flat(x) for x in pages[p - 1:p + 1]), r["restriction_id"])

    def test_condition_sections_lose_no_annex_text(self):
        t = n.annex_text("ANNEX_4843")
        self.assertEqual(" ".join(n.sections("ANNEX_4843").values()), t[t.index("A) Misure strutturali"):])


class CrossSource(unittest.TestCase):
    def test_base_regime_identical_to_2634_and_6846(self):
        f = ("vehicle_category", "fuel", "euro_class", "area_code", "all_day", "time_from", "time_to",
             "season_from_mmdd", "season_to_mmdd")
        base = lambda rows, act: {tuple(r[k] for k in f) for r in rows if r["act_code"] == act and r["record_type"] == "ANNEX_RULE"}
        self.assertEqual(len(base(RULES, g.ACT)), 16)
        self.assertEqual(base(RULES, g.ACT), base(V1_RULES, "DGR_2634_2024"))
        self.assertEqual(base(RULES, g.ACT), base(V1_RULES, "DGR_6846_2026"))

    def test_euro5_calendar_equals_6846_recitals_and_2634_plus_one_year(self):
        own = {r["vehicle_category"]: (r["effective_date"], r["area_code"]) for r in RULES if r["euro_class"] == "5"}
        restated = {r["vehicle_category"]: (r["effective_date"], r["area_code"]) for r in V1_RULES
                    if r["record_type"] == "SCHEDULE_RESTATED_BY_LATER_ACT"}
        self.assertEqual(own, restated)
        old = {r["vehicle_category"]: r["effective_date"] for r in V1_RULES if r["act_code"] == "DGR_2634_2024" and r["euro_class"] == "5"}
        self.assertEqual({k: f"{int(v[:4]) + 1}{v[4:]}" for k, v in old.items()}, {k: v[0] for k, v in own.items()})

    def test_official_faq_of_july_2025_agrees_on_the_calendar(self):
        faq = n.flat("\f".join(n.pdf_pages("FAQ_2025")))
        self.assertIn("dal 1° ottobre 2026 per le autovetture, dal 1° ottobre 2027 per le categorie M2, N1 e N2 e dal "
                      "1° ottobre 2028 per tutte le altre categorie", faq)

    def test_lez006_exclusion_changes_come_from_6846(self):
        old, mid, new = (text(V1_CONDS, "DGR_2634_2024", "EXCLUSION"), text(CONDS, g.ACT, "EXCLUSION"),
                         text(V1_CONDS, "DGR_6846_2026", "EXCLUSION"))
        # 2634 -> 4843: typography only (bullet glyph, "gpl" -> "GPL").
        self.assertEqual(old.replace("▪", "•").replace("gas naturale o gpl", "gas naturale o GPL"), mid)
        self.assertIn("quattro tempi", mid)
        self.assertNotIn("solo se associato", mid)
        self.assertNotIn("quattro tempi", new)
        self.assertIn("solo se associato ad alimentazione a benzina", new)

    def test_other_conditions_unchanged_except_euro5_area(self):
        for kind in ("ALTERNATIVE_MOVE_IN", "DEROGATION", "SUSPENSION", "ENFORCEMENT"):
            self.assertEqual(text(CONDS, g.ACT, kind), text(V1_CONDS, "DGR_2634_2024", kind), kind)
            self.assertEqual(text(CONDS, g.ACT, kind), text(V1_CONDS, "DGR_6846_2026", kind), kind)
        area = text(CONDS, g.ACT, "APPLICATION_AREA")
        self.assertIn("Milano, Brescia, Monza e Bergamo", area)
        self.assertNotIn("Euro 5", text(V1_CONDS, "DGR_6846_2026", "APPLICATION_AREA"))


n.FILES["LETTER"] = "../../gap-recovery/raw/20261203T161508Z/02_rl_rlaoot1_2025_2662.pdf"
n.FILES["FAQ_2025"] = "../../gap-recovery/raw/20261203T161508Z/03_FAQ_aggiornamento_28_luglio_2025.pdf"

if __name__ == "__main__":
    report = "--report" in sys.argv
    sys.argv = [a for a in sys.argv if a != "--report"]
    result = unittest.main(exit=False, verbosity=2).result
    if report:
        (g.PROCESSED / "GR_S05_QA_REPORT.json").write_text(json.dumps({
            "dataset": "local-emission-zones gap recovery", "source_id": g.SOURCE_ID,
            "command": "python -B gap-recovery/test_gap_recovery.py --report",
            "tests_run": result.testsRun, "tests_failed": len(result.failures) + len(result.errors),
            "rows": {t: len(r) for t, r in DATA.items()}, "corrections_applied": 0}, indent=2) + "\n",
            encoding="utf-8", newline="\n")
    sys.exit(0 if result.wasSuccessful() else 1)
