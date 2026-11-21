"""Standard-library tests for source → canonical SQL contract (no database required)."""
from __future__ import annotations

import csv
import json
import tempfile
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

from load_canonical_sqlserver import (
    COLUMNS, CSV_FILE, REPORT, SOURCE, SOURCE_ID, DB_DIR,
    same_facts, validated_rows,
)


class CanonicalSqlContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records, cls.report = validated_rows()

    def test_real_source_sha_and_counts(self):
        self.assertEqual(len(self.records), 740)
        self.assertEqual(self.report["study_window"]["actual_rows"], 168)
        self.assertEqual(len({(r[3], r[5]) for r in self.records}), 740)
        self.assertEqual({r[0] for r in self.records}, {SOURCE_ID})
        self.assertEqual({r[4] for r in self.records}, {"month"})
        self.assertEqual({r[6] for r in self.records}, {"source_defined"})

    def test_corrected_january_2002(self):
        record = next(r for r in self.records if r[3] == date(2002, 1, 1) and r[5] == "petrol")
        self.assertEqual(record[10], Decimal("0.28516"))
        self.assertEqual(record[9], Decimal("0.99239"))

    def test_all_study_months(self):
        keys = {(r[3].year, r[3].month, r[5]) for r in self.records
                if 2019 <= r[3].year <= 2025}
        expected = {(y, m, fuel) for y in range(2019, 2026)
                    for m in range(1, 13) for fuel in ("petrol", "diesel")}
        self.assertEqual(keys, expected)

    def mutate_csv(self, mutate):
        with tempfile.TemporaryDirectory() as d:
            target = Path(d) / "prices.csv"
            with CSV_FILE.open("r", encoding="utf-8", newline="") as f:
                rows = list(csv.DictReader(f))
            mutate(rows)
            with target.open("w", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(f, fieldnames=COLUMNS)
                w.writeheader()
                w.writerows(rows)
            return validated_rows(target, REPORT, SOURCE)

    def test_duplicate_rejected(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            self.mutate_csv(lambda rows: rows.append(dict(rows[0])))

    def test_wrong_source_id_rejected(self):
        with self.assertRaisesRegex(ValueError, "source identity"):
            self.mutate_csv(lambda rows: rows[0].update(source_id="UNKNOWN"))

    def test_price_component_mismatch_rejected(self):
        with self.assertRaisesRegex(ValueError, "decomposition mismatch"):
            self.mutate_csv(lambda rows: rows[0].update(retail_price_eur_l="99.00000"))

    def test_missing_month_rejected(self):
        with self.assertRaisesRegex(ValueError, "CSV count"):
            self.mutate_csv(lambda rows: rows.pop())

    def test_raw_fingerprint_mismatch_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            fake = Path(d) / "source.json"
            fake.write_text("[]", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "SHA-256 differs"):
                validated_rows(CSV_FILE, REPORT, fake)

    def test_windows_line_endings_mismatch_detected(self):
        with tempfile.TemporaryDirectory() as d:
            fake = Path(d) / "source.json"
            fake.write_bytes(SOURCE.read_bytes().replace(b"\\n", b"\\r\\n"))
            with self.assertRaisesRegex(ValueError, "line-ending conversion"):
                validated_rows(CSV_FILE, REPORT, fake)

    def test_database_same_facts_comparator(self):
        row = self.records[0]
        existing = (row[1], row[8], *row[9:])
        self.assertTrue(same_facts(existing, row))
        self.assertFalse(same_facts((row[1], row[8], Decimal("1.00"), *row[10:]), row))
        self.assertFalse(same_facts(("0" * 64, row[8], *row[9:]), row))

    def test_namespace_not_legacy_dbo(self):
        ddl = (DB_DIR / "schema" / "002_fuel_prices.sql").read_text(encoding="utf-8")
        self.assertIn("CREATE TABLE wds.fuel_prices", ddl)
        self.assertNotIn("CREATE TABLE dbo.fuel_prices", ddl)
        self.assertIn("FK_wds_fuel_prices_snapshot", ddl)


if __name__ == "__main__":
    unittest.main()
