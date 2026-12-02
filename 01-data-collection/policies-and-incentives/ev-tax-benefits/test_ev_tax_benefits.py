"""S05 regression tests for ev-tax-benefits. Run: python -I test_ev_tax_benefits.py -v."""
import csv
import hashlib
import json
import re
import sys
import unittest
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import normalize_ev_tax_benefits as n  # noqa: E402

BENEFITS, EVENTS = n.build()
BY_CODE = {r["benefit_code"]: r for r in BENEFITS}


def squash(value):
    return re.sub(r"\s+", "", value)


def manifest(stamp):
    return list(csv.DictReader((n.RAW / f"SNAPSHOT_MANIFEST_{stamp}.csv").read_text(encoding="utf-8").splitlines()))


class Snapshots(unittest.TestCase):
    def test_manifest_hashes_and_files(self):
        self.assertEqual(sorted(p.name for p in n.RAW.iterdir() if p.is_dir()), sorted(n.SNAPSHOTS))
        for stamp, expected in ((n.SNAPSHOT, 32), (n.SNAPSHOT_R2, 32)):
            ok = [r for r in manifest(stamp) if r["status"] == "ok"]
            self.assertEqual(len(ok), expected, stamp)
            for r in ok:
                self.assertEqual(hashlib.sha256((n.RAW / r["snapshot_file"]).read_bytes()).hexdigest(), r["sha256"])
                self.assertRegex(r["retrieved_at_utc"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
            on_disk = {p.name for p in (n.RAW / stamp).iterdir()}
            self.assertEqual(on_disk, {r["snapshot_file"].split("/")[1] for r in ok})

    def test_access_blocks_documented_not_bypassed(self):
        for stamp in n.SNAPSHOTS:
            rows = manifest(stamp)
            blocked = {r["source_url"].split("/")[2] for r in rows if r["status"].startswith("blocked")}
            self.assertEqual(blocked, {"www.legifrance.gouv.fr", "normelombardia.consiglio.regione.lombardia.it",
                                       "www.recht.bund.de"})
            self.assertFalse([r for r in rows if r["status"].startswith("failed")])


class Outputs(unittest.TestCase):
    def test_outputs_are_reproducible(self):
        self.assertEqual((HERE / "processed/policy_benefits.csv").read_text(encoding="utf-8"),
                         n.csv_text(BENEFITS, n.BENEFIT_FIELDS))
        self.assertEqual((HERE / "processed/policy_events.csv").read_text(encoding="utf-8"),
                         n.csv_text(EVENTS, n.EVENT_FIELDS))
        self.assertEqual((HERE / "load_ev_tax_benefits_sqlserver.sql").read_text(encoding="utf-8"),
                         n.sql_text(BENEFITS, EVENTS))

    def test_row_counts_and_keys(self):
        self.assertEqual(len(BENEFITS), 22)
        self.assertEqual(len(EVENTS), 12)
        self.assertEqual(len(BY_CODE), 22)
        natural = Counter((r["jurisdiction_code"], r["act_code"], r["provision"], r["text_version_label"], r["powertrain"])
                          for r in BENEFITS)
        self.assertEqual(max(natural.values()), 1)
        self.assertEqual(len({r["event_code"] for r in EVENTS}), 12)
        self.assertEqual(Counter(r["country_code"] for r in BENEFITS), {"IT": 18, "DE": 2, "ES": 2})
        self.assertEqual(Counter(r["jurisdiction_code"] for r in BENEFITS if r["jurisdiction_level"] == "REGIONAL"),
                         {"IT-21": 6, "IT-23": 2, "IT-TN": 1})

    def test_every_text_is_an_exact_cut_of_its_snapshot(self):
        stem_of = {v["sha256"]: k for k, v in n.MANIFEST.items()}
        for r in BENEFITS:
            stem = stem_of[r["source_snapshot_sha256"]]
            body = n.text(stem) if stem != "de_kraftstg_xml" else n.kraftstg()[1]
            if stem == "es_rdl2_2004_a95":
                body = re.sub(r"\s+", " ", n.html.unescape(re.sub(r"<[^>]+>", " ", n.raw_bytes(stem).decode("utf-8"))))
            for part in r["text_original"].split(" [...] "):
                self.assertIn(part.rstrip(), body, r["benefit_code"])
            if "END_FROM" in r["quality_flag"]:  # known only once the snapshot giving the end date was retrieved
                self.assertGreater(r["retrieved_at_utc"] + "Z", n.MANIFEST[stem]["retrieved_at_utc"])
            else:
                self.assertEqual(r["retrieved_at_utc"] + "Z", n.MANIFEST[stem]["retrieved_at_utc"])

    def test_no_correction_applied(self):
        self.assertEqual(json.loads((HERE / "corrections.json").read_text(encoding="utf-8"))["corrections"], [])


class Values(unittest.TestCase):
    def test_typed_values_are_stated_in_the_text(self):
        for r in BENEFITS:
            t = r["text_original"]
            if r["payable_share"] == "0":
                self.assertTrue(any(w in t for w in ("esent", "esenzione", "befreit", "gelten entsprechend")),
                                r["benefit_code"])
            if r["payable_share"] == "0.25":
                self.assertIn("ridotto ad un quarto", t)
            if r["max_reduction_pct"]:
                self.assertIn(f"hasta el {r['max_reduction_pct']} por ciento", t)
            if r["duration_years"] == "5":
                self.assertTrue("cinque anni" in t or "esenzione quinquennale" in t, r["benefit_code"])
            if r["duration_years"] == "3":
                self.assertIn("per ulteriori tre anni", t)
        de1, de4 = BY_CODE["DE_KRAFTSTG_3D_ABS1_CURRENT"], BY_CODE["DE_KRAFTSTG_3D_ABS4_CURRENT"]
        self.assertIn("vom 18. Mai 2011 bis 31. Dezember 2030 für zehn Jahre", de1["text_original"])
        self.assertIn("längstens jedoch bis zum 31. Dezember 2035", de1["text_original"])
        self.assertIn("vom 18. Mai 2016 bis zum 31. Dezember 2030", de4["text_original"])
        self.assertEqual((de4["duration_years"], de4["benefit_end_cap"]), ("", ""))  # not restated in Abs. 4

    def test_ambiguous_or_unknown_values_stay_empty(self):
        for code in ("IT21_LR31_2015_A3C3_LETG", "IT21_LR23_2003_A5C2_LETG_CURRENT",
                     "IT21_LR23_2003_A5C2_LETG_ARIANNA_V9", "IT21_LR23_2003_A5C2_LETG_ARIANNA_V13"):
            self.assertEqual(BY_CODE[code]["duration_years"], "")
            self.assertIn("DISC_EVT_001", BY_CODE[code]["quality_flag"])
        for r in BENEFITS:
            if r["validity_basis"] == "CONSOLIDATED_CURRENT_AT_RETRIEVAL":
                self.assertEqual((r["valid_from"], r["valid_to"]), ("", ""))

    def test_version_intervals_are_contiguous(self):
        chains = defaultdict(list)
        for r in BENEFITS:
            if r["validity_basis"] == "NORMATTIVA_VERSION_INTERVAL":
                chains[r["act_code"]].append(r)
        self.assertEqual({k: len(v) for k, v in chains.items()}, {"DPR_39_1953": 3, "L_449_1997": 6})
        for rows in chains.values():
            rows.sort(key=lambda r: r["valid_from"])
            for a, b in zip(rows, rows[1:]):
                self.assertEqual(date.fromisoformat(a["valid_to"]) + timedelta(days=1), date.fromisoformat(b["valid_from"]))
            self.assertEqual(rows[-1]["valid_to"], "")
        self.assertEqual(BY_CODE["IT_DPR39_1953_A20_V1"]["valid_from"], "1953-02-25")  # pre-1970 text retained

    def test_regional_chains_are_contiguous(self):
        # Piemonte: gazette row + Arianna wordings, one exemption text per day from 2004-05-18 to today.
        pie = sorted((r for r in BENEFITS if r["jurisdiction_code"] == "IT-21" and r["valid_from"]),
                     key=lambda r: r["valid_from"])
        vda = sorted((r for r in BENEFITS if r["jurisdiction_code"] == "IT-23"), key=lambda r: r["valid_from"])
        for rows, first in ((pie, "2004-05-18"), (vda, "2019-10-23")):
            self.assertEqual(rows[0]["valid_from"], first)
            for a, b in zip(rows, rows[1:]):
                self.assertEqual(date.fromisoformat(a["valid_to"]) + timedelta(days=1), date.fromisoformat(b["valid_from"]))
            self.assertEqual(rows[-1]["valid_to"], "")
        self.assertEqual(len(pie), 5)

    def test_arianna_timeline_is_contiguous_and_matches_the_gazette(self):
        timeline = n.arianna_timeline()
        self.assertEqual(len(timeline), 20)
        for (_, _, end), (_, start, _) in zip(timeline, timeline[1:]):
            self.assertEqual(date.fromisoformat(end) + timedelta(days=1), date.fromisoformat(start))
        # The 2016 wording starts on the date l.r. 31/2015 art. 7 states and equals the gazette text.
        v8 = [g for g in n.arianna_groups() if g[0] == "V8"][0]
        self.assertEqual(v8[2], "2016-04-01")
        norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())  # noqa: E731
        self.assertIn(norm(v8[5]), norm(BY_CODE["IT21_LR31_2015_A3C3_LETG"]["text_original"]))
        # 2003-10-10 to 2004-05-17: letter g names no electric vehicle, so no regional EV row exists.
        self.assertNotIn("elettric", n.arianna_groups()[0][5])

    def test_letter_g_is_cut_at_the_next_letter(self):
        # regression: v1 stopped at the reference "alla lettera g bis)" inside letter g itself
        for code in ("IT21_LR23_2003_A5C2_LETG_CURRENT", "IT21_LR23_2003_A5C2_LETG_ARIANNA_V9"):
            self.assertIn("di cui alla lettera g bis); i veicoli", BY_CODE[code]["text_original"])
            self.assertTrue(BY_CODE[code]["text_original"].endswith(";"))

    def test_l449_wording_unchanged_across_versions(self):
        letters = {squash(BY_CODE[f"IT_L449_1997_A17_C5B_V{v}"]["text_original"]) for v in range(1, 7)}
        self.assertEqual(len(letters), 1)

    def test_cross_provision_consistency(self):
        # L. 449/1997 c.5 b refers to the five-year exemption of art. 20 DPR 39/1953 in force since 1998.
        ref = BY_CODE["IT_L449_1997_A17_C5B_V1"]["text_original"]
        self.assertIn("quinquennio di esenzione previsto dall'articolo 20", ref)
        in_force = [r for r in BENEFITS if r["act_code"] == "DPR_39_1953" and r["valid_from"] <= "1998-01-01"
                    and (r["valid_to"] == "" or r["valid_to"] >= "1998-01-01")]
        self.assertEqual([r["duration_years"] for r in in_force], ["5"])


class Events(unittest.TestCase):
    def test_dates_are_ordered_and_evidenced(self):
        for e in EVENTS:
            dates = [e[k] for k in ("enacted_date", "gazette_publication_date", "effective_date") if e[k]]
            self.assertEqual(dates, sorted(dates), e["event_code"])
            self.assertEqual(bool(e["effective_date"]), bool(e["effective_evidence_sha256"]))
            self.assertEqual(e["announced_date"], "")  # no announcement source acquired

    def test_amending_acts_match_the_versions_they_introduce(self):
        starts = {BY_CODE[f"IT_DPR39_1953_A20_V{v}"]["valid_from"] for v in (2, 3)}
        self.assertEqual({e["effective_date"] for e in EVENTS if e["event_type"] == "it_amending_act"}, starts)
        by_code = {e["event_code"]: e for e in EVENTS}
        for event, row in (("IT21_LR_9_2004", "IT21_LR23_2003_A5C2_LETG_ARIANNA_V1"),
                           ("IT21_LR_18_2017", "IT21_LR23_2003_A5C2_LETG_ARIANNA_V9"),
                           ("IT21_LR_33_2023", "IT21_LR23_2003_A5C2_LETG_ARIANNA_V13"),
                           ("IT21_LR_31_2015", "IT21_LR31_2015_A3C3_LETG"),
                           ("IT23_LR_16_2019", "IT23_LR16_2019_A12_C1"), ("IT23_LR_28_2023", "IT23_LR28_2023_A9_C7")):
            self.assertEqual(by_code[event]["effective_date"], BY_CODE[row]["valid_from"], event)
        # l.r. 28/2023 repeals l.r. 16/2019 art. 12 on its own entry into force
        self.assertEqual(date.fromisoformat(by_code["IT23_LR_28_2023"]["effective_date"]) - timedelta(days=1),
                         date.fromisoformat(BY_CODE["IT23_LR16_2019_A12_C1"]["valid_to"]))

    def test_spanish_enactment_date_from_boe_metadata(self):  # DISC-EVT-004 resolved
        es = [e for e in EVENTS if e["event_code"] == "ES_RDL_2_2004"][0]
        self.assertEqual((es["enacted_date"], es["gazette_publication_date"], es["effective_date"]),
                         ("2004-03-05", "2004-03-09", "2004-03-10"))
        self.assertEqual(es["source_snapshot_sha256"], n.MANIFEST["es_rdl2_2004_metadatos"]["sha256"])


if __name__ == "__main__":
    unittest.main()
