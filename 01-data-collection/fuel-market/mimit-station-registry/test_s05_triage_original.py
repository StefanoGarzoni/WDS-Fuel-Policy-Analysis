"""S05 forensic triage regression tests using only synthetic TAR fixtures."""
import gzip
import io
import json
import tarfile
import tempfile
import unittest
from pathlib import Path

from s05_triage_original import classify, triage


class TriageTests(unittest.TestCase):
    def test_classification_never_repairs(self):
        self.assertIsNone(classify(["1", "Manager", "Brand", "Road", "Name",
                                    "Address", "City", "BS", "45.1", "10.1"], "anagrafica"))
        self.assertEqual(classify(["1", "Manager", "", "Brand", "Road", "Name",
                                   "Address", "City", "BS", "45.1", "10.1"], "anagrafica"),
                         "registry_extra_fields_with_empty_cell")
        self.assertEqual(classify(["1", "Manager", "Brand", "Road", "Name",
                                   "VIA L&#039", "AQUILA", "City", "BS", "45.1", "10.1"],
                                  "anagrafica"), "registry_possible_html_entity_split")
        self.assertEqual(classify(["1", "Benzina", "1.700"], "prezzi"),
                         "invalid_price_field_count")
        self.assertEqual(classify(["idImpianto", "Benzina", "1.700", "1", "2022"],
                                  "prezzi"), "invalid_station_id")

    def test_original_evidence_retained_with_line_number(self):
        body = ("Estrazione del 2022-03-17\n"
                "idImpianto;Gestore;Bandiera;Tipo Impianto;Nome Impianto;"
                "Indirizzo;Comune;Provincia;Latitudine;Longitudine\n"
                "1;Manager;Brand;Road;Name;Street;City;BS;45.1;10.1\n"
                "2;Manager;Brand;Road;Name;VIA L&#039;AQUILA;City;BS;45.1;10.1\n")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = root / "registry.tar.gz"
            with tarfile.open(archive, "w:gz") as tar:
                data = body.encode("utf-8")
                member = tarfile.TarInfo("anagrafica_impianti_attivi-20220317.csv")
                member.size = len(data)
                tar.addfile(member, io.BytesIO(data))
            summary = root / "summary.json"
            anomalies = root / "anomalies.jsonl.gz"
            out = triage(archive, "anagrafica", summary, anomalies)
            self.assertEqual(out["counts"]["nonblank_rows"], 2)
            self.assertEqual(out["counts"]["anomalous_rows"], 1)
            with gzip.open(anomalies, "rt", encoding="utf-8") as file:
                bad = [json.loads(line) for line in file]
            self.assertEqual(len(bad), 1)
            self.assertEqual(bad[0]["csv_line_number"], 4)
            self.assertEqual(bad[0]["original_fields"][5:7], ["VIA L&#039", "AQUILA"])
            self.assertEqual(bad[0]["disposition"], "UNRESOLVED_NO_AUTOMATIC_REPAIR")

    def test_duplicate_source_member_is_counted_only_once(self):
        data = ("Estrazione del 2022-03-17\n"
                "idImpianto;Gestore;Bandiera;Tipo Impianto;Nome Impianto;"
                "Indirizzo;Comune;Provincia;Latitudine;Longitudine\n"
                "1;Manager;Brand;Road;Name;VIA L&#039;AQUILA;City;BS;45.1;10.1\n").encode()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = root / "archive.tar.gz"
            with tarfile.open(archive, "w:gz") as tar:
                for _ in range(2):
                    member = tarfile.TarInfo("anagrafica_impianti_attivi-20220317.csv")
                    member.size = len(data)
                    tar.addfile(member, io.BytesIO(data))
            report = triage(archive, "anagrafica",
                            root / "summary.json", root / "anomalies.gz")
            self.assertEqual(report["counts"]["anomalous_rows"], 1)
            self.assertEqual(report["counts"]["duplicate_identical_usable_members"], 1)

    def test_checksum_guard_prevents_processing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "source.tar.gz"
            src.write_bytes(b"not an archive")
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                triage(src, "prezzi", root / "report.json",
                       root / "events.jsonl.gz", "0" * 64)
            self.assertFalse((root / "report.json").exists())


    def test_original_zero_byte_member_is_a_source_gap(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = root / "archive.tar.gz"
            with tarfile.open(archive, "w:gz") as tar:
                empty = tarfile.TarInfo("prezzo_alle_8-20150114.csv")
                empty.size = 0
                tar.addfile(empty, io.BytesIO(b""))
            report = triage(archive, "prezzi", root / "summary.json",
                            root / "anomalies.jsonl.gz")
            self.assertEqual(report["counts"]["zero_byte_original_members"], 1)
            self.assertEqual(report["counts"].get("nonblank_rows", 0), 0)
            self.assertEqual(report["zero_byte_original_members_by_date"]["2015-01-14"], 1)
            with gzip.open(root / "anomalies.jsonl.gz", "rt", encoding="utf-8") as fh:
                self.assertEqual(fh.read(), "")


if __name__ == "__main__":
    unittest.main()
