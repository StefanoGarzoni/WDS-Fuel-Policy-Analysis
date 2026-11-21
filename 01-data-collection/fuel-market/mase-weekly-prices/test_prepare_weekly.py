"""Synthetic validation checks for MASE weekly source; no networking required."""
import json
import unittest
from datetime import date, timedelta
from prepare_weekly import analyze, to_date, to_price


def example(first="2019-01-07", weeks=52, overrides=None):
    start = date.fromisoformat(first)
    data = [{"DATA_RILEVAZIONE": (start+timedelta(days=7*i)).isoformat(),
             "BENZINA": "1490.13", "GASOLIO_AUTO": 1434.73} for i in range(weeks)]
    if overrides:
        data[0].update(overrides)
    return json.dumps(data).encode("utf-8")


class WeeklyDatasetTest(unittest.TestCase):
    def test_price(self):
        self.assertEqual(to_price("1490.13", "a"), "1.49013")

    def test_report_week_is_previous_week(self):
        data, study, rep = analyze(example(), study_start=2018, study_end=2019,
                                   strict_study=False)
        self.assertEqual(data[0]["date"], "2018-12-31")
        self.assertEqual(data[0]["report_date"], "2019-01-07")
        self.assertEqual(data[0]["frequency"], "week")
        self.assertEqual(data[0]["net_price_eur_l"], "")
        self.assertEqual(rep["normalized_rows"], 104)

    def test_reject_duplicate_report(self):
        rows = json.loads(example(weeks=2))
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            analyze(json.dumps(rows+[rows[0]]).encode(), study_start=2019,
                    study_end=2019, strict_study=False)

    def test_source_sunday_week_end_exception(self):
        rows = [{"DATA_RILEVAZIONE": "2023-01-01", "BENZINA": 1644.0, "GASOLIO_AUTO": 1710.0}]
        parsed, _, report = analyze(json.dumps(rows).encode(), study_start=2022,
                                    study_end=2023, strict_study=False)
        self.assertEqual(parsed[0]["date"], "2022-12-26")
        self.assertEqual(parsed[0]["report_date"], "2023-01-01")
        self.assertEqual(report["nonstandard_report_dates"], ["2023-01-01"])

    def test_shifted_reporting_day_keeps_original_reference_week(self):
        result, _, report = analyze(example(first="2019-01-08", weeks=2),
                                    study_start=2018, study_end=2019, strict_study=False)
        self.assertEqual(result[0]["date"], "2018-12-31")
        self.assertEqual(result[0]["report_date"], "2019-01-08")
        self.assertEqual(report["report_weekdays"]["Tuesday"], 2)

    def test_duplicate_equal_week_deduplicated_with_evidence(self):
        rows = json.loads(example(first="2019-01-07", weeks=2))
        rows[1]["DATA_RILEVAZIONE"] = "2019-01-08"
        prices, _, report = analyze(json.dumps(rows).encode(), study_start=2019,
                                    study_end=2019, strict_study=False)
        self.assertEqual(len(prices), 2)
        self.assertEqual(len(report["duplicate_effective_week_reports"]), 1)

    def test_conflicting_week_duplicate_rejected(self):
        rows = json.loads(example(first="2019-01-07", weeks=2))
        rows[1].update(DATA_RILEVAZIONE="2019-01-08", BENZINA=1600)
        with self.assertRaisesRegex(ValueError, "Conflicting duplicate"):
            analyze(json.dumps(rows).encode(), study_start=2019,
                    study_end=2019, strict_study=False)

    def test_reject_nan_and_negative(self):
        for value in ("NaN", -300, None, 20000):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    analyze(example(weeks=2, overrides={"BENZINA": value}),
                            study_start=2019, study_end=2019, strict_study=False)

    def test_reject_missing_study_weeks(self):
        rows = json.loads(example(first="2005-01-03", weeks=1140))
        rows = [r for r in rows if r["DATA_RILEVAZIONE"] != "2022-04-04"]
        with self.assertRaisesRegex(ValueError, "Missing"):
            analyze(json.dumps(rows).encode(), study_start=2019,
                    study_end=2025, strict_study=True)

    def test_date_parsing(self):
        self.assertEqual(to_date("07/01/2019"), date(2019, 1, 7))


if __name__ == "__main__":
    unittest.main()
