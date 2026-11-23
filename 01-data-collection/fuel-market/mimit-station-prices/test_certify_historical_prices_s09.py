import tempfile,unittest,json
from pathlib import Path
from test_aggregate_mimit_price_sql_evidence import FullOriginalSqlProofGateTests
from certify_historical_prices_s09 import certify,LINK
class HistoricalPriceSourceCertificateTests(unittest.TestCase):
 def test_complete_synthetic_proof_contract(self):
    with tempfile.TemporaryDirectory() as p:
      root=Path(p);a=root/"s06";b=root/"sql";a.mkdir();b.mkdir()
      FullOriginalSqlProofGateTests().synthetic(a,b)
      refs={x:LINK+str(i) for i,x in enumerate(("s05","s06","sql47","join","registry"),1)}
      result=certify(a,b,refs,root/"out")
      self.assertEqual(result["original_unmodified_price_rows"],385935353)
      self.assertFalse(result["no_persistent_WDS_SQL_database_claimed"] is False)
      self.assertIn("182 original corrupted tail rows",(root/"out/CERTIFICATION.md").read_text())
 def test_missing_original_sql_report_blocks_certification(self):
    with tempfile.TemporaryDirectory() as p:
      root=Path(p);a=root/"s06";b=root/"sql";a.mkdir();b.mkdir()
      FullOriginalSqlProofGateTests().synthetic(a,b)
      next(b.rglob("sql_full_original_quarter.json")).unlink()
      refs={x:LINK+str(i) for i,x in enumerate(("s05","s06","sql47","join","registry"),1)}
      with self.assertRaisesRegex(ValueError,"exactly 47"):certify(a,b,refs,root/"out")
      self.assertFalse((root/"out").exists())
 def test_invalid_run_id_blocks_certification(self):
    with tempfile.TemporaryDirectory() as p:
      refs={x:LINK+str(i) for i,x in enumerate(("s05","s06","sql47","join","registry"),1)}
      refs["sql47"]=LINK+"fake"
      with self.assertRaisesRegex(ValueError,"Invalid genuine"):certify(Path(p),Path(p),refs,Path(p)/"out")
if __name__=="__main__":unittest.main()
