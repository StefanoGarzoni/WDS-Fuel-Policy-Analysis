"""S05/S06 checks. `--report` writes processed/S05_QA_REPORT.json."""
import csv
import json
import sys
import unittest
from collections import Counter
from pathlib import Path

import normalize_ecobonus_bookings as n

with open(n.CSV_PATH, encoding="utf-8", newline="") as f:
    ROWS = list(csv.DictReader(f))


def val(scope="VEHICLES", level="country", dimension="total", status="all", label=None, geo=None):
    return [int(r["value_count"]) for r in ROWS
            if (r["report_scope"], r["geography_level"], r["dimension"], r["booking_status"])
            == (scope, level, dimension, status)
            and label in (None, r["entity_label"]) and geo in (None, r["geography_name"])]


class Checks(unittest.TestCase):
    def test_deterministic_rebuild_and_raw_hashes(self):
        rows = n.build()  # re-hashes every raw file
        self.assertEqual(n.CSV_PATH.read_bytes(), n.csv_text(rows).encode())
        self.assertEqual(n.SQL_PATH.read_bytes(), n.sql_text(rows).encode())

    def test_row_counts_and_natural_key(self):
        self.assertEqual(len(ROWS), 79)
        self.assertEqual(sorted(Counter(r["source_snapshot_sha256"] for r in ROWS).values()), [3, 5, 11, 60])
        key = [tuple(r[c] for c in ("source_id", "source_snapshot_sha256", "program_code", "report_scope",
                                    "geography_level", "geography_name", "dimension", "entity_label",
                                    "booking_status", "measure_code")) for r in ROWS]
        self.assertEqual(len(set(key)), 79)
        self.assertTrue(all(int(r["value_count"]) >= 0 for r in ROWS))

    def test_headline(self):
        total, = val()
        self.assertEqual(val(status="active")[0] + val(status="completed")[0], total)
        for r in ROWS:
            if r["published_share_pct"]:
                self.assertEqual(f"{100 * int(r['value_count']) / total:.1f}", r["published_share_pct"])

    def test_categories_tie_to_headline(self):
        groups = {r["entity_label"]: int(r["value_count"]) for r in ROWS if r["dimension"] == "vehicle_group"}
        self.assertEqual(sum(groups.values()), val()[0])
        sub = {r["entity_label"]: int(r["value_count"]) for r in ROWS if r["dimension"] == "vehicle_subcategory"}
        for letter, group in (("L", "MOTOCICLI E CICLOMOTORI"), ("N", "VEICOLI COMMERCIALI")):
            self.assertEqual(sum(v for k, v in sub.items() if k[0] == letter), groups[group])

    def test_regions_tie_by_row_and_column(self):
        regions = {r["geography_name"] for r in ROWS if r["geography_level"] == "region"}
        self.assertEqual(len(regions), 20)
        for g in regions:
            parts = [val(level="region", status=s, geo=g)[0] for s in ("active", "completed", "all")]
            self.assertEqual(parts[0] + parts[1], parts[2], g)
        for s in ("active", "completed", "all"):
            self.assertEqual(sum(val(level="region", status=s)), val(status=s)[0], s)

    def test_retrofit(self):
        total, = val("RETROFIT")
        self.assertEqual(val("RETROFIT", status="active")[0] + val("RETROFIT", status="completed")[0], total)
        self.assertEqual(sum(val("RETROFIT", dimension="fuel")), total)

    def test_dates_and_flags(self):
        for r in ROWS:
            if r["report_scope"] == "RETROFIT":
                self.assertEqual((r["funding_year"], r["report_as_of"]), ("", ""))
            else:
                self.assertEqual((r["funding_year"], r["report_as_of"]), ("2026", n.AS_OF))
            self.assertTrue(r["retrieved_at_utc"].startswith("2026-12-01 16:2"))

    def test_no_corrections(self):
        self.assertEqual(json.loads((n.ROOT / "corrections.json").read_text()), [])


if __name__ == "__main__":
    report = "--report" in sys.argv
    if report:
        sys.argv.remove("--report")
    result = unittest.main(exit=False, verbosity=2).result
    if report:
        (Path(__file__).parent / "processed" / "S05_QA_REPORT.json").write_text(json.dumps({
            "tests_run": result.testsRun, "failures": len(result.failures), "errors": len(result.errors),
            "rows": len(ROWS), "passed": result.wasSuccessful()}, indent=1) + "\n", encoding="utf-8", newline="\n")
    sys.exit(not result.wasSuccessful())
