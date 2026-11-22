"""Reproduce the 2019 verified paired-source summary from archived quarter QA."""
import unittest
from summarize_profiled_year import summarize

class AnnualSummaryTest(unittest.TestCase):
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
