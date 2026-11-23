"""Synthetic offline evidence contracts for 47 independent original SQL CI quarters."""
import json,tempfile,unittest
from pathlib import Path
from aggregate_historical_sql_evidence import ROOT,compute
class AggregateTests(unittest.TestCase):
    def synth(self,d):
        m=json.loads((ROOT.parent/"mimit-station-prices/manifest/github_release_assets.json").read_text())
        f=json.loads((ROOT/"processed/2015_2026_full_source_s04_qa.json").read_text())
        extra={(x["year"],x["quarter"]):x["original_registry_rows"] for x in f["extra_19_quarterly_profiles"]}
        for a in [x for x in m["assets"] if x["kind"]=="anagrafica"]:
            y,q=a["year"],a["quarter"]
            if 2019<=y<=2025:
                original=json.loads((ROOT/f"processed/{y}_Q{q}_price_registry_join.json").read_text())["counts"]["registry_rows"]
            else:original=extra[y,q]
            dup=855 if y==2015 and q==1 else 0
            repairs=30008 if y==2015 and q==1 else 0
            n=original-dup
            folder=d/f"{y}_{q}";folder.mkdir()
            source_qa={"source_archive_sha256":a["sha256"],"source_archive_name":a["name"],
                 "normalized_csv_sha256":"a"*64,"source_anomaly_ledger_sha256":"b"*64,
                 "counts":{"source_rows":original,"normalized_rows":n,
                           "recovered_rows":repairs,"duplicate_exact_rows":dup},
                 "max_source_field_length":{"source_manager":8630}}
            sql={"original_source_archive":a["name"],"source_sha256":a["sha256"],
                 "normalized_csv_sha256":"a"*64,"isolated_sql_server_2022":True,
                 "permanent_project_database_populated":False,
                 "sql_schema_manager_unbounded_verified":True,
                 "sql_corruption_detected_and_rolled_back":True,
                 "all_original_normalized_rows_checked":n,"real_sql_repeat_inserts":0,
                 "first_load":{"original_source_rows_exactly_checked":n,"inserted_rows":n},
                 "second_load":{"original_source_rows_exactly_checked":n,"inserted_rows":0}}
            (folder/"source_qa.json").write_text(json.dumps(source_qa))
            (folder/"sql_evidence.json").write_text(json.dumps(sql))
    def test_full_synthetic_47_quarter_reconciliation(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);self.synth(d)
            result=compute(d,"synthetic-test")
            self.assertEqual(result["original_source_quarters"],47)
            self.assertEqual(result["all_unique_historical_sql_rows_exactly_verified"],94609790)
            self.assertEqual(result["source_reconstruction_count"],30008)
    def test_source_sha_mismatch_is_fatal(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);self.synth(d)
            p=next(d.glob("**/sql_evidence.json"));v=json.loads(p.read_text())
            v["source_sha256"]="f"*64;p.write_text(json.dumps(v))
            with self.assertRaisesRegex(ValueError,"SHA mismatch"):compute(d,"synthetic-test")
    def test_missing_sql_quarter_is_fatal(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);self.synth(d)
            next(d.glob("**/sql_evidence.json")).unlink()
            with self.assertRaisesRegex(ValueError,"expected 47"):compute(d,"synthetic-test")
if __name__=="__main__":unittest.main()
