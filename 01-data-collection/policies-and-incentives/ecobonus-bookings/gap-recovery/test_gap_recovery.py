"""Gap recovery S05/S06 checks. `--report` writes processed/GR_S05_QA_REPORT.json.

Read-only use of ev-incentives processed CSVs for cross-source checks; nothing there is changed.
"""
import csv
import hashlib
import json
import sys
import unittest
from decimal import Decimal as D
from pathlib import Path

import build_gap_recovery as b

with open(b.CSV_PATH, encoding="utf-8", newline="") as f:
    ROWS = list(csv.DictReader(f))
EVI = b.DATASET.parent / "ev-incentives" / "processed"
WORDS = {"metà": D("0.5"), "un quarto": D("0.25")}
# v1 certified artifacts must stay byte-identical (CERTIFICATION.md, version fingerprints)
V1 = {"processed/ecobonus_bookings_observations.csv": "b89ff82bc9e186d0cd2f683197b3e52de978332b57d3259c78100ed2d5134f3f",
      "raw/SNAPSHOT_MANIFEST.csv": "08b39be09b3738fd348f67ee575037fe74c73c6550bd925fdb99defacf03e57f",
      "normalize_ecobonus_bookings.py": "75c71eba44281a0b611ae79f578585fc11b7a1d5c3c11b6d6413e94952e24f0a",
      "test_ecobonus_bookings.py": "00e64df9c6e4718623f9c6915970d2d8036166b6c26776deaa436d7c6dafc013",
      "load_ecobonus_bookings_sqlserver.sql": "eea45700e138396a1c4422d1e034c8595e7bab301db08c7a785f2a47af4bbe1a",
      "validate_ecobonus_bookings_s08.sql": "152d1712cf21b79d4a36e41cbd3013d01cb5841e1711f6a2e1f2235f1a28d11c",
      "run_sql_validation.sh": "e4d29daf46930f412879a9722e6a7eaf999280eab02625b4244c5a5b80b4d32d",
      "../../database/schema/052_incentive_utilization.sql": "56b641347bb5c2d8443d80f7e0e1b22d5b7eeed329247d44dfb702a78cc3ff3c"}


def v(page, scope, segment, measure):
    sha = b.snapshots()[page]["sha256"]
    hit = [D(r["value"]) for r in ROWS if (r["source_snapshot_sha256"], r["scope"], r["segment"], r["measure_code"])
           == (sha, scope, segment, measure)]
    assert len(hit) == 1, (page, scope, segment, measure)
    return hit[0]


def p1_tables():
    """Residual tables printed in the portal FAQ (archived P1 page), label -> Decimal, per table title."""
    lines = [x.strip() for x in b.page_text(b.DATASET / b.snapshots()["P1"]["raw_file_path"]).splitlines() if x.strip()]
    out = {}
    for title in ("Residuo 2022", "Residuo 2023"):
        i = lines.index(title) + 3  # skip the "Fondo" / "Stanziamento" header
        table = {}
        while lines[i] != "Totale":
            table[lines[i]] = D(lines[i + 1].replace(".", "").replace(",", "."))
            i += 2
        out[title] = (table, D(lines[i + 1].replace(".", "").replace(",", ".")))
    return out


def evi(name):
    with open(EVI / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


class Checks(unittest.TestCase):
    def test_v1_unchanged(self):
        for rel, sha in V1.items():
            self.assertEqual(hashlib.sha256((b.DATASET / rel).read_bytes()).hexdigest(), sha, rel)

    def test_deterministic_rebuild_and_raw_hashes(self):
        rows = b.build()  # re-hashes every raw file of the manifest
        self.assertEqual(b.CSV_PATH.read_bytes(), b.csv_text(rows).encode())
        self.assertEqual(b.SQL_PATH.read_bytes(), b.sql_text(rows).encode())

    def test_fragments_and_printed_values_in_archived_pages(self):
        text = {k: " ".join(b.page_text(b.DATASET / m["raw_file_path"]).split()) for k, m in b.snapshots().items()
                if k in ("R1", "R2")}
        for row, spec in zip(ROWS, b.ROWS):
            page, printed = spec[0], spec[7]
            self.assertIn(row["source_text"], text[page], row["observation_id"])
            self.assertIn(printed, row["source_text"], row["observation_id"])
            token = printed.split()[0].rstrip("%")
            value = WORDS.get(printed, None)
            if value is None:
                value = D(token.replace(".", "").replace(",", "."))
            self.assertEqual(value, D(row["value"]), row["observation_id"])
            qual = {"QUASI": "quasi ", "OLTRE": "oltre ", "CIRCA": "circa "}.get(row["value_qualifier"])
            if qual:  # the approximation word precedes the printed figure in the source
                self.assertRegex(row["source_text"], rf"{qual}(l’|il )?{token}", row["observation_id"])

    def test_keys_and_domains(self):
        self.assertEqual(len(ROWS), 34)
        key = [tuple(r[c] for c in ("source_id", "source_snapshot_sha256", "program_code", "scope", "segment",
                                    "measure_code")) for r in ROWS]
        self.assertEqual(len(set(key)), len(ROWS))
        self.assertEqual(len({r["observation_id"] for r in ROWS}), len(ROWS))
        for r in ROWS:
            self.assertIn(r["unit"], ("bookings", "EUR", "EUR million", "percent", "fraction"))
            self.assertGreaterEqual(D(r["value"]), 0)
            self.assertEqual(r["reference_date"] == "", r["reference_date_basis"] == "NOT_STATED")
            if r["unit"] == "percent":
                self.assertLessEqual(D(r["value"]), 100)

    def test_r1_internal_arithmetic(self):
        rf = lambda seg, m: v("R1", "RETROFIT", seg, m)
        self.assertEqual(rf("prenotazioni attive: impianti a GPL", "active_bookings")
                         + rf("prenotazioni attive: impianti a metano", "active_bookings"),
                         rf("prenotazioni attive", "active_bookings"))
        self.assertEqual(rf("prenotazioni attive: impianti a GPL", "active_booked_value")
                         + rf("prenotazioni attive: impianti a metano", "active_booked_value"),
                         rf("prenotazioni attive", "active_booked_value"))
        el = lambda seg: v("R1", "M1_ELECTRIC_0_20", seg, "share_of_bookings")
        self.assertEqual(el("prenotazioni effettuate da persone fisiche") + el("prenotazioni fatte da persone giuridiche"), 100)
        self.assertLessEqual(v("R1", "TAXI_NCC", "prenotazioni di vetture elettriche", "bookings"),
                             v("R1", "TAXI_NCC", "prenotazioni di vetture", "bookings"))

    def test_retrofit_amounts_match_ev_incentives_grants(self):
        terms = {t["term_id"]: D(t["amount_eur"]) for t in evi("ev_incentives_grant_terms.csv")
                 if t["measure_code"] == "DPCM_20240520" and t["vehicle_category"] == "M1 retrofit"}
        self.assertEqual(terms, {"T089": 400, "T090": 800})
        rf = lambda seg, m: v("R1", "RETROFIT", seg, m)
        self.assertEqual(rf("prenotazioni attive: impianti a GPL", "active_bookings") * terms["T089"],
                         rf("prenotazioni attive: impianti a GPL", "active_booked_value"))
        self.assertEqual(rf("prenotazioni attive: impianti a metano", "active_bookings") * terms["T090"],
                         rf("prenotazioni attive: impianti a metano", "active_booked_value"))

    def test_r1_r2_consistent_bounds(self):
        # R2 "oltre 25.000" electric bookings is compatible with R1's exact 25.273 one month earlier
        self.assertGreater(v("R1", "M1_ELECTRIC_0_20", "prenotazioni", "bookings"),
                           v("R2", "M1_ELECTRIC_0_20", "prenotazioni", "bookings"))
        # R1 "oltre 200" and R2 "quasi 230" milioni: compatible bounds on the exhausted electric allocation;
        # plausibility only: DPCM art. 6(4)(a) 180 M (ev-incentives F045) + P1 "Residuo M1 2023 [0-20]".
        f045 = next(D(f["amount_eur"]) for f in evi("ev_incentives_funding.csv") if f["funding_id"] == "F045")
        res = p1_tables()["Residuo 2023"][0]["Residuo M1 2023 [0-20]"]
        self.assertTrue(D(200e6) < f045 + res < D(230e6))

    def test_p1_tables_against_dpcm_shares(self):
        """P1 restates DPCM 20 May 2024 art. 6 lines (not loaded: EBB-010). 2022 matches F035/F036 exactly."""
        t = p1_tables()
        (t22, tot22), (t23, tot23) = t["Residuo 2022"], t["Residuo 2023"]
        self.assertEqual(sum(t22.values()), tot22)
        self.assertEqual(sum(t23.values()), tot23)
        fund = {f["funding_id"]: f for f in evi("ev_incentives_funding.csv")}
        share = lambda fid: (D(fund[fid]["base_amount_eur"]) * D(fund[fid]["share_percent"]) / 100).quantize(D("0.01"))
        self.assertEqual(D(fund["F035"]["base_amount_eur"]), tot22)
        self.assertEqual(share("F035"), t22["Residuo M1 2022 [61-135]"])
        self.assertEqual(share("F036"), t22["Residuo L Elettrico 2022"])
        # 2023: base 312,264,475.31; P1 splits taxi/NCC and BEV/FCEV reserves out of the DPCM lines
        self.assertEqual(share("F037"), t23["Residuo M1 2023 [0-20]"] + t23["Residuo M1 2023 [0-20] riserva taxi/NCC"])
        self.assertEqual(share("F038"), t23["Residuo M1 2023 [21-60]"] + t23["Residuo M1 2023 [21-60] riserva taxi/NCC"])
        self.assertEqual(share("F039"), t23["Residuo M1 2023 [61-135]"] + t23["Residuo M1 2023 [61-135] riserva taxi/NCC"])
        self.assertEqual(share("F041"), t23["Residuo N1/N2 2023"] + t23["Residuo N1/N2 2023 riserva BEV/FCEV"])
        self.assertEqual(share("F042"), t23["Residuo M1 2023 - usato"])
        self.assertEqual(share("F044"), t23["Residuo M1 2023 - Retrofit GPL"] + t23["Residuo M1 2023 - Retrofit Metano"])
        # EBB-010: 0.01 EUR difference on the L line, and the art. 6(2)(g) line (F043) is not in P1
        self.assertEqual(share("F040") - t23["Residuo L Elettrico 2023"], D("0.01"))
        self.assertEqual(D(fund["F043"]["base_amount_eur"]) - tot23, share("F043"))  # gap = line (g) exactly

    def test_no_corrections(self):
        self.assertEqual(json.loads((b.DATASET / "corrections.json").read_text()), [])


if __name__ == "__main__":
    report = "--report" in sys.argv
    if report:
        sys.argv.remove("--report")
    result = unittest.main(exit=False, verbosity=2).result
    if report:
        (b.HERE / "processed" / "GR_S05_QA_REPORT.json").write_text(json.dumps({
            "tests_run": result.testsRun, "failures": len(result.failures), "errors": len(result.errors),
            "rows": len(ROWS), "passed": result.wasSuccessful()}, indent=1) + "\n", encoding="utf-8", newline="\n")
    sys.exit(not result.wasSuccessful())
