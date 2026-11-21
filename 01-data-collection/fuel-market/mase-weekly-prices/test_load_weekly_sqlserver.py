"""Offline source/CSV/SQL-contract tests for canonical weekly price ingestion."""
import csv
import json
import tempfile
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

from load_weekly_sqlserver import (
    CSV_ALL, REPORT, RAW_FILE, SOURCE_ID, validated_rows, compare,
    SQL_DIR,
)
from reconcile_monthly import compare as reconcile_monthly, OUTPUT as MONTHLY_REPORT


class WeeklySqlContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.report = validated_rows()

    def test_full_source_and_study_counts(self):
        self.assertEqual(len(self.rows), 2206)
        self.assertEqual(self.report["source_row_count"], 1104)
        self.assertEqual(self.report["study_window"]["actual_rows"], 726)
        self.assertEqual(self.report["study_window"]["missing_weeks"],
                         ["2019-12-16", "2019-12-23"])
        self.assertEqual(len(self.report["duplicate_effective_week_reports"]), 1)

    def test_source_lineage_and_null_tax_columns(self):
        self.assertEqual({r[0] for r in self.rows}, {SOURCE_ID})
        self.assertEqual({r[4] for r in self.rows}, {"week"})
        self.assertEqual({r[2] for r in self.rows}, {"IT"})
        self.assertEqual(len({(r[3], r[5]) for r in self.rows}), 2206)
        self.assertTrue(all(r[10:13] == (None, None, None) for r in self.rows))

    def test_sunday_exception_and_source_report_date(self):
        rows = [r for r in self.rows if r[3] == date(2022, 12, 26)]
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(r[13] == date(2023, 1, 1) for r in rows))

    def test_no_imputed_2019_weeks(self):
        observed = {r[3].isoformat() for r in self.rows}
        self.assertNotIn("2019-12-16", observed)
        self.assertNotIn("2019-12-23", observed)

    def test_database_comparator(self):
        r = self.rows[0]
        self.assertTrue(compare(r, r))
        modified = (*r[:9], Decimal("1.00000"), *r[10:])
        self.assertFalse(compare(modified, r))
        wrong_sha = (r[0], "f" * 64, *r[2:])
        self.assertFalse(compare(wrong_sha, r))

    def test_tampered_raw_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            raw = Path(d) / "fake.json"
            raw.write_bytes(b"[]")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                validated_rows(raw, CSV_ALL, REPORT)

    def test_tampered_csv_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "fake.csv"
            with CSV_ALL.open(encoding="utf-8", newline="") as f:
                reader = csv.DictReader(f)
                rows = list(reader)
            rows[0]["retail_price_eur_l"] = "2.99999"
            with path.open("w", encoding="utf-8", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=reader.fieldnames)
                writer.writeheader()
                writer.writerows(rows)
            with self.assertRaisesRegex(ValueError, "original-source transformation"):
                validated_rows(RAW_FILE, path, REPORT)

    def test_monthly_cross_source_reconciliation(self):
        report = reconcile_monthly()
        self.assertEqual(report["monthly_pairs"], 168)
        self.assertEqual(report["comparable_pairs"], 166)
        self.assertEqual(report["within_tolerance_pairs"], 162)
        months = {(r["month"], r["fuel_type"])
                  for r in report["methodological_differences"]}
        self.assertEqual(months, {("2023-01-01", "petrol"), ("2023-01-01", "diesel"),
                                  ("2025-12-01", "petrol"), ("2025-12-01", "diesel")})

    def test_reconciliation_report_is_reproducible(self):
        expected = reconcile_monthly()
        persisted = json.loads(MONTHLY_REPORT.read_text(encoding="utf-8"))
        self.assertEqual(expected, persisted)

    def test_sql_extension_is_non_destructive(self):
        migration = (SQL_DIR / "005_weekly_source_report_date.sql").read_text(encoding="utf-8")
        self.assertIn("ALTER TABLE wds.fuel_prices ADD source_report_date", migration)
        view = (SQL_DIR / "006_weekly_view.sql").read_text(encoding="utf-8")
        self.assertIn("WHERE p.frequency = 'week'", view)


if __name__ == "__main__":
    unittest.main()
