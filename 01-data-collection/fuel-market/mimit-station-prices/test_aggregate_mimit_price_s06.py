"""Never promote synthetic fixture evidence to source-verified S06/S09."""
import json,tempfile,unittest
from pathlib import Path
from aggregate_mimit_price_s06 import ROOT,REG,reconcile
class QAProofTests(unittest.TestCase):
    def fake(self,base):
        manifest=json.loads((ROOT/"manifest/github_release_assets.json").read_text())
        extra=json.loads((REG/"2015_2026_full_source_s04_qa.json").read_text())
        ex={(x["year"],x["quarter"]):x["original_price_rows"] for x in extra["extra_19_quarterly_profiles"]}
        for a in [x for x in manifest["assets"] if x["kind"]=="prezzi"]:
            y,q=a["year"],a["quarter"]
            if 2019<=y<=2025:
                expected=json.loads((REG/f"{y}_Q{q}_price_registry_join.json").read_text())["counts"]["price_rows"]
            else:expected=ex[y,q]
            bad=182 if (y,q)==(2022,4) else 0
            dupe=1 if (y,q)==(2015,2) else 0
            n={"original_source_rows":expected,"normalized_source_rows":expected-bad-dupe,
               "source_rows_quarantined":bad,"identical_duplicate_source_price_rows":dupe}
            if bad:n["corrupt_original_daily_tail_members"]=1
            qa={"original_archive":a["name"],"original_archive_sha256":a["sha256"],
                "original_source_files_mutated":False,"normalized_full_fuel_csv_sha256":"a"*64,
                "source_exceptions_jsonl_gz_sha256":"b"*64,"source_fuel_label_count":40,
                "counts":n}
            p=base/f"{y}_Q{q}_s06.json"
            p.write_text(json.dumps(qa))
    def test_synthetic_evidence_contract(self):
        with tempfile.TemporaryDirectory() as p:
            folder=Path(p);self.fake(folder)
            q=reconcile(folder)
            self.assertEqual(q["original_source_quarters"],47)
            self.assertEqual(q["source_row_totals"]["original_source_price_rows"],385935353)
            self.assertFalse(q["historical_price_S09"])
    def test_missing_source_report_fails(self):
        with tempfile.TemporaryDirectory() as p:
            folder=Path(p);self.fake(folder)
            next(folder.glob("*_s06.json")).unlink()
            with self.assertRaisesRegex(ValueError,"Expected 47"):reconcile(folder)
    def test_original_sha_tamper_fails(self):
        with tempfile.TemporaryDirectory() as p:
            folder=Path(p);self.fake(folder)
            x=next(folder.glob("*_s06.json"))
            d=json.loads(x.read_text());d["original_archive_sha256"]="0"*64
            x.write_text(json.dumps(d))
            with self.assertRaisesRegex(ValueError,"SHA-256"):reconcile(folder)
if __name__=="__main__":unittest.main()
