"""Offline contract-only tests; do not fabricate completed real SQL evidence."""
import hashlib
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch
from run_mimit_missing_sql_local import (eligible_quarters, assert_source_reproducible,
                                          save_bundle, DEFAULT_QUARTERS, successful_jobs)


class LocalMimitRunnerContracts(unittest.TestCase):
    def manifest(self):
        keys = [(y, q) for y in range(2015, 2026) for q in (1, 2, 3, 4)] + [(2026, 1), (2026, 2), (2026, 3)]
        self.assertEqual(len(keys), 47)
        return {"assets": [{"kind": "prezzi", "year": y, "quarter": q,
                             "name": f"mimit_prezzi_{y}_Q{q}.tar.gz"} for y, q in keys]}

    def test_exact_five_source_quarters_accepted(self):
        result = eligible_quarters(self.manifest(), [f"{y}Q{q}" for y, q in DEFAULT_QUARTERS])
        self.assertEqual([key for key, _ in result], list(DEFAULT_QUARTERS))

    def test_unrequested_unsupported_and_duplicate_quarters_rejected(self):
        for quarters in (["2018Q1"], ["2026Q4"], ["2025Q5"], ["2020Q4", "2020Q4"], ["2020-Q4"]):
            with self.subTest(quarters=quarters), self.assertRaises(ValueError):
                eligible_quarters(self.manifest(), quarters)

    def test_missing_one_original_manifest_quarter_rejected(self):
        manifest = self.manifest()
        manifest["assets"].pop()
        with self.assertRaisesRegex(ValueError, "47"):
            eligible_quarters(manifest, ["2020Q4"])

    def test_source_hash_count_label_and_conservation_guard(self):
        source = {"name": "mimit_prezzi_2020_Q4.tar.gz", "sha256": "b" * 64}
        expected = {"source_derived_full_csv_sha256": "c" * 64,
                    "original_exception_ledger_sha256": "d" * 64,
                    "observed_original_fuel_labels": 3,
                    "original_source_rows": 101,
                    "S06_normalized_rows": 100,
                    "source_quarantined_rows": 1, "source_exact_duplicate_rows": 0}
        qa = {"original_archive": source["name"], "original_archive_sha256": source["sha256"],
              "original_source_files_mutated": False, "source_fuel_label_count": 3,
              "normalized_full_fuel_csv_sha256": "c" * 64,
              "source_exceptions_jsonl_gz_sha256": "d" * 64,
              "counts": {"original_source_rows": 101, "normalized_source_rows": 100,
                         "source_rows_quarantined": 1, "identical_duplicate_source_price_rows": 0}}
        assert_source_reproducible(qa, expected, source)
        for section, name, value in [
            (qa, "source_fuel_label_count", 2),
            (qa, "normalized_full_fuel_csv_sha256", "e" * 64),
            (qa, "original_source_files_mutated", True),
            (qa["counts"], "normalized_source_rows", 99),
            (qa["counts"], "source_rows_quarantined", 0),
        ]:
            with self.subTest(name=name):
                original = section[name]
                section[name] = value
                with self.assertRaises(ValueError):
                    assert_source_reproducible(qa, expected, source)
                section[name] = original


    def test_only_successful_original_sql_jobs_are_accepted(self):
        run_id = 45190269813
        sha = "f" * 40
        response = {"status": "completed", "head_sha": sha}
        jobs = {"total_count": 3, "jobs": [
            {"name": "genuine-original-quarter-sql (2020, 1)", "conclusion": "success"},
            {"name": "genuine-original-quarter-sql (2020, 4)", "conclusion": "failure"},
            {"name": "genuine-original-quarter-sql (2021, 1)", "conclusion": "cancelled"}]}
        def lookup(url):
            return jobs if url.endswith("jobs?per_page=100") else response
        with patch("run_mimit_missing_sql_local.gh_json", side_effect=lookup):
            self.assertEqual(successful_jobs(run_id, sha), {(2020, 1)})
            with self.assertRaises(ValueError):
                successful_jobs(run_id, "0" * 40)

    def test_failed_or_partial_sql_day_never_enters_handoff_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            complete = root / "2020_Q4"
            incomplete = root / "2025_Q4"
            complete.mkdir()
            incomplete.mkdir()
            for filename in ("source_qa.json", "sql_full_original_quarter.json", "local_sql_execution.json"):
                (complete / filename).write_text(filename)
            (incomplete / "sql_full_original_quarter.json").write_text("fake incomplete")
            save_bundle(root)
            with zipfile.ZipFile(root / "WDS_MIMIT_LOCAL_SQL_PROOFS.zip") as z:
                names = z.namelist()
                self.assertTrue(all(name.startswith("2020_Q4/") or name == "SHA256SUMS.txt" for name in names))
                self.assertNotIn("2025_Q4/sql_full_original_quarter.json", names)
            for line in (root / "SHA256SUMS.txt").read_text().splitlines():
                sha, rel = line.split("  ")
                self.assertEqual(sha, hashlib.sha256((root / rel).read_bytes()).hexdigest())


    def test_docker_125_diagnostic_never_exposes_temporary_sql_password(self):
        import subprocess
        from run_mimit_missing_sql_local import start_sql
        password = "only-temporary-test-secret"
        response = subprocess.CompletedProcess(
            args=["docker"], returncode=125, stdout="",
            stderr="docker: port 11433 is already allocated")
        with patch("run_mimit_missing_sql_local.subprocess.run", return_value=response) as call:
            with self.assertRaisesRegex(RuntimeError, "port 11433 is already allocated") as error:
                start_sql("wds-sql-test", 11433, password)
        self.assertNotIn(password, str(error.exception))
        arguments = call.call_args.args[0]
        self.assertIn("MSSQL_SA_PASSWORD", arguments)
        self.assertNotIn(password, " ".join(arguments))
        self.assertEqual(call.call_args.kwargs["env"]["MSSQL_SA_PASSWORD"], password)


if __name__ == "__main__":
    unittest.main()