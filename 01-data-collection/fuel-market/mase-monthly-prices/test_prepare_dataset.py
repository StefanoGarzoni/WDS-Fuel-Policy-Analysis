"""Standard-library smoke tests for MASE normalization; run with unittest."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from prepare_dataset import analyze, converted, Decimal, DEFAULT_SOURCE


def sample(year: int, month: int, code: int, price: str = "1500.00") -> dict:
    return {
        "ANNO": year, "CODICE_MESE": month, "NOME_MESE": "Gennaio",
        "CODICE_PRODOTTO": code, "NOME_PRODOTTO": {1: "Benzina", 2: "Gasolio auto"}[code],
        "PREZZO": price, "NETTO": "500", "IVA": "300", "ACCISA": "700",
    }


class PrepareDatasetTest(unittest.TestCase):
    def call(self, rows: list[dict]):
        with tempfile.TemporaryDirectory() as temp:
            file = Path(temp) / "input.json"
            file.write_text(json.dumps(rows), encoding="utf-8")
            return analyze(file, 2025, 2025)

    def test_conversion(self):
        self.assertEqual(converted(Decimal("1490.13")), "1.49013")

    def test_full_study_year(self):
        rows = [sample(2025, m, c) for m in range(1, 13) for c in (1, 2)]
        rows.append({**sample(2025, 13, 1), "NOME_MESE": "Anno"})
        all_rows, study, report = self.call(rows)
        self.assertEqual(len(all_rows), 24)
        self.assertEqual(len(study), 24)
        self.assertEqual(report["excluded_from_export"]["annual_or_quarterly_summaries"], 1)
        self.assertEqual(report["study_window"]["missing_months"], [])

    def test_duplicate_is_rejected(self):
        rows = [sample(2025, m, c) for m in range(1, 13) for c in (1, 2)]
        with self.assertRaisesRegex(ValueError, "duplicate source key"):
            self.call(rows + [rows[0]])

    def test_missing_month_is_rejected(self):
        rows = [sample(2025, m, c) for m in range(1, 13) for c in (1, 2)]
        with self.assertRaisesRegex(ValueError, "missing months"):
            self.call(rows[:-1])

    def test_real_historical_source_and_verified_override(self):
        all_rows, study, report = analyze(DEFAULT_SOURCE, 2019, 2025)
        self.assertEqual(len(all_rows), 740)
        self.assertEqual(len(study), 168)
        self.assertEqual(len(report["whole_source_arithmetic_anomalies"]), 4)
        self.assertEqual(len(report["applied_verified_corrections"]), 1)
        self.assertEqual(len(report["unresolved_source_discrepancies"]), 3)
        corrected = next(
            r for r in all_rows
            if r["date"] == "2002-01-01" and r["fuel_type"] == "petrol"
        )
        self.assertEqual(corrected["net_price_eur_l"], "0.28516")

    def test_price_mismatch_is_rejected_in_study_window(self):
        rows = [sample(2025, m, c) for m in range(1, 13) for c in (1, 2)]
        rows[0] = {**rows[0], "PREZZO": "1501.00"}
        with self.assertRaisesRegex(ValueError, "decomposition anomalies"):
            self.call(rows)


if __name__ == "__main__":
    unittest.main()
