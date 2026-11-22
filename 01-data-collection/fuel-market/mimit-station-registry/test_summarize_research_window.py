"""2019–2025 original-archive summary regression against checked-in annual QA."""
import unittest
from summarize_research_window import research_summary


class MIMITStudyPeriod(unittest.TestCase):
    def test_exact_source_reconciliation(self):
        result=research_summary()
        t=result["totals"]
        self.assertEqual(result["quarter_pairs_profiled"],28)
        self.assertEqual(result["original_archives_profiled"],56)
        self.assertEqual(result["archived_out_of_scope_quarter_pairs_not_profiled"],19)
        self.assertEqual(t["calendar_days"],2557)
        self.assertEqual(t["usable_price_days"],2548)
        self.assertEqual(t["raw_price_csv_rows"],239893687)
        self.assertEqual(t["parseable_price_rows"],239893681)
        self.assertEqual(t["same_day_price_registry_matches"],239187127)
        self.assertEqual(t["unmatched_price_rows"],706554)
        self.assertEqual(t["raw_registry_csv_rows"],58441161)
        self.assertEqual(t["parseable_registry_rows"],58428233)
        self.assertEqual(t["malformed_registry_csv_rows"],12928)
        self.assertEqual(t["malformed_price_csv_rows"],4)
        self.assertEqual(t["invalid_price_station_id_rows"],2)
        self.assertEqual(len(result["price_days_without_usable_source"]),9)

if __name__=="__main__":
    unittest.main()
