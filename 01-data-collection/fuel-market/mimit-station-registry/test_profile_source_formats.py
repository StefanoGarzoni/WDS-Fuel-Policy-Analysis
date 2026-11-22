"""Synthetic historical-source format tests; official archives are validated separately."""
import io
import tarfile
import tempfile
import unittest
from pathlib import Path
from profile_joint_2019q1 import PRICE_HEADER, REGISTRY_HEADER, audit, csv_members


def make_archive(path, kind, header, delim):
    day = "2026-02-10"
    prefix = "prezzo_alle_8" if kind == "price" else "anagrafica_impianti_attivi"
    record = (["123", "Gasolio", "1.500", "1", "09/02/2026 12:00:00"] if kind == "price" else
              ["123", "Manager", "Brand", "Stradale", "Station", "Street", "Brescia", "BS", "45.5", "10.2"])
    body = ("Estrazione del " + day + "\r\n" +
            delim.join(header) + "\r\n" + delim.join(record) + "\r\n").encode()
    with tarfile.open(path, "w:gz") as t:
        m = tarfile.TarInfo(prefix + "-20260210.csv")
        m.size = len(body)
        t.addfile(m, io.BytesIO(body))


class OriginalFormatTests(unittest.TestCase):
    def test_delimiters_and_absolute_line_numbers(self):
        for delimiter in (";", "|"):
            with self.subTest(delimiter=delimiter), tempfile.TemporaryDirectory() as temp:
                registry = Path(temp) / "registry.tar.gz"
                price = Path(temp) / "price.tar.gz"
                make_archive(registry, "registry", REGISTRY_HEADER, delimiter)
                make_archive(price, "price", PRICE_HEADER, delimiter)
                for archive, header in ((registry, REGISTRY_HEADER), (price, PRICE_HEADER)):
                    members = list(csv_members(archive, header))
                    self.assertEqual(len(members), 1)
                    day, name, rows, metadata, entry = members[0]
                    # csv_members is streaming: consume rows while generator is alive below
                    self.assertEqual(entry["csv_delimiter"], delimiter)
                result = audit(registry, price)
                self.assertEqual(result["counts"]["price_rows_joinable_same_day"], 1)

    def test_verified_header_without_extraction_preamble(self):
        with tempfile.TemporaryDirectory() as temp:
            archive = Path(temp) / "price.tar.gz"
            body = (";".join(PRICE_HEADER) + "\n" +
                    "123;Gasolio;1.500;1;09/02/2015 12:00:00\n").encode()
            with tarfile.open(archive, "w:gz") as t:
                m = tarfile.TarInfo("prezzo_alle_8-20150210.csv")
                m.size = len(body)
                t.addfile(m, io.BytesIO(body))
            for day, name, rows, meta, entry in csv_members(archive, PRICE_HEADER):
                self.assertEqual(meta, 0)
                self.assertEqual(next(rows)[0], "123")
                self.assertEqual(rows.line_num, 2)
                break

    def test_member_line_numbers_are_absolute(self):
        with tempfile.TemporaryDirectory() as temp:
            price = Path(temp) / "price.tar.gz"
            make_archive(price, "price", PRICE_HEADER, "|")
            for day, name, rows, meta, entry in csv_members(price, PRICE_HEADER):
                self.assertEqual(meta, 1)
                self.assertEqual(next(rows)[0], "123")
                self.assertEqual(rows.line_num, 3)
                break


if __name__ == "__main__":
    unittest.main()
