"""Synthetic EU Weekly Oil Bulletin source layouts, no web or real data dependency."""
from __future__ import annotations

import io
import json
import tempfile
import unittest
from datetime import datetime, date
from decimal import Decimal
from pathlib import Path

from openpyxl import Workbook
from prepare_bulletin import (
    PRICE_SHEETS,PRODUCTS,SOURCE_UNITS,PRICE_FIELDS,FX_FIELDS,
    audit_workbook,process
)
from load_bulletin_sqlserver import price_key,price_facts_equal,fx_facts_equal


def source_xlsx(*, inverted=True, bad_header=False, duplicate_week=False):
    wb=Workbook()
    first=wb.active
    first.title="Prices with taxes"
    second=wb.create_sheet("Prices wo taxes")
    for ws,tag in ((first,"with_tax"),(second,"wo_tax")):
        ws.cell(1,1,"Consumer prices of petroleum products "+("inclusive" if tag=="with_tax" else "net"))
        ws.cell(3,1,"Date")
        for n,geo in enumerate(("IT","DE")):
            start=2+n*7
            ws.cell(1,start,"CTR")
            for i,product in enumerate(PRODUCTS,1):
                col=start+i
                ws.cell(1,col,f"{geo}_price_{tag}_{product}")
                ws.cell(2,col,product)
                ws.cell(3,col,"1000 l" if SOURCE_UNITS[product]=="EUR_PER_1000_L" else "t")
        if bad_header:
            ws.cell(1,3,"some-unrecognized-price-column")
        for j,when in enumerate((datetime(2026,11,16), datetime(2026,11,9)),4):
            ws.cell(j,1,when)
            for n,geo in enumerate(("IT","DE")):
                for i,product in enumerate(PRODUCTS,1):
                    col=2+n*7+i
                    price = 1900.0 if tag=="with_tax" else 1300.0
                    if (inverted and geo=="IT" and product=="diesel"
                            and when.day==16):
                        price=1200.0 if tag=="with_tax" else 1350.0
                    if geo=="DE" and product=="LPG" and tag=="with_tax" and when.day==9:
                        price=0.0
                    if geo=="DE" and product=="fuel_oil_1" and when.day==9 and tag=="wo_tax":
                        continue
                    ws.cell(j,col,price)
        if duplicate_week:
            ws.cell(5,1,datetime(2026,11,16))
    with io.BytesIO() as out:
        wb.save(out)
        return out.getvalue()


class EUOriginalWorkbookTests(unittest.TestCase):
    def test_complete_dimensions_and_flags_without_mutating_original(self):
        raw=source_xlsx()
        prices,fx,qa=audit_workbook(raw,strict=False)
        self.assertEqual(qa["weeks_observed"],2)
        self.assertEqual(qa["first_price_date"],"2026-11-09")
        self.assertEqual(qa["last_price_date"],"2026-11-16")
        self.assertEqual(qa["unexpected_negative_tax_spread_count"],2)
        self.assertEqual(qa["anomaly_price_rows_flagged_and_excluded_from_derived_tax_spreads"],3)
        self.assertEqual(qa["zero_price_cells"],1)
        self.assertEqual(qa["missing_price_cells_count"],1)
        self.assertEqual(len(prices),2*2*2*6-1)
        self.assertEqual(len(fx),0)
        bad=[r for r in prices if r[-1]=="suspect_tax_inversion"]
        self.assertEqual(len(bad),3)
        self.assertEqual({r[5] for r in bad},{"with_tax","without_tax"})
        self.assertEqual({r[7] for r in bad},{"1200.0","1350.0","1300.0"})

    def test_invalid_column_and_duplicate_week_fail(self):
        with self.assertRaisesRegex(ValueError,"Unknown source header"):
            audit_workbook(source_xlsx(bad_header=True),strict=False)
        with self.assertRaisesRegex(ValueError,"Duplicate/reversed"):
            audit_workbook(source_xlsx(duplicate_week=True),strict=False)

    def test_deterministic_full_source_replay(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            src=root/"source.xlsx"
            src.write_bytes(source_xlsx())
            a=process(src,root/"first",strict=False)
            b=process(src,root/"second",strict=False)
            self.assertEqual(a,b)
            for name in ("validation_report.json","eu_oil_bulletin_prices_all.csv",
                         "eu_oil_bulletin_exchange_rates_all.csv"):
                self.assertEqual((root/"first"/name).read_bytes(),(root/"second"/name).read_bytes())

    def test_exact_sql_fact_guards(self):
        wanted=("FUEL_MARKET__EU_OIL_BULLETIN","a"*64,date(2026,11,16),"IT","euro95",
                "with_tax","EUR_PER_1000_L","1900.0",Decimal("1900.0"),
                "IT_price_with_tax_euro95",4,"observed_positive")
        self.assertEqual(price_key(wanted),(wanted[0],wanted[2],wanted[3],wanted[4],wanted[5]))
        self.assertTrue(price_facts_equal(wanted,wanted))
        self.assertFalse(price_facts_equal((*wanted[:8],Decimal("2000"),*wanted[9:]),wanted))
        fx=("FUEL_MARKET__EU_OIL_BULLETIN","a"*64,date(2026,11,16),"BG",
            "with_tax","0.05102",Decimal("0.05102"),"BG_exchange_rate",4)
        self.assertTrue(fx_facts_equal(fx,fx))
        self.assertFalse(fx_facts_equal((*fx[:6],Decimal("0.05103"),*fx[7:]),fx))


if __name__=="__main__":
    unittest.main()
