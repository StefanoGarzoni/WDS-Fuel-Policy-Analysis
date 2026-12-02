"""S05/S09 regression tests (stdlib unittest). Run: python test_eu_co2_standards.py"""
import csv, re, subprocess, sys, unittest
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import normalize_eu_co2_standards as n  # noqa: E402

EVENTS, TARGETS, INVENTORY, FILES = n.build()
# Independent check source: EUR-Lex consolidated texts (latest before repeal for 443/2009 and 510/2011).
CONS = {"CELEX_32009R0443": "eu_02009R0443-20180517", "CELEX_32011R0510": "eu_02011R0510-20190708",
        "CELEX_32019R0631": "eu_02019R0631-20250709"}


def consolidated(act):
    """Consolidated text without the ►M1 / ▼B / ◄ amendment markers."""
    t = re.sub(r"[►▼◄][A-Z]?\d*", " ", n.text(CONS[act]))
    return re.sub(r"\s+", " ", t)


def article(act, start, stop):
    t = consolidated(act)
    i = t.find(start)
    j = t.find(stop, i)
    assert i >= 0 and j > i, (act, start)
    return t[i:j]


class Acquisition(unittest.TestCase):
    def test_raw_manifests_verify(self):
        r = subprocess.run([sys.executable, "-I", str(HERE / "acquire_eu_co2_standards.py"), "verify"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("amender list vs stored SPARQL result: IDENTICAL", r.stdout)

    def test_events_cover_base_acts_and_every_cellar_amender(self):
        self.assertEqual({e["event_code"][6:] for e in EVENTS}, set(n.BASE) | set(n.AMENDERS))
        self.assertEqual(len(EVENTS), 23)


class Rebuild(unittest.TestCase):
    def test_outputs_are_byte_identical(self):
        for path, content in FILES.items():
            self.assertEqual(path.read_bytes(), content.encode("utf-8"), path.name)

    def test_corrections_manifest_is_empty(self):
        self.assertEqual((HERE / "corrections.json").read_text(encoding="utf-8").strip(), "[]")


class Events(unittest.TestCase):
    def test_date_order_and_basis(self):
        for e in EVENTS:
            self.assertTrue(e["enacted_date"] <= e["gazette_publication_date"] <= e["effective_date"], e["event_code"])
            self.assertEqual(e["public_known_date"], e["gazette_publication_date"])
            self.assertEqual(e["announced_date"], "")  # proposal dates not acquired: never imputed

    def test_dates_match_cellar_metadata(self):
        meta = defaultdict(set)
        for r in n.sparql("dates") + n.sparql("oj"):
            meta[(r["celex"], r["k"])].add(r["v"])
        for e in EVENTS:
            c = e["event_code"][6:]
            self.assertEqual(meta[(c, "document")], {e["enacted_date"]}, c)
            self.assertIn(e["effective_date"], meta[(c, "entry_into_force")], c)
            if meta[(c, "oj_publication")]:
                self.assertEqual(meta[(c, "oj_publication")], {e["gazette_publication_date"]}, c)

    def test_known_dates_spot_checks(self):  # independent of the parser: as printed in the OJ titles/headers
        by = {e["event_code"]: e for e in EVENTS}
        self.assertEqual((by["CELEX_32019R0631"]["enacted_date"], by["CELEX_32019R0631"]["gazette_publication_date"]),
                         ("2019-04-17", "2019-04-25"))
        self.assertEqual(by["CELEX_32023R0851"]["effective_date"], "2023-05-15")
        self.assertEqual(by["CELEX_32025R1214"]["gazette_publication_date"], "2025-06-19")


class Targets(unittest.TestCase):
    def test_quotes_are_exact_cuts_and_values_printed(self):
        by = {e["event_code"]: e for e in EVENTS}
        for t in TARGETS:
            body = n.text("eu_" + t["event_code"][6:])
            self.assertIn(t["quote_original"], body[body.find(n.ENACT):], t["target_id"])
            self.assertIn(t["target_text"], t["quote_original"], t["target_id"])
            self.assertEqual(n.printed_number(t["target_text"]), t["target_value"], t["target_id"])
            self.assertEqual(t["source_snapshot_sha256"], by[t["event_code"]]["source_snapshot_sha256"])
            self.assertEqual(t["public_known_date"], by[t["event_code"]]["gazette_publication_date"])
            self.assertEqual(t["wording_valid_from"], by[t["event_code"]]["effective_date"])

    def test_wording_end_known_from_the_ending_act(self):
        by = {e["event_code"]: e for e in EVENTS}
        for t in TARGETS:
            if not t["wording_valid_to"]:
                self.assertEqual(t["wording_ended_known_date"], "", t["target_id"])
                continue
            enders = [e for e in EVENTS if e["gazette_publication_date"] == t["wording_ended_known_date"]
                      and (e["effective_date"] == (date.fromisoformat(t["wording_valid_to"]) + timedelta(1)).isoformat()
                           or (e["event_code"] == "CELEX_32019R0631" and t["wording_valid_to"] == "2019-12-31"))]
            self.assertEqual(len(enders), 1, t["target_id"])
            self.assertGreater(t["wording_ended_known_date"], by[t["event_code"]]["public_known_date"])

    def test_keys_unique(self):
        self.assertEqual(len({t["target_id"] for t in TARGETS}), len(TARGETS))
        nat = [(t["act_code"], t["provision"], t["vehicle_category"], t["metric_code"], t["period_code"], t["event_code"])
               for t in TARGETS]
        self.assertEqual(len(set(nat)), len(nat))

    def test_wording_versions_do_not_overlap(self):
        groups = defaultdict(list)
        for t in TARGETS:
            groups[(t["act_code"], t["provision"], t["vehicle_category"], t["metric_code"], t["period_code"])].append(t)
        for key, rows in groups.items():
            rows.sort(key=lambda r: r["wording_valid_from"])
            for a, b in zip(rows, rows[1:]):
                self.assertEqual(a["wording_valid_to"],
                                 (date.fromisoformat(b["wording_valid_from"]) - timedelta(1)).isoformat(), key)

    def test_event_only_acts_do_not_touch_normalized_provisions(self):
        """The 16 Commission acts never mention fleet-wide targets or the premium in their enacting terms."""
        with_rows = {t["event_code"] for t in TARGETS}
        others = [e for e in EVENTS if e["event_code"] not in with_rows]
        self.assertEqual(len(others), 16)
        for e in others:
            self.assertTrue(e["event_type"].startswith(("eu_delegated", "eu_commission")), e["event_code"])
            body = n.text("eu_" + e["event_code"][6:])
            enacting = body[body.find(n.ENACT):]
            for phrase in ("fleet-wide", "excess emissions premium", "zero- and low-emission vehicles' benchmark"):
                self.assertNotIn(phrase, enacting, (e["event_code"], phrase))

    def test_expected_scope(self):
        self.assertEqual(len(TARGETS), 27)
        got = {(t["event_code"][6:], t["vehicle_category"], t["metric_code"], t["period_code"]): t["target_value"] for t in TARGETS}
        expected = {  # headline values as published (OJ), checked by hand against the acts
            ("32009R0443", "M1", "FLEET_AVERAGE", "NONE"): "130", ("32014R0333", "M1", "FLEET_AVERAGE", "Y2020"): "95",
            ("32011R0510", "N1", "FLEET_AVERAGE", "NONE"): "175", ("32014R0253", "N1", "FLEET_AVERAGE", "Y2020"): "147",
            ("32019R0631", "M1", "REDUCTION_VS_2021_TARGET", "Y2030"): "37.5",
            ("32023R0851", "M1", "REDUCTION_VS_2021_TARGET", "Y2030"): "55",
            ("32023R0851", "N1", "REDUCTION_VS_2021_TARGET", "Y2030"): "50",
            ("32023R0851", "M1", "REDUCTION_VS_2021_TARGET", "Y2035"): "100",
            ("32019R0631", "M1", "EXCESS_EMISSIONS_PREMIUM", "NONE"): "95"}
        for k, v in expected.items():
            self.assertEqual(got[k], v, k)


class ConsolidatedCrossCheck(unittest.TestCase):
    """Wording still valid at the last consolidation must be in the consolidated text; replaced wording must not."""

    def test_current_wordings_in_consolidated_text(self):
        for t in TARGETS:
            if t["wording_valid_to"] not in ("", "2019-12-31"):
                continue
            cons = consolidated(t["act_code"])
            if t["event_code"] == "CELEX_32023R0851" and t["provision"] == "Art. 1(5)":
                art = article(t["act_code"], "5. From 1 January 2030", "5a.")
                self.assertIn(t["target_text"], art, t["target_id"])  # figure-replacing amendment: check the figure
            else:
                self.assertIn(t["quote_original"], cons, t["target_id"])

    def test_replaced_wordings_absent(self):
        art1 = article("CELEX_32019R0631", "Subject matter and objectives", "Article 2 Scope")
        for old in ("37,5 %", "31 %", "a benchmark equal to a 35 % share", "a 15 % share of the respective fleets"):
            self.assertNotIn(old, art1)
        a443 = article("CELEX_32009R0443", "Subject matter and objectives", "Article 2 Scope")
        self.assertNotIn("in accordance with Article 13(5).", a443)
        a510 = article("CELEX_32011R0510", "Subject matter and objectives", "Article 2 Scope")
        self.assertNotIn("subject to confirmation of its feasibility", a510)


if __name__ == "__main__":
    result = unittest.main(exit=False, verbosity=1).result
    sys.exit(0 if result.wasSuccessful() else 1)
