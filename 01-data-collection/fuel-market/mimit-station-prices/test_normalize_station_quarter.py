"""Offline MIMIT official-format fixture tests; never substitute synthetic data for QA."""
import csv
import gzip
import io
import json
import tarfile
import tempfile
import unittest
from pathlib import Path

from normalize_station_quarter import FIELDS, record, transform


def archive_with(daily_files):
    tmp = tempfile.TemporaryDirectory()
    path = Path(tmp.name) / "2019_1_tr.tar.gz"
    with tarfile.open(path, "w:gz") as out:
        for name, payload in daily_files:
            b = payload.encode("utf-8")
            member = tarfile.TarInfo(name)
            member.size = len(b)
            out.addfile(member, io.BytesIO(b))
    return tmp, path


VALID = ("Estrazione del 2019-01-01\n"
         "idimpianto;descCarburante;prezzo;isSelf;dtComu\n"
         "101;Benzina;1.519;1;01/01/2019 07:30:00\n"
         "101;Gasolio;1.432;0;31/12/2018 18:00:00\n"
         "101;GPL;0.690;1;01/01/2019 06:00:00\n")


class QuarterlyTransformTests(unittest.TestCase):
    def test_atomic_quarter_sample(self):
        tmp, archive = archive_with([("prezzo_alle_8-20190101.csv", VALID)])
        try:
            target = Path(tmp.name) / "result.csv.gz"
            qa = Path(tmp.name) / "qa.json"
            report = transform(archive, target, qa)
            self.assertEqual(report["row_counts"]["normalized_rows"], 2)
            self.assertEqual(report["row_counts"]["nonstandard_fuel_rows_excluded_from_subset"], 1)
            with gzip.open(target, "rt") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[0]["price_eur_per_unit"], "1.519")
            self.assertEqual(rows[0]["snapshot_date"], "2019-01-01")
            self.assertEqual(rows[1]["last_communicated_at"], "2018-12-31 18:00:00")
            self.assertEqual(rows[0]["source_snapshot_sha256"], report["archive_sha256"])
        finally:
            tmp.cleanup()

    def test_duplicate_fails_without_publishing(self):
        dup = VALID + "101;Benzina;1.519;1;01/01/2019 07:30:00\n"
        tmp, archive = archive_with([("prezzo_alle_8-20190101.csv", dup)])
        try:
            target = Path(tmp.name) / "out.csv.gz"
            qa = Path(tmp.name) / "qa.json"
            with self.assertRaisesRegex(ValueError, "Duplicate station"):
                transform(archive, target, qa)
            self.assertFalse(target.exists())
            self.assertFalse(qa.exists())
        finally:
            tmp.cleanup()

    def test_invalid_source_price_rejected(self):
        r = {"idimpianto": "1", "descCarburante": "Benzina",
             "prezzo": "nan", "isSelf": "1", "dtComu": ""}
        with self.assertRaisesRegex(ValueError, "Implausible"):
            record(r, snapshot_date="2019-01-01", member_name="source.csv",
                   archive_sha="a"*64)


if __name__ == "__main__":
    unittest.main()
