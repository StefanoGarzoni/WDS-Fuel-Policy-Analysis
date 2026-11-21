import io
import tarfile
import tempfile
import unittest
from pathlib import Path
from probe_archive import inspect, select_header, sample_member


class HistoricalMimitProbeTests(unittest.TestCase):
    def test_semicolon_header_after_metadata(self):
        lines = ["Estrazione del 2019-01-01", "idimpianto;descCarburante;prezzo;isSelf;dtComu"]
        idx, delim, fields = select_header(lines)
        self.assertEqual((idx, delim), (1, ";"))
        self.assertEqual(len(fields), 5)

    def test_camelcase_id_column(self):
        raw = ("Estrazione del 2019-01-01\n"
               "idImpianto;descCarburante;prezzo;isSelf;dtComu\n"
               "1001;Benzina;1.519;1;01/01/2019 07:55:00\n").encode()
        result = sample_member(io.BytesIO(raw), max_rows=10)
        self.assertEqual(result["malformed_sample_rows"], 0)
        self.assertEqual(result["fuel_names_in_sample"], {"Benzina": 1})

    def test_pipe_header(self):
        idx, delim, fields = select_header(
            ["Estrazione del 2026-02-10", "idimpianto|descCarburante|prezzo|isSelf|dtComu"])
        self.assertEqual(delim, "|")

    def test_gzip_archive_sample(self):
        raw = ("Estrazione del 2019-01-01\n"
               "idimpianto;descCarburante;prezzo;isSelf;dtComu\n"
               "1001;Benzina;1.519;1;01/01/2019 07:55:00\n").encode()
        with tempfile.TemporaryDirectory() as td:
            file = Path(td) / "2019_1_tr.tar.gz"
            with tarfile.open(file, "w:gz") as archive:
                item = tarfile.TarInfo("prezzo_alle_8-20190101.csv")
                item.size = len(raw)
                archive.addfile(item, io.BytesIO(raw))
            report = inspect(file, sample_files=1)
            self.assertEqual(report["csv_files"], 1)
            self.assertEqual(report["date_min"], "2019-01-01")
            self.assertEqual(report["file_samples"][0]["fuel_names_in_sample"], {"Benzina": 1})
            self.assertEqual(report["file_samples"][0]["malformed_sample_rows"], 0)

    def test_reject_unrecognized_header(self):
        with self.assertRaises(ValueError):
            select_header(["metadata", "a;b;c"])


if __name__ == "__main__":
    unittest.main()
