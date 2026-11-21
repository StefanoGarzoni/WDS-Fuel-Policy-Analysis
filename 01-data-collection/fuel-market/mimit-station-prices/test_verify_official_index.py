"""Manifest data contracts, no external network."""
import tempfile
import unittest
from pathlib import Path
from verify_official_index import check_rows, MinisterialIndex, BASE


class ManifestTests(unittest.TestCase):
    def test_all_quarters_and_no_fake_shas(self):
        rows = check_rows()
        self.assertEqual(len(rows), 28)
        self.assertEqual(len({(r["year"],r["quarter"]) for r in rows}), 28)
        self.assertTrue(all(r["archive_sha256"] == "" for r in rows))

    def test_official_index_parser(self):
        parser = MinisterialIndex()
        parser.feed(
            '<a href="https://opendatacarburanti.mise.gov.it/categorized/prezzo_alle_8/2019/2019_1_tr.tar.gz">Price</a>'
        )
        self.assertIn(f"{BASE}/2019/2019_1_tr.tar.gz", parser.links)

    def test_reject_unverified_sha(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "manifest.csv"
            file.write_text("year,quarter,price_archive_url,listed_size_mb,archive_sha256,acquisition_state\n"
                            "2019,1,"+BASE+"/2019/2019_1_tr.tar.gz,48,bad,catalogued\n",
                            encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Expected 28"):
                check_rows(file)


if __name__ == "__main__":
    unittest.main()
