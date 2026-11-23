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


    def test_original_zero_byte_day_is_recorded_without_imputation(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            registry = directory / "registry.tar.gz"
            prices = directory / "prices.tar.gz"
            for dest, is_registry in ((registry, True), (prices, False)):
                header = REGISTRY_HEADER if is_registry else PRICE_HEADER
                body = ("Estrazione del 2015-01-15\\n" + ";".join(header) + "\\n" +
                        ("1;M;B;Road;Station;Street;Brescia;BS;45.5;10.2\\n"
                         if is_registry else "1;Gasolio;1.500;1;15/01/2015 12:00:00\\n")).encode()
                with tarfile.open(dest, "w:gz") as tar:
                    empty = tarfile.TarInfo(("anagrafica_impianti_attivi" if is_registry else
                                             "prezzo_alle_8") + "-20150114.csv")
                    empty.size = 0
                    tar.addfile(empty, io.BytesIO(b""))
                    valid = tarfile.TarInfo(("anagrafica_impianti_attivi" if is_registry else
                                             "prezzo_alle_8") + "-20150115.csv")
                    valid.size = len(body)
                    tar.addfile(valid, io.BytesIO(body))
            result = audit(registry, prices)
            self.assertEqual(result["counts"]["registry_zero_byte_original_members"], 1)
            self.assertEqual(result["counts"]["price_zero_byte_original_members"], 1)
            self.assertEqual(result["counts"]["price_rows_joinable_same_day"], 1)
            self.assertEqual(result["registry_days_without_usable_records"], ["2015-01-14"])
            self.assertEqual(result["price_days_without_usable_records"], ["2015-01-14"])
            self.assertEqual(result["unparseable_registry_members"]["2015-01-14"]["uncompressed_bytes"], 0)
            self.assertEqual(result["unparseable_price_members"]["2015-01-14"]["uncompressed_bytes"], 0)


if __name__ == "__main__":
    unittest.main()
