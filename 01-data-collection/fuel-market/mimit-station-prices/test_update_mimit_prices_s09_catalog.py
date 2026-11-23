import json,tempfile,unittest
from pathlib import Path
from update_mimit_prices_s09_catalog import make,PATHS
ROOT=Path(__file__).resolve().parents[3]
class CatalogPromotionGates(unittest.TestCase):
 def evidence(self):
    n=385935154
    return {"stage":"S09 · Analysis Ready: original MIMIT historical station prices ONLY",
      "original_unmodified_price_rows":385935353,
      "source_corrupt_tail_rows_quarantined_without_invention":182,
      "source_total_price_rows_quarantined":196,
      "source_nonphysical_price_rows_quarantined":14,
      "all_47_original_price_quarters_SQL2022_verified":True,
      "no_persistent_WDS_SQL_database_claimed":True,
      "verified_original_CI_runs":{"sql47":"https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45212345678"},
      "complete_real_original_SQL_proof":{
        "source_totals":{"all_original_price_rows":385935353,
                         "source_quarantined_price_rows":196,
                         "verified_canonical_sql_price_rows":n,
                         "source_identical_duplicate_price_rows":3},
        "complete_original_price_SQL_evidence":[{} for _ in range(47)]}}
 def test_complete_synthetic_contract_can_prepare_catalog_offline(self):
    docs=make(ROOT,self.evidence())
    self.assertEqual(set(docs),set(PATHS))
    self.assertIn("**11/13 datasets S09**",docs["README.md"])
    self.assertIn("11 of 13 datasets at S09",docs["01-data-collection/fuel-market/README.md"])
    self.assertIn("**S09 · Analysis Ready**",docs["01-data-collection/fuel-market/README.md"])
    self.assertIn("182",docs["01-data-collection/fuel-market/mimit-station-prices/DISCREPANCIES.md"])
 def test_missing_real_SQL_quarter_prevents_promotion(self):
    q=self.evidence();q["complete_real_original_SQL_proof"]["complete_original_price_SQL_evidence"].pop()
    with self.assertRaisesRegex(ValueError,"incomplete actual original"):make(ROOT,q)
 def test_mutated_original_source_quarantine_prevents_promotion(self):
    q=self.evidence();q["source_corrupt_tail_rows_quarantined_without_invention"]=0
    with self.assertRaisesRegex(ValueError,"incomplete actual original"):make(ROOT,q)
if __name__=="__main__":unittest.main()
