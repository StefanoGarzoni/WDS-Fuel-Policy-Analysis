"""Offline original Eurostat TSV/gzip fixture and lossless zero-run regression."""
from __future__ import annotations
import csv
import gzip
import json
import tempfile
import unittest
from pathlib import Path

from prepare_eurostat import prepare_all,parse_number,next_month,SOURCE_FILES
from load_eurostat_sqlserver import parsed_records


def fake_series(code):
    months=("2013-01","2013-02","2013-03","2013-04")
    if code=="nrg_stk_oilm":
        dims="freq,stk_flow,siec,unit,geo"
        rows=[
          ["M,STK_OP,O4000,THS_T,IT","0.000","0.000",":","-1.250 p"],
          ["M,STK_OP,O4000,THS_T,DE",": @C","0.000 p","0.000 p","3.400"],
        ]
    else:
        dims="freq,siec,partner,unit,geo"
        rows=[
          ["M,O4000,US,THS_T,IT","0.000","0.000",":","3.400 p"],
          ["M,O4000,AE,THS_T,ES",": @C","0.000 p","0.000 p","0.000"],
        ]
    return ("\t".join((dims+"\\TIME_PERIOD",*months))+"\n"+
            "".join("\t".join(r)+"\n" for r in rows)).encode("utf-8")

class EurostatZeroRunTests(unittest.TestCase):
    def test_original_cell_marker_parser(self):
        self.assertEqual(parse_number(": @C"),(None,"@C","missing"))
        self.assertEqual(parse_number("0.000 p")[1:3],("p","0.000"))
        self.assertEqual(str(parse_number("-2.500")[0]),"-2.500")
        self.assertEqual(next_month("2025-12"),"2026-01")
        with self.assertRaisesRegex(ValueError,"Unrecognized"):
            parse_number("undefined")

    def test_complete_tsv_original_lossless_and_reproducible(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            raw=root/"original"
            raw.mkdir()
            for code,file in SOURCE_FILES.items():
                (raw/file).write_bytes(gzip.compress(fake_series(code),mtime=0))
            first=root/"first";second=root/"second"
            qa=prepare_all(raw,first,strict=False)
            qa2=prepare_all(raw,second,strict=False)
            self.assertEqual(qa,qa2)
            for file in first.iterdir():
                self.assertEqual(file.read_bytes(),(second/file.name).read_bytes())
            self.assertEqual(qa["nrg_stk_oilm"]["original_numeric_cells"],6)
            self.assertEqual(qa["nrg_stk_oilm"]["original_zero_cells"],4)
            self.assertEqual(qa["nrg_stk_oilm"]["original_nonzero_cells"],2)
            self.assertEqual(qa["nrg_stk_oilm"]["compressed_zero_runs"],2)
            self.assertEqual(qa["nrg_stk_oilm"]["source_negative_nonzero_cells"],1)
            self.assertEqual(qa["nrg_stk_oilm"]["source_missing_cells"],2)
            self.assertEqual(qa["nrg_stk_oilm"]["missing_qualifiers"],{"":1,"@C":1})
            with gzip.open(first/"nrg_stk_oilm_zero_runs_all.csv.gz","rt",newline="") as z:
                runs=list(csv.DictReader(z))
            self.assertEqual(len(runs),2)
            self.assertEqual([int(r["number_of_months"]) for r in runs],[2,2])
            self.assertEqual([r["original_flag"] for r in runs],["","p"])
            self.assertEqual(runs[0]["first_period"],"2013-01-01")
            self.assertEqual(runs[0]["last_period"],"2013-02-01")
            with gzip.open(first/"nrg_stk_oilm_nonzero_all.csv.gz","rt",newline="") as z:
                nz=list(csv.DictReader(z))
            self.assertEqual(len(nz),2)
            self.assertEqual(nz[0]["original_numeric_text"],"-1.250")
            self.assertEqual(nz[0]["original_flag"],"p")
            self.assertEqual(nz[1]["original_numeric_text"],"3.400")
            self.assertEqual(qa["nrg_ti_oilm"]["original_numeric_cells"],6)
            self.assertEqual(qa["nrg_ti_oilm"]["original_zero_cells"],5)
            self.assertEqual(qa["nrg_ti_oilm"]["compressed_zero_runs"],3)

    def test_fail_closed_on_duplicate_series(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);raw=root/"original";raw.mkdir()
            for code,file in SOURCE_FILES.items():
                data=fake_series(code)
                data+=data.splitlines()[1]+b"\n"
                (raw/file).write_bytes(gzip.compress(data,mtime=0))
            with self.assertRaisesRegex(ValueError,"duplicate"):
                prepare_all(raw,root/"out",strict=False)

if __name__=="__main__":
    unittest.main()
