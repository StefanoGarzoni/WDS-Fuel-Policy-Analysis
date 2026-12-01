"""S05/S06 regression: python -B -m unittest test_local_emission_zones (needs pdftotext)."""
import csv, hashlib, json, re, unittest
from collections import Counter
from pathlib import Path

import normalize_local_emission_zones as n

ROOT = Path(__file__).parent
DATA = n.build()
RULES = DATA["access_restrictions"]
ZONES = DATA["access_restriction_zone_municipalities"]
CONDITIONS = DATA["access_restriction_conditions"]


def by_act(act):
    return [r for r in RULES if r["act_code"] == act]


class Provenance(unittest.TestCase):
    def test_raw_files_match_manifests_and_none_is_unlisted(self):
        listed = n.manifest()
        for name, row in listed.items():
            data = (n.RAW / name).read_bytes()
            self.assertEqual((hashlib.sha256(data).hexdigest(), len(data)), (row["sha256"], int(row["bytes"])), name)
        on_disk = {p.relative_to(n.RAW).as_posix() for p in n.RAW.glob("*/*")}
        self.assertEqual(on_disk, set(listed))
        self.assertEqual(len(listed), 47)

    def test_enacted_dates_are_the_printed_session_dates(self):
        for act, key in (("DGR_3606_2020", "ACT_3606"), ("DGR_1008_2023", "ACT_1008"), ("DGR_2634_2024", "ACT_2634"),
                         ("DGR_4843_2025", "ACT_4843"), ("DGR_6846_2026", "ACT_6846")):
            enacted = {r["enacted_date"] for r in by_act(act)}
            self.assertEqual(len(enacted), 1)
            y, m, d = enacted.pop().split("-")
            self.assertRegex(n.flat(n.pdf_pages(key)[0]), rf"(?i)seduta del {d}/{m}/{y}")

    def test_stated_annex_starts_are_printed(self):
        n.require("ANNEX_3606", "a far data dall’11 gennaio 2021")
        n.require("ACT_1008", "a far data dal 1° aprile 2024")
        n.require("ANNEX_2634", "a far data dal 1° ottobre 2024")
        n.require("ACT_6846", "diventi applicabile dalla data di pubblicazione del presente provvedimento sul BURL")
        n.require("ACT_4843", "si applichi dalla data di pubblicazione del presente provvedimento sul BURL")


class Normalized(unittest.TestCase):
    def test_committed_outputs_are_a_deterministic_rebuild(self):
        for path, content in n.outputs(DATA).items():
            self.assertEqual(path.read_bytes(), content.encode("utf-8"), path.name)

    def test_counts_and_unique_keys(self):
        self.assertEqual(Counter(r["act_code"] for r in RULES), {"DGR_3606_2020": 12, "DGR_1008_2023": 16,
                         "DGR_2634_2024": 19, "DGR_4843_2025": 3, "DGR_6846_2026": 17})
        for rows, key in ((RULES, ("restriction_id",)),
                          (RULES, ("act_code", "record_type", "vehicle_category", "fuel", "euro_class", "area_code")),
                          (CONDITIONS, ("act_code", "condition_type")), (ZONES, ("zone_code", "list_position")),
                          (ZONES, ("province_code", "municipality_name_original"))):
            keys = [tuple(r[k] for k in key) for r in rows]
            self.assertEqual(len(keys), len(set(keys)), key)

    def test_unproven_dates_stay_empty(self):
        self.assertEqual({r["announced_date"] for r in RULES}, {""})
        for r in by_act("DGR_6846_2026"):
            if r["record_type"] == "ANNEX_RULE":
                self.assertEqual((r["effective_date"], r["effective_basis"]), ("", "BURL_PUBLICATION_DATE_NOT_ACQUIRED"))
        self.assertEqual({r["replacement_effective_date"] for r in by_act("DGR_2634_2024")}, {""})
        for r in by_act("DGR_4843_2025"):
            self.assertEqual((r["days_code"], r["all_day"], r["time_from"], r["season_from_mmdd"]), ("", "", "", ""))

    def test_each_annex_label_is_on_its_cited_page(self):
        for r in RULES:
            if r["record_type"] in ("ANNEX_RULE", "ANNEX_SCHEDULED_RULE"):
                key = n.ANNEXES[r["act_code"]][2]
                pages = n.pdf_pages(key)
                text = " ".join(n.flat(p) for p in pages[int(r["evidence_page"]) - 1:int(r["evidence_page"]) + 1])
                self.assertIn(r["euro_label_original"], text, r["restriction_id"])
        labels = {"M1": "categoria M1 (autovetture): dal 1° ottobre 2026", "M2_N1_N2": "dal 1° ottobre 2027",
                  "N3_M3": "N3 e M3): dal 1° ottobre 2028", "NOT_BROKEN_DOWN": "DELIBERA 1. di disporre"}
        for r in by_act("DGR_4843_2025") + [r for r in RULES if r["record_type"] == "POSTPONEMENT"]:
            page = n.flat(n.pdf_pages("ACT_6846")[int(r["evidence_page"]) - 1])
            self.assertIn(labels[r["vehicle_category"]], page, r["restriction_id"])

    def test_no_corrections(self):
        self.assertEqual(json.loads((ROOT / "corrections.json").read_text(encoding="utf-8"))["corrections"], [])


class CrossSource(unittest.TestCase):
    def test_both_copies_of_the_2634_annex_agree(self):
        self.assertEqual(n.annex_text("ANNEX_2634"), n.annex_text("ACT_2634"))

    def test_base_regime_identical_from_1008_to_6846(self):
        fields = ("vehicle_category", "fuel", "euro_class", "area_code", "all_day", "time_from", "time_to",
                  "season_from_mmdd", "season_to_mmdd")
        base = lambda act: {tuple(r[f] for f in fields) for r in by_act(act) if r["record_type"] == "ANNEX_RULE"}
        self.assertEqual(len(base("DGR_1008_2023")), 16)
        self.assertEqual(base("DGR_1008_2023"), base("DGR_2634_2024"))
        self.assertEqual(base("DGR_2634_2024"), base("DGR_6846_2026"))

    def test_euro5_dates_move_one_year_per_calendar_change(self):
        def dates(act):
            return {r["vehicle_category"]: r["effective_date"] for r in by_act(act) if r["euro_class"] == "5"}
        old, new = dates("DGR_2634_2024"), dates("DGR_4843_2025")
        self.assertEqual({k: f"{int(v[:4]) + 1}{v[4:]}" for k, v in old.items()}, new)
        self.assertEqual(dates("DGR_6846_2026"), {"NOT_BROKEN_DOWN": "2027-10-01"})

    def test_6846_annex_has_no_euro5_and_changed_exclusions(self):
        self.assertNotIn("Euro 5", n.annex_text("ACT_6846"))
        old = {c["condition_type"]: c["text_original"] for c in CONDITIONS if c["act_code"] == "DGR_2634_2024"}
        new = {c["condition_type"]: c["text_original"] for c in CONDITIONS if c["act_code"] == "DGR_6846_2026"}
        self.assertIn("quattro tempi", old["EXCLUSION"])
        self.assertNotIn("quattro tempi", new["EXCLUSION"])
        self.assertIn("solo se associato ad alimentazione a benzina", new["EXCLUSION"])
        self.assertNotIn("solo se associato", old["EXCLUSION"])

    def test_faq_of_november_2026_agrees_on_two_dates(self):
        n.require("FAQ", "A partire dal 1° aprile 2024")
        n.require("FAQ", "rinviate al 1° ottobre 2027")

    def test_condition_sections_lose_no_annex_text(self):
        for _, (_, _, key, _, _) in n.ANNEXES.items():
            text, parts = n.annex_text(key), n.sections(key)
            self.assertEqual(" ".join(parts.values()), text[text.index("A) Misure strutturali"):], key)


class Zones(unittest.TestCase):
    def test_list_numbering_and_membership(self):
        positions = {z: [int(r["list_position"]) for r in ZONES if r["zone_code"] == z] for z in ("FASCIA_1", "FASCIA_2")}
        self.assertEqual(positions["FASCIA_1"], list(range(1, 208)))
        # The published Fascia 2 list jumps from 279 to 281 (LEZ-012).
        self.assertEqual(positions["FASCIA_2"], [i for i in range(1, 355) if i != 280])
        names = {r["municipality_name_original"]: r["zone_code"] for r in ZONES}
        for city in ("Milano", "Brescia", "Monza", "Bergamo"):
            self.assertEqual(names[city], "FASCIA_1")
        for city in ("Varese", "Lecco", "Vigevano", "Abbiategrasso"):
            self.assertEqual(names[city], "FASCIA_2")
        self.assertTrue(all(len(name) < 120 and not re.search(r"\d", name) for name in names))


if __name__ == "__main__":
    unittest.main()
