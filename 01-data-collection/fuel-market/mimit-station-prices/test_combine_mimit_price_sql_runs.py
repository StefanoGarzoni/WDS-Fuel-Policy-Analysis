import json,tempfile,unittest
from pathlib import Path
from test_aggregate_mimit_price_sql_evidence import FullOriginalSqlProofGateTests
from combine_mimit_price_sql_runs import combine
class OriginalSqlRecoveryEvidenceTests(unittest.TestCase):
 def stage_provenance(self,qa,sql):
    for d in sql.iterdir():
      (d/"source_qa.json").write_text((qa/(d.name+"_s06.json")).read_text())

 def test_complete_original_shape_and_47_verified(self):
    with tempfile.TemporaryDirectory() as p:
      root=Path(p);source=root/"source";first=root/"first";out=root/"out";source.mkdir();first.mkdir()
      FullOriginalSqlProofGateTests().synthetic(source,first)
      self.stage_provenance(source,first)
      result=combine(source,[("45190269813",first)],out)
      self.assertEqual(result["original_source_complete_verified_quarters"],47)
      self.assertEqual(result["all_SQL_original_source_observation_rows"],385935154)
      self.assertEqual(result["source_quarantined_original_rows"],196)
 def test_recovery_repairs_one_absent_original_sql_quarter(self):
    with tempfile.TemporaryDirectory() as p:
      root=Path(p);qa=root/"source";a=root/"first";b=root/"recovery";out=root/"out";qa.mkdir();a.mkdir();b.mkdir()
      FullOriginalSqlProofGateTests().synthetic(qa,a)
      self.stage_provenance(qa,a)
      dir=next(a.iterdir())
      recovery=b/dir.name;recovery.mkdir()
      for n in ("sql_full_original_quarter.json","source_qa.json"):
        (recovery/n).write_text((dir/n).read_text() if (dir/n).exists() else (qa/(dir.name+"_s06.json")).read_text())
      (dir/"sql_full_original_quarter.json").unlink()
      (dir/"source_qa.json").unlink(missing_ok=True)
      dir.rmdir()
      result=combine(qa,[("45190269813",a),("45203451590",b)],out)
      self.assertEqual(result["original_source_complete_verified_quarters"],47)
 def test_46_original_sql_proofs_never_promote(self):
    with tempfile.TemporaryDirectory() as p:
      root=Path(p);qa=root/"source";a=root/"first";out=root/"out";qa.mkdir();a.mkdir()
      FullOriginalSqlProofGateTests().synthetic(qa,a)
      self.stage_provenance(qa,a)
      next(a.rglob("sql_full_original_quarter.json")).unlink()
      with self.assertRaisesRegex(ValueError,"Exactly 47"):combine(qa,[("45190269813",a)],out)
if __name__=="__main__":unittest.main()
