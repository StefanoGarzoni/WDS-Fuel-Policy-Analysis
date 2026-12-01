"""S05/S06 checks. `--report` writes processed/S05_QA_REPORT.json."""
import csv
import json
import re
import sys
import unittest
from collections import Counter
from datetime import date, timedelta

import normalize_environmental_regulations as n


def read(name):
    with (n.OUT / name).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


EVENTS = read("environmental_regulation_events.csv")
ROWS = read("environmental_regulation_obligations.csv")
INVENTORY = read("act_inventory.csv")
EV = {e["event_code"]: e for e in EVENTS}
KEY = ("act_code", "provision", "obligation_type", "scope_code", "emission_class", "period_code")


def rows(act, **match):
    return [r for r in ROWS if r["act_code"] == act and all(r[k] == v for k, v in match.items())]


def at(act, day, **match):
    """Application date of the wording of an Italian obligation in force on `day`."""
    found = [r for r in rows(act, **match)
             if r["wording_valid_from"] <= day <= (r["wording_valid_to"] or "9999-12-31")]
    assert len(found) == 1, (act, day, match, len(found))
    return found[0]["application_date"]


def version_start(stem):
    return n.dmy(re.search(r"Testo in vigore dal: (\d{1,2}-\d{1,2}-\d{4})", n.text(stem))[1])


class Checks(unittest.TestCase):
    def test_raw_hashes_and_deterministic_rebuild(self):
        self.assertEqual(len(n.load_manifests()), len(n.FILES))  # re-hashes every manifest file
        for path, content in n.build()[3].items():
            self.assertEqual(path.read_bytes(), content.encode("utf-8"), path.name)

    def test_every_raw_file_is_in_a_manifest(self):
        on_disk = {p.relative_to(n.RAW).as_posix() for p in n.RAW.glob("*/*")}
        self.assertEqual(on_disk, {r["snapshot_file"] for r in n.FILES.values()})

    def test_keys_and_references(self):
        self.assertEqual(len(EVENTS), len(EV))
        self.assertEqual(len(ROWS), len({r["obligation_id"] for r in ROWS}))
        self.assertEqual(len(ROWS), len({tuple(r[k] for k in KEY + ("event_code",)) for r in ROWS}))
        for r in ROWS:
            self.assertIn(r["act_code"], EV)
            self.assertEqual(EV[r["event_code"]]["source_snapshot_sha256"], r["event_snapshot_sha256"])

    def test_quotes_and_dates_are_in_the_cited_snapshot(self):
        by_sha = {r["sha256"]: s for s, r in n.FILES.items()}
        for r in ROWS:
            self.assertIn(r["quote_original"], n.text(by_sha[r["source_snapshot_sha256"]]))
            if r["obligation_type"] != "PUBLIC_PROCUREMENT_MIN_SHARE":
                self.assertIn(r["application_date"], n.it_dates(r["quote_original"]), r["obligation_id"])
            if r["min_share_pct"]:
                self.assertIn(r["min_share_pct"].replace(".", ",") + " %", r["quote_original"])

    def test_event_dates(self):
        for e in EVENTS:
            self.assertGreaterEqual(e["gazette_publication_date"], e["enacted_date"], e["event_code"])
            self.assertEqual(e["public_known_date"], e["gazette_publication_date"])
            self.assertEqual(e["announced_date"], "")
            self.assertEqual(bool(e["effective_date"]), bool(e["effective_evidence_sha256"]))
        before_publication = {e["event_code"] for e in EVENTS
                              if e["effective_date"] and e["effective_date"] < e["gazette_publication_date"]}
        # old directives take effect on notification, which can precede publication (ENV-004)
        self.assertEqual(before_publication, {"CELEX_31988L0077", "CELEX_31991L0441", "CELEX_31991L0542"})

    def test_entry_into_force_matches_the_text_rule(self):
        """Independent of the Cellar metadata: n-th day after publication, as the act states."""
        days = {"ventesimo": 20, "terzo": 3}
        checked = {}
        for code, e in EV.items():
            if not code.startswith("CELEX_") or not e["effective_date"]:
                continue
            found = re.search(r"entra in vigore il (ventesimo|terzo) giorno successivo", n.text("eu_" + code[6:]))
            if found:
                expected = date.fromisoformat(e["gazette_publication_date"]) + timedelta(days[found[1]])
                checked[code] = expected.isoformat()
                self.assertEqual(e["effective_date"], expected.isoformat(), code)
        self.assertGreaterEqual(len(checked), 7)

    def test_repeals_against_cellar_metadata(self):
        end = {}
        for celex, key, value in n.sparql("dates"):
            if key == "end_of_validity":
                end.setdefault(celex, set()).add(value)
        mismatch = set()
        for r in ROWS:
            if r["act_repeal_date"] and r["act_code"].startswith("CELEX_"):
                last_day = (date.fromisoformat(r["act_repeal_date"]) - timedelta(1)).isoformat()
                if last_day not in end[r["act_code"][6:]]:
                    mismatch.add(r["act_code"])
        # ENV-003: recorded disagreement, the repealing act's text is used
        self.assertEqual(mismatch, {"CELEX_31991L0542", "CELEX_31999L0096"})
        annex = n.text("eu_32005L0055")
        part_a = annex[annex.rfind("PARTE A Direttive abrogate"):annex.rfind("PARTE B Termini")]
        for number in ("88/77/CEE", "91/542/CEE", "1999/96/CE"):
            self.assertIn(number, part_a)

    def test_every_version_of_bus_bans_is_represented(self):
        for v in range(2, 8):
            stem = f"it_DL_121_2021_art4_s0_v{v}"
            sentence = re.search(r"3-bis\. In tutto il territorio.*?Con uno o più decreti", n.text(stem))[0]
            found = dict(re.findall(r"(Euro [123]) (?:\(\()?a decorrere dal ([^,()]+?\d{4})", sentence))
            for klass in ("Euro 1", "Euro 2", "Euro 3"):
                written = n.it_dates(found.get(klass, found.get("Euro 3")))[0]  # undated Euro 2 shares Euro 3's date
                self.assertEqual(at("IT_DL_121_2021", version_start(stem), emission_class=klass), written, (v, klass))
        self.assertNotIn("3-bis. In tutto", n.text("it_DL_121_2021_art4_s0_v1"))

    def test_every_version_of_euro5_limits_is_represented(self):
        for v in range(1, 6):
            stem = f"it_DL_121_2023_art1_s0_v{v}"
            body, day = n.text(stem), version_start(stem)
            option = re.search(r"esclusivamente a far data dal (?:\(\()?([^.()]+\d{4})", body)[1]
            plan = re.search(r"[Aa] decorrere (?:\(\()?dal ([^,()]+?\d{4})(?:\)\))? ?, la limitazione", body)[1]
            for kind, written in (("REGIONAL_SEASONAL_LIMIT_PERMITTED", option), ("REGIONAL_PLAN_LIMIT_REQUIRED", plan)):
                self.assertEqual(at("IT_DL_121_2023", day, obligation_type=kind), n.it_dates(written)[0], (v, kind))

    def test_euro0_versions(self):
        for v in (1, 44, 45, 92):
            body = n.text(f"it_L_190_2014_art1_s3_v{v}")
            sentence = re.search(r"232\. A decorrere dal .*? 233\.", body)[0]
            self.assertEqual(n.it_dates(sentence)[0], "2019-01-01")
            self.assertEqual("isole minori" in sentence, v >= 45)

    def test_amending_acts_recorded_by_normattiva(self):
        """Acts that the cumulative amendment notes tie to the extracted commi."""
        def setters(stem, comma):
            body = n.text(stem)
            entries = re.split(r"(?<=\s)(?=\d{1,3} \d\d/\d\d/\d{4} (?:Il|La) )", body)
            out = set()
            for entry in entries:
                if re.search(r"(?:modifica|introduzione)[^;]*?(?<![\w-])%s(?![\w-])" % comma, entry):
                    head = re.match(r"(?:\d+ )?\d\d/\d\d/\d{4} (?:Il|La) (DECRETO-LEGGE|LEGGE) .*?, n\. (\d+)", entry)
                    if head:
                        out.add(head[1] + " " + head[2])
            return out
        self.assertEqual(setters("it_DL_121_2021_art4_s0_v1_updates", "3-bis"),
                         {"LEGGE 156", "DECRETO-LEGGE 198", "DECRETO-LEGGE 132", "DECRETO-LEGGE 215"})
        self.assertEqual(setters("it_L_190_2014_art1_s3_v1_updates", "comma 232"), {"DECRETO-LEGGE 124"})

    def test_decree_law_is_not_also_read_as_a_law(self):
        for ghost in ("IT_L_124_2019", "IT_L_132_2023", "IT_L_215_2023", "IT_L_73_2025"):
            self.assertNotIn(ghost, EV)

    def test_procurement_periods_and_table_columns(self):
        body = n.text("eu_32019L1161")
        self.assertIn("aggiudicati tra il 2 agosto 2021 e il 31 dicembre 2025", body)
        self.assertIn("Autocarri (categoria del veicolo N 2 e N 3 ) Autobus (categoria del veicolo M 3 )", body)
        shares = {(r["scope_code"], r["period_code"]): r["min_share_pct"]
                  for r in rows("CELEX_32019L1161")}
        self.assertEqual(shares, {("CLEAN_LIGHT", "P1"): "38.5", ("CLEAN_LIGHT", "P2"): "38.5",
                                  ("CLEAN_TRUCKS_N2_N3", "P1"): "10", ("CLEAN_TRUCKS_N2_N3", "P2"): "15",
                                  ("CLEAN_BUSES_M3", "P1"): "45", ("CLEAN_BUSES_M3", "P2"): "65"})

    def test_italian_targets_are_not_invented(self):
        for r in rows("IT_DLGS_187_2021"):
            self.assertEqual(r["min_share_pct"], "")
        for i in range(3):
            self.assertIn("formato grafico", n.text(f"it_DL_187_2021_annex{i}"))

    def test_2026_amendments_only_touch_annex_tables(self):
        for celex, annex, table in (("32026R1214", "III", 4), ("32026R1216", "IV", 2)):
            body = n.text("eu_" + celex)
            operative = body[body.find("HA ADOTTATO"):body.find("Fatto a ")]
            self.assertIn(f"Articolo 1 L’allegato {annex} del regolamento (UE) 2024/1257 è modificato", operative)
            self.assertEqual(re.findall(r"Articolo (\d)", operative), ["1", "2"])
        self.assertIn(f"tabella {table}", n.text("eu_32026R1216"))

    def test_decree_law_167_conversion(self):
        self.assertIn("convertito dalla L. 19 novembre 2026, n. 210", n.text("it_DL_167_2026_act"))
        self.assertIn("È convertito in legge il decreto-legge 28 settembre 2026, n. 167 ,", n.text("it_L_210_2026_art1_s0_v1"))
        self.assertNotIn("con modificazioni", n.text("it_L_210_2026_art1_s0_v1"))

    def test_wording_intervals_and_publication(self):
        retroactive = set()
        for r in ROWS:
            if r["jurisdiction"] == "IT":
                self.assertLessEqual(r["public_known_date"], r["wording_valid_from"], r["obligation_id"])
            else:
                self.assertEqual(r["wording_valid_from"], "")
                if r["public_known_date"] > r["application_date"]:
                    retroactive.add((r["act_code"], r["provision"]))
        # ENV-005: the 2005 recast was published after one application date it restates
        self.assertEqual(retroactive, {("CELEX_32005L0055", "art. 2(5)")})

    def test_inventory_covers_every_event_and_cellar_relation(self):
        listed = {r["act_code"] for r in INVENTORY}
        self.assertEqual(len(listed), len(INVENTORY))
        self.assertTrue(set(EV) <= listed)
        self.assertTrue({"CELEX_" + other for _, _, other in n.sparql("relations")} <= listed)
        for r in INVENTORY:
            self.assertTrue(r["reason"] or r["status"] in ("OBLIGATIONS_EXTRACTED", "SETS_EXTRACTED_WORDING"), r)
        self.assertEqual(sum(int(r["obligation_rows"]) for r in INVENTORY), len(ROWS))

    def test_quote_wording_supports_the_obligation_type(self):
        verbs = {"NEW_TYPE_APPROVAL_REFUSAL": r"rifiut|negano|negare|non possono più (?:rilasciare|concedere)",
                 "NEW_VEHICLE_REGISTRATION_SALE_BAN": r"vieta|viet[ae]r|negano l'immatricolazione|rifiutare l'immatricolazione",
                 "NEW_VEHICLE_FIRST_REGISTRATION_BAN": r"vietano la prima messa in circolazione",
                 "CIRCULATION_BAN": r"vietata la circolazione",
                 "REGIONAL_SEASONAL_LIMIT_PERMITTED": r"possono disporre la limitazione",
                 "REGIONAL_PLAN_LIMIT_REQUIRED": r"è inserita nei"}
        for r in ROWS:
            # sub-indents and later paragraph items inherit the verb from their paragraph lead
            if r["obligation_type"] in verbs and not r["provision"].endswith(("second indent", "(7)(b)")):
                self.assertRegex(r["quote_original"], verbs[r["obligation_type"]], r["provision"] + " " + r["act_code"])

    def test_cross_act_consistency(self):
        def dates(act, provisions):
            return sorted((r["obligation_type"], r["emission_class"], r["application_date"])
                          for r in rows(act) if r["emission_class"] in ("row B1", "row B2"))
        self.assertEqual(dates("CELEX_31999L0096", None), dates("CELEX_32005L0055", None))
        periods = lambda act: {(r["period_code"], r["application_end_date"]) for r in rows(act) if r["period_code"] != "ALL"}
        self.assertEqual(periods("IT_DLGS_187_2021"), periods("CELEX_32019L1161"))

    def test_a_wrong_anchor_fails_loudly(self):
        with self.assertRaises(ValueError):
            n.cut("eu_32007R0715", "A decorrere dal 30 febbraio", ".")

    def test_no_corrections(self):
        self.assertEqual(json.loads((n.HERE / "corrections.json").read_text(encoding="utf-8"))["corrections"], [])


if __name__ == "__main__":
    report = "--report" in sys.argv
    if report:
        sys.argv.remove("--report")
    result = unittest.main(exit=False, verbosity=2).result
    if report:
        summary = {"tests_run": result.testsRun, "failures": len(result.failures), "errors": len(result.errors),
                   "snapshots": len(n.FILES), "events": len(EVENTS), "obligations": len(ROWS),
                   "obligations_by_jurisdiction": dict(sorted(Counter(r["jurisdiction"] for r in ROWS).items())),
                   "obligations_by_type": dict(sorted(Counter(r["obligation_type"] for r in ROWS).items())),
                   "inventory_by_status": dict(sorted(Counter(r["status"] for r in INVENTORY).items())),
                   "source_corrections": 0}
        (n.OUT / "S05_QA_REPORT.json").write_bytes((json.dumps(summary, indent=2) + "\n").encode())
    sys.exit(not result.wasSuccessful())
