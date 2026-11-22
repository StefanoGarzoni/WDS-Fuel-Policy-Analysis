"""Offline synthetic EIA RBRTE legacy workbook source regression tests."""
import csv
import io
import json
import tempfile
import unittest
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

from prepare_brent import analyze, process, FIELDS, SOURCE_ID
from load_brent_sqlserver import facts_equal, row_key

NOW = date(2026, 11, 22)
TITLE = "Europe Brent Spot Price FOB (Dollars per Barrel)"


def fixture(*, duplicate=False, bad=False, wrong_header=False):
    import xlwt
    book = xlwt.Workbook()
    content = book.add_sheet("Contents")
    content.write(2, 1, TITLE)
    content.write(6, 1, "Data 1")
    sheet = book.add_sheet("Data 1")
    sheet.write(0, 1, "Data 1: " + TITLE)
    sheet.write(1, 0, "Sourcekey")
    sheet.write(1, 1, "WRONG" if wrong_header else "RBRTE")
    sheet.write(2, 0, "Date")
    sheet.write(2, 1, TITLE)
    cell_style = xlwt.easyxf(num_format_str="YYYY-MM-DD")
    day = date(1987, 5, 20)
    rownum = 3
    while day <= date(2026, 11, 20):
        if day.weekday() < 5:
            sheet.write(rownum, 0, datetime.combine(day, datetime.min.time()), cell_style)
            if day != date(2021, 1, 4):
                sheet.write(rownum, 1, -1 if bad and day == date(2020, 2, 3) else 71.25)
            rownum += 1
        day += timedelta(days=1)
    if duplicate:
        sheet.write(rownum, 0, datetime(2019, 4, 2), cell_style)
        sheet.write(rownum, 1, 71.25)
    with io.BytesIO() as output:
        book.save(output)
        return output.getvalue()


class BrentSourceTests(unittest.TestCase):
    def test_complete_provider_history_and_missing_source_cell(self):
        values, qa = analyze(fixture(), today=NOW)
        self.assertGreater(len(values), 9000)
        self.assertEqual(values[0][2], "1987-05-20")
        self.assertEqual(values[-1][2], "2026-11-20")
        self.assertEqual(qa["explicit_missing_value_rows"], 1)
        self.assertEqual(qa["explicit_missing_dates"], ["2021-01-04"])
        self.assertEqual(qa["valid_quotes"] + qa["explicit_missing_value_rows"],
                         qa["original_data_sheet_rows"])
        self.assertEqual(qa["requested_lower_bound"], "1970-01-01")
        self.assertEqual(values[0][0], SOURCE_ID)
        self.assertEqual(Decimal(values[0][-1]), Decimal("71.25000"))

    def test_fail_closed_duplicate_bad_price_wrong_series(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            analyze(fixture(duplicate=True), today=NOW)
        with self.assertRaisesRegex(ValueError, "Invalid EIA Brent"):
            analyze(fixture(bad=True), today=NOW)
        with self.assertRaisesRegex(ValueError, "RBRTE series"):
            analyze(fixture(wrong_header=True), today=NOW)

    def test_deterministic_xls_to_csv_and_row_equality(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            raw = root / "source.xls"
            raw.write_bytes(fixture())
            first = process(raw, root / "out1", today=NOW)
            second = process(raw, root / "out2", today=NOW)
            self.assertEqual(first, second)
            self.assertEqual((root / "out1" / "brent_usd_barrel_daily_all.csv").read_bytes(),
                             (root / "out2" / "brent_usd_barrel_daily_all.csv").read_bytes())
            self.assertEqual(json.loads((root / "out1" / "validation_report.json").read_text()),first)
            with (root / "out1" / "brent_usd_barrel_daily_all.csv").open(newline="") as stream:
                self.assertEqual(next(csv.reader(stream)), list(FIELDS))
        row = (SOURCE_ID, "a"*64, date(1987,5,20), "BRENT_EUROPE",
               "USD", "USD/BBL", "71.25", Decimal("71.25000"))
        self.assertEqual(row_key(row), (SOURCE_ID,date(1987,5,20),"BRENT_EUROPE","USD","USD/BBL"))
        self.assertTrue(facts_equal(row,row))
        self.assertFalse(facts_equal((*row[:-1],Decimal("72.00")),row))


if __name__ == "__main__":
    unittest.main()
