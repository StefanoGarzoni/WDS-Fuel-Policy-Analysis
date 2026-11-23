import copy,json,unittest
from certify_historical_registry_s09 import load_index,verify_joins
class CertificationGateTests(unittest.TestCase):
    def fixture(self):
        idx=load_index()
        result=[]
        for date,rows,match in (("2019-01-01",68771,68750),("2026-05-11",68476,68364)):
            y,q=int(date[:4]),(int(date[5:7])-1)//3+1
            a=idx[y,q,"prezzi"];b=idx[y,q,"anagrafica"]
            result.append({"day":date,"original_price_archive":a["name"],
              "price_archive_sha256":a["sha256"],"original_registry_archive":b["name"],
              "registry_archive_sha256":b["sha256"],"original_price_daily_member_sha256":"a"*64,
              "sql_joins_only_to_original_same_day_station_snapshots":True,
              "sql_has_no_future_date_station_metadata_imputation":True,
              "all_joined_original_fields_exactly_compared":True,
              "real_source_standard_fuel_price_rows_exactly_checked":rows,
              "real_sql_same_day_registry_price_matches":match,
              "real_sql_unmatched_source_price_rows_preserved":rows-match})
        return result,idx
    def test_two_original_day_proofs_pass_exact_gate(self):
        rows,idx=self.fixture()
        self.assertEqual(verify_joins(rows,idx)["summary"]["unmatched"],133)
    def test_original_source_checksum_tampering_fails(self):
        rows,idx=self.fixture()
        rows[0]["price_archive_sha256"]="f"*64
        with self.assertRaisesRegex(ValueError,"source SHA"):verify_joins(rows,idx)
    def test_missing_or_duplicated_source_day_fails(self):
        rows,idx=self.fixture()
        with self.assertRaisesRegex(ValueError,"both independently"):verify_joins(rows[:1],idx)
        rows[1]=copy.deepcopy(rows[0])
        with self.assertRaisesRegex(ValueError,"duplicate"):verify_joins(rows,idx)
    def test_time_leak_guard_fails_closed(self):
        rows,idx=self.fixture()
        rows[1]["sql_has_no_future_date_station_metadata_imputation"]=False
        with self.assertRaisesRegex(ValueError,"integrity"):verify_joins(rows,idx)
    def test_unmatched_original_price_fact_cannot_disappear(self):
        rows,idx=self.fixture()
        rows[1]["real_sql_unmatched_source_price_rows_preserved"]-=1
        with self.assertRaisesRegex(ValueError,"loss"):verify_joins(rows,idx)
if __name__=="__main__":unittest.main()
