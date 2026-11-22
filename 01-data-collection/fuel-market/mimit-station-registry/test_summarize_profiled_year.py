"""Reproduce the 2019 verified paired-source summary from archived quarter QA."""
import json
import unittest
from summarize_profiled_year import summarize, REPORTS

class AnnualSummaryTest(unittest.TestCase):
    def test_saved_2019_summary_matches_replay(self):
        expected = json.loads((REPORTS / "2019_source_year_summary.json").read_text(encoding="utf-8"))
        self.assertEqual(expected, summarize(2019))

    def test_saved_2020_summary_matches_replay(self):
        expected = json.loads((REPORTS / "2020_source_year_summary.json").read_text(encoding="utf-8"))
        self.assertEqual(expected, summarize(2020))
        self.assertEqual(expected["price_usable_days"], 364)
        self.assertEqual(expected["price_days_without_usable_records"], ["2020-05-07", "2020-12-25"])
        self.assertEqual(expected["totals"]["price_rows"], 36175861)
        self.assertEqual(expected["totals"]["registry_rows"], 8608524)
        self.assertEqual(expected["totals"]["price_rows_without_same_day_registry"], 131154)
        self.assertEqual(len(expected["calendar_quarter_coverage"]), 4)

    def test_2019_original_source_integrity(self):
        s=summarize(2019)
        self.assertEqual(s["total_quarters_profiled"],4)
        self.assertEqual(s["totals"]["registry_daily_files"],365)
        self.assertEqual(s["totals"]["price_daily_files"],365)
        self.assertEqual(s["price_usable_days"],363)
        self.assertEqual(s["price_days_without_usable_records"],["2019-10-03","2019-10-04"])
        self.assertEqual(s["totals"]["price_rows"],34787377)
        self.assertEqual(s["totals"]["registry_rows"],8316189)
        self.assertEqual(s["totals"]["price_rows_without_same_day_registry"],29086)

if __name__=="__main__":
    unittest.main()
