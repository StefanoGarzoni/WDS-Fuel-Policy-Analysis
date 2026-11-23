"""Unit tests create fake proof-shaped JSON, never historical evidence."""
import json,tempfile,unittest
from pathlib import Path
from aggregate_mimit_price_sql_evidence import ROOT,REG,verify
class FullOriginalSqlProofGateTests(unittest.TestCase):
    def synthetic(self,qa,sql):
        full=json.loads((REG/"2015_2026_full_source_s04_qa.json").read_text())
        extra={(x["year"],x["quarter"]):x["original_price_rows"] for x in full["extra_19_quarterly_profiles"]}
        manifest=json.loads((ROOT/"manifest/github_release_assets.json").read_text())
        for a in manifest["assets"]:
            if a["kind"]!="prezzi":continue
            y,q=a["year"],a["quarter"]
            if 2019<=y<=2025:
                p=json.loads((REG/f"{y}_Q{q}_price_registry_join.json").read_text())
                original=p["counts"]["price_rows"]
            else:original=extra[y,q]
            quarantined={(2022,1):8,(2022,4):182,(2026,1):6}.get((y,q),0)
            duplicates={(2015,2):1,(2019,4):2}.get((y,q),0)
            good=original-quarantined-duplicates
            label_count=35
            result={"original_archive":a["name"],
                "original_archive_sha256":a["sha256"],
                "normalized_full_fuel_csv_sha256":"a"*64,
                "source_exceptions_jsonl_gz_sha256":"b"*64,
                "source_fuel_label_count":label_count,
                "quarantine_classifications":({"quarantine_untrustworthy_source_tail":quarantined} if (y,q)==(2022,4) else {"out_of_range_original_price":quarantined} if quarantined else {}),
                "counts":{"original_source_rows":original,
                          "normalized_source_rows":good,
                          "source_rows_quarantined":quarantined,
                          "identical_duplicate_source_price_rows":duplicates}}
            result2={"original_archive":a["name"],
                "original_archive_sha256":a["sha256"],
                "original_source_url":a["github_url"],
                "source_exception_ledger_sha256":"b"*64,
                "normalized_original_csv_sha256":"a"*64,
                "original_raw_price_rows":original,
                "normalized_canonical_all_label_rows":good,
                "source_exception_rows_kept_outside_SQL":quarantined,
                "identical_duplicate_source_rows":duplicates,
                "SQL_first_load_rows_exactly_verified":good,
                "SQL_second_load_rows_exactly_verified":good,
                "SQL_second_load_inserts":0,
                "all_fuel_labels_source_preserved":label_count,
                "real_SQL_every_original_record_field_compared":True,
                "SQL_source_corruption_detected_and_rolled_back":True,
                "SQL_server_2022_ephemeral_not_permanent_WDS":True,
                "historical_full_dataset_S09_claimed":False,
                "real_original_source_days_SQL_verified":90,
                "mapped_and_unmapped_label_row_counts":{"unclassified":good}}
            (qa/f"{y}_Q{q}_s06.json").write_text(json.dumps(result))
            folder=sql/f"{y}_Q{q}"
            folder.mkdir()
            (folder/"sql_full_original_quarter.json").write_text(json.dumps(result2))
    def test_complete_synthetic_contract_but_no_s09(self):
        with tempfile.TemporaryDirectory() as td:
            a=Path(td)/"qa";b=Path(td)/"sql";a.mkdir();b.mkdir()
            self.synthetic(a,b)
            result=verify(a,b)
            self.assertFalse(result["historical_price_S09_certified"])
            self.assertEqual(result["actual_original_SQL_server_2022_quarters"],47)
            self.assertEqual(result["source_totals"]["all_original_price_rows"],385935353)
    def test_missing_original_quarter_fails(self):
        with tempfile.TemporaryDirectory() as td:
            a=Path(td)/"qa";b=Path(td)/"sql";a.mkdir();b.mkdir()
            self.synthetic(a,b)
            next(b.rglob("sql_full_original_quarter.json")).unlink()
            with self.assertRaisesRegex(ValueError,"exactly 47"):verify(a,b)
    def test_tampered_original_sql_price_count_fails(self):
        with tempfile.TemporaryDirectory() as td:
            a=Path(td)/"qa";b=Path(td)/"sql";a.mkdir();b.mkdir()
            self.synthetic(a,b)
            f=next(b.rglob("sql_full_original_quarter.json"))
            v=json.loads(f.read_text());v["SQL_first_load_rows_exactly_verified"]+=1
            f.write_text(json.dumps(v))
            with self.assertRaisesRegex(ValueError,"SQL_first_load"):verify(a,b)
if __name__=="__main__":unittest.main()
