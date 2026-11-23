"""Regress complete first-party UNSD original refinery capacity and negative cases."""
from __future__ import annotations
import csv,gzip,hashlib,io,json,tempfile,unittest,zipfile
from pathlib import Path
from prepare_undata_refinery import HERE,ORIGINAL,MANIFEST,FIELDS,normalized

class OriginalUNRefineryTests(unittest.TestCase):
    def test_full_original_and_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            qa=normalized(Path(tmp))
            self.assertEqual(qa["source_row_counts"]["source_observations"],4045)
            self.assertEqual(qa["source_row_counts"]["source_estimated_observations"],685)
            self.assertEqual(qa["source_row_counts"]["source_explicit_numeric_zeros"],10)
            self.assertEqual(qa["original_country_area_names"],146)
            self.assertEqual(qa["source_start_year"],1990)
            self.assertEqual(qa["source_latest_year"],2024)
            self.assertEqual(qa["original_unit"],"Metric tons,  thousand")
            with gzip.open(Path(tmp)/"undata_refinery_capacity_1990_2024_all.csv.gz","rt",encoding="utf-8",newline="") as fd:
                source=csv.DictReader(fd)
                self.assertEqual(tuple(source.fieldnames),FIELDS)
                rows=list(source)
            self.assertEqual(len(rows),4045)
            self.assertEqual(sum(x["estimated_source_flag"]=="1" for x in rows),685)
            self.assertEqual(sum(x["quantity_original_text"]=="0" for x in rows),10)
            self.assertEqual(sum(x["year"]=="2024" for x in rows),27)
            self.assertEqual(len({(x["country_or_area_original"],x["year"]) for x in rows}),4045)
    def test_zip_original_sha_and_immutable_manifest(self):
        man=json.loads(MANIFEST.read_text(encoding="utf-8"))
        self.assertEqual(hashlib.sha256(ORIGINAL.read_bytes()).hexdigest(),man["raw_zip_sha256"])
        with zipfile.ZipFile(ORIGINAL) as z:
            raw=z.read(man["original_csv_member_name"])
        self.assertEqual(hashlib.sha256(raw).hexdigest(),man["original_csv_member_sha256"])
        self.assertTrue(raw.endswith(b'"1","Estimate"\r\n') or raw.rstrip().endswith(b'"1","Estimate"'))
    def test_modified_original_zip_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad=Path(tmp)/"bad.zip"
            original=ORIGINAL.read_bytes()
            bad.write_bytes(original[:100]+b'x'+original[101:])
            import unittest.mock
            with unittest.mock.patch("prepare_undata_refinery.ORIGINAL",bad):
                with self.assertRaisesRegex(ValueError,"fingerprint differs"):
                    normalized(Path(tmp)/"output")

if __name__=="__main__":unittest.main()
