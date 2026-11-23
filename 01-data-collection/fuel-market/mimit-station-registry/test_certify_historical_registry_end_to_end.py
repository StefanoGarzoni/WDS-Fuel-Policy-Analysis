"""End-to-end offline S09 gate tests with explicitly SYNTHETIC evidence fixtures.

Does not certify the historical dataset: real CI original-source artifacts are
required to run the actual S09 publisher.
"""
import json
import tempfile
import unittest
from pathlib import Path

from test_aggregate_historical_sql_evidence import AggregateTests
from test_certify_historical_registry_s09 import CertificationGateTests
from certify_historical_registry_s09 import certify, load_index


class FullCertificatePipelineTests(unittest.TestCase):
    def fixture(self, directory):
        sql = directory / "sql"
        sql.mkdir()
        AggregateTests().synth(sql)
        joins = directory / "joins"
        joins.mkdir()
        join_rows, index = CertificationGateTests().fixture()
        for i, row in enumerate(join_rows):
            folder = joins / str(i)
            folder.mkdir()
            (folder / "s08_sql_join_evidence.json").write_text(json.dumps(row))
        cross = directory / "cross"
        cross.mkdir()
        source_json = Path(__file__).parent / "processed/2015_2026_full_source_s04_qa.json"
        full = json.loads(source_json.read_text())
        original_counts = {(x["year"], x["quarter"]):x["original_registry_rows"] for x in full["extra_19_quarterly_profiles"]}
        for i, pair in enumerate((((2015,4),(2016,1)),((2026,2),(2026,3)))):
            source = []
            for year, quarter in pair:
                archive = index[year, quarter, "anagrafica"]
                n = original_counts[year, quarter]
                source.append({
                    "original_name":archive["name"],"source_sha256":archive["sha256"],
                    "original_source_rows":n,"canonical_rows":n,
                    "source_duplicates":0,"real_sql_reimport_inserted_rows":0,
                    "individual_source_field_by_field_verified":True
                })
            proof={
                "same_physical_SQL_database_contains_both_original_quarters":True,
                "all_original_boundary_days_rechecked_after_second_import":True,
                "corruption_after_two_quarters_detected_and_rolled_back":True,
                "original_source_files_mutated":False,
                "permanent_sql_database_populated":False,
                "third_full_import_inserted_rows":0,
                "distinct_original_source_archives":2,
                "cross_quarter_reused_original_station_ids":20000,
                "source_paired_original_sha_and_counts":source,
                "total_canonical_original_rows_checked":sum(row["canonical_rows"] for row in source)
            }
            folder = cross / str(i)
            folder.mkdir()
            (folder / "cross_quarter_sql_evidence.json").write_text(json.dumps(proof))
        return sql, joins, cross

    def test_complete_synthetic_evidence_contract_generates_both_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            sql, joins, cross=self.fixture(root)
            output=root/"certified"
            data=certify(sql,joins,cross,"synthetic-SQL","synthetic-JOIN","synthetic-CROSS",output)
            self.assertEqual(data["stage"],"S09 · Analysis Ready: original MIMIT historical station registry ONLY")
            self.assertEqual(data["exact_original_unique_canonical_station_day_rows"],94609790)
            self.assertFalse(data["historical_station_price_dataset_S09"])
            self.assertEqual(len(data["full_original_SQL_evidence"]["source_original_quarter_records"]),47)
            self.assertEqual(len(data["multi_quarter_single_database_proofs"]),2)
            self.assertTrue((output/"CERTIFICATION.md").is_file())
            self.assertTrue((output/"s09_evidence.json").is_file())
            self.assertIn("permanently", (output/"CERTIFICATION.md").read_text().lower())

    def test_changed_cross_quarter_sha_is_fatal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            sql, joins, cross=self.fixture(root)
            p=cross/"0"/"cross_quarter_sql_evidence.json"
            obj=json.loads(p.read_text())
            obj["source_paired_original_sha_and_counts"][1]["source_sha256"]="0"*64
            p.write_text(json.dumps(obj))
            with self.assertRaisesRegex(ValueError, "fingerprint"):
                certify(sql,joins,cross,"synthetic-SQL","synthetic-JOIN","synthetic-CROSS",root/"output")

    def test_deleted_cross_quarter_report_is_fatal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            sql, joins, cross=self.fixture(root)
            (cross/"1"/"cross_quarter_sql_evidence.json").unlink()
            with self.assertRaisesRegex(ValueError,"Expected 2"):
                certify(sql,joins,cross,"synthetic-SQL","synthetic-JOIN","synthetic-CROSS",root/"output")


if __name__=="__main__":
    unittest.main()
