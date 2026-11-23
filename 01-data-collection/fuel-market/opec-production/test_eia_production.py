"""Original EIA JSONL source fidelity regression; no outside EIA/OPEC data."""
from __future__ import annotations
import json,tempfile,unittest,zipfile,gzip,csv
from pathlib import Path
from prepare_eia_production import process,ORIGINAL_NAME

class OriginalEIAProductionTests(unittest.TestCase):
    def test_source_series_metadata_missing_zero_and_explicit_geo_aggregates(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);raw=root/"raw";raw.mkdir()
            obj1={
              "series_id":"INTL.57-1-OPEC-TBPD.M",
              "name":"Crude oil including lease condensate production, OPEC, Monthly",
              "units":"thousand barrels per day","f":"M","copyright":"None",
              "source":"EIA, U.S. Energy Information Administration",
              "geography":"AAA+BBB","start":"197301","end":"197303",
              "last_updated":"2026-11-19T14:18:37-05:00",
              "data":[["197303",0],["197302","--"],["197301",123.123456789012345]]}
            obj2={**obj1,"series_id":"INTL.57-1-WORL-TBPD.A",
              "name":"Crude oil including lease condensate production, World, Annual",
              "geography":"WORL","f":"A","start":"1973","end":"1973","data":[["1973",0]]}
            with zipfile.ZipFile(raw/ORIGINAL_NAME,"w",zipfile.ZIP_DEFLATED) as z:
                z.writestr("INTL.txt",("\n".join(json.dumps(x) for x in (obj1,obj2))+"\n").encode())
            first=root/"out1";second=root/"out2"
            a=process(raw,first,expected_sha=None,strict=False)
            b=process(raw,second,expected_sha=None,strict=False)
            self.assertEqual(a,b)
            for f in first.iterdir():
                self.assertEqual(f.read_bytes(),(second/f.name).read_bytes())
            self.assertEqual(a["count"]["all_source_observation_cells"],4)
            self.assertEqual(a["count"]["nonnumeric_markers"],1)
            self.assertEqual(a["count"]["zero_numeric"],2)
            self.assertEqual(a["count"]["numeric_values"],3)
            self.assertEqual(a["geography_counts"],{"A":1,"M":1})
            with gzip.open(first/"eia_crude_production_observations_all.csv.gz","rt") as fd:
                rows=list(csv.DictReader(fd))
            self.assertEqual(rows[1]["original_value_text"],"--")
            self.assertEqual(rows[1]["source_is_numeric"],"0")
            self.assertEqual(rows[1]["quantity_thousand_bpd_derived"],"")
            self.assertEqual(rows[2]["original_value_text"],"123.12345678901235")
            with gzip.open(first/"eia_crude_production_series_all.csv.gz","rt") as fd:
                series=list(csv.DictReader(fd))
            self.assertEqual(series[0]["original_geography_expression"],"AAA+BBB")

    def test_reject_changed_source_pinned_sha(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);raw=p/"raw";raw.mkdir()
            with zipfile.ZipFile(raw/ORIGINAL_NAME,"w") as z:
                z.writestr("INTL.txt",b"")
            with self.assertRaisesRegex(ValueError,"source changed"):
                process(raw,p/"out")
if __name__=="__main__":
    unittest.main()
