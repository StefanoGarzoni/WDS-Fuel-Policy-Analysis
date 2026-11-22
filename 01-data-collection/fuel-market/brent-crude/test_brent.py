"""Synthetic original FRED/EIA daily Brent source regression tests (no network)."""
import csv
import io
import json
import tempfile
import unittest
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from prepare_brent import analyze, process, FIELDS, SOURCE_ID, SERIES_ID
from load_brent_sqlserver import facts_equal, row_key

NOW = date(2026, 11, 22)


def fixture(*, duplicate=False, bad=False, wrong_header=False):
    stream = io.StringIO(newline="")
    w = csv.writer(stream, lineterminator="\n")
    w.writerow(["observation_date", "OTHER_SERIES" if wrong_header else SERIES_ID])
    day = date(1987, 5, 20)
    while day <= date(2026, 11, 20):
        if day.weekday() < 5:
            original = "71.25"
            if day == date(2021, 1, 4):
                original = "."
            if bad and day == date(2020, 2, 3):
                original = "-1"
            w.writerow([day.isoformat(), original])
            if duplicate and day == date(2019, 4, 2):
                w.writerow([day.isoformat(), original])
        day += timedelta(days=1)
    return stream.getvalue().encode("utf-8")


class BrentSourceTests(unittest.TestCase):
    def test_complete_available_history_without_imputation(self):
        values, report = analyze(fixture(), today=NOW)
        self.assertGreater(len(values), 9900)
        self.assertEqual(values[0][2], "1987-05-20")
        self.assertEqual(values[-1][2], "2026-11-20")
        self.assertEqual(report["explicit_missing_value_rows"], 1)
        self.assertEqual(report["explicit_missing_dates"], ["2021-01-04"])
        self.assertEqual(report["valid_quotes"] + report["explicit_missing_value_rows"],
                         report["original_csv_rows"])
        self.assertEqual(report["requested_lower_bound"], "1970-01-01")
        self.assertEqual(values[0][0], SOURCE_ID)
        self.assertEqual(Decimal(values[0][-1]), Decimal("71.25000"))

    def test_duplicate_and_invalid_values_fail_closed(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            analyze(fixture(duplicate=True), today=NOW)
        with self.assertRaisesRegex(ValueError, "Invalid Brent"):
            analyze(fixture(bad=True), today=NOW)
        with self.assertRaisesRegex(ValueError, "Incorrect Brent"):
            analyze(fixture(wrong_header=True), today=NOW)

    def test_exact_replay_and_db_comparison(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            file = root / "source.csv"
            file.write_bytes(fixture())
            a = process(file, root / "out1", today=NOW)
            b = process(file, root / "out2", today=NOW)
            self.assertEqual(a, b)
            self.assertEqual((root / "out1" / "brent_usd_barrel_daily_all.csv").read_bytes(),
                             (root / "out2" / "brent_usd_barrel_daily_all.csv").read_bytes())
            self.assertEqual(json.loads((root / "out1" / "validation_report.json").read_text()),a)
            with (root / "out1" / "brent_usd_barrel_daily_all.csv").open(newline="") as f:
                self.assertEqual(next(csv.reader(f)), list(FIELDS))
        r = (SOURCE_ID, "a"*64, date(1987,5,20), "BRENT_EUROPE",
             "USD", "USD/BBL", "71.25", Decimal("71.25000"))
        self.assertEqual(row_key(r),(SOURCE_ID,date(1987,5,20),"BRENT_EUROPE","USD","USD/BBL"))
        self.assertTrue(facts_equal(r, r))
        self.assertFalse(facts_equal((*r[:-1],"72.00"),r))


if __name__ == "__main__":
    unittest.main()
