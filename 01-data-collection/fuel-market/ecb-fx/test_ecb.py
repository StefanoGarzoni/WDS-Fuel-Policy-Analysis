"""Offline synthetic fixtures for ECB source fidelity and exact daily quotation."""
import csv
import hashlib
import io
import json
import tempfile
import unittest
import zipfile
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

from prepare_ecb import parse_zip, run, FIELDS
from load_ecb_sqlserver import record_key

TODAY = date(2026, 11, 22)


def zip_source(*, duplicate=False, invalid=False):
    out = io.StringIO(newline="")
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["Date", "USD", "JPY", ""])
    day = date(1999, 1, 4)
    while day <= date(2026, 11, 20):
        if day.weekday() < 5:
            value = "1.2345"
            if invalid and day == date(2024, 1, 2):
                value = "not-a-price"
            row = [day.isoformat(), value, "160.00", ""]
            writer.writerow(row)
            if duplicate and day == date(2024, 1, 2):
                writer.writerow(row)
        day += timedelta(days=1)
    with io.BytesIO() as raw:
        with zipfile.ZipFile(raw, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("eurofxref-hist.csv", out.getvalue())
        return raw.getvalue()


class ECBSourceTests(unittest.TestCase):
    def test_parse_official_shape_full_available_history(self):
        rows, summary = parse_zip(zip_source(), today=TODAY)
        self.assertGreater(len(rows), 6000)
        self.assertEqual(summary["quote_start"], "1999-01-04")
        self.assertEqual(summary["quote_end"], "2026-11-20")
        self.assertEqual(summary["research_lower_bound"], "1970-01-01")
        self.assertEqual(rows[0][2], "1999-01-04")
        self.assertEqual(Decimal(rows[0][5]), Decimal("1.2345"))
        self.assertEqual(Decimal(rows[0][6]),
                         (Decimal(1) / Decimal("1.2345")).quantize(Decimal("0.00000000000001")))
        self.assertEqual(len({record_key((r[0],r[1],date.fromisoformat(r[2]),r[3],r[4],Decimal(r[5]),Decimal(r[6]))) for r in rows}), len(rows))
        self.assertEqual(summary["original_csv_rows"], summary["normalized_rows"])

    def test_frozen_snapshot_replay_without_wall_clock(self):
        raw = zip_source()
        expected = parse_zip(raw, today=TODAY)
        with patch("prepare_ecb.FROZEN_SNAPSHOT_SHA256", hashlib.sha256(raw).hexdigest()):
            self.assertEqual(parse_zip(raw), expected)
            with self.assertRaisesRegex(ValueError, "stale"):
                parse_zip(raw, today=date(2030, 1, 1))

    def test_unrecognized_snapshot_keeps_freshness_guard(self):
        with self.assertRaisesRegex(ValueError, "stale"):
            parse_zip(zip_source(), today=date(2030, 1, 1))

    def test_reject_invalid_usd(self):
        with self.assertRaisesRegex(ValueError, "Invalid ECB USD"):
            parse_zip(zip_source(invalid=True), today=TODAY)

    def test_reject_duplicate_source_dates(self):
        with self.assertRaisesRegex(ValueError, "Duplicate ECB"):
            parse_zip(zip_source(duplicate=True), today=TODAY)

    def test_reproducibility_raw_to_processed(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            raw = root / "source.zip"
            raw.write_bytes(zip_source())
            run(raw, root / "processed", today=TODAY)
            first = (root / "processed" / "ecb_usd_eur_daily_all.csv").read_bytes()
            info = json.loads((root / "processed" / "validation_report.json").read_text())
            run(raw, root / "second", today=TODAY)
            self.assertEqual(first, (root / "second" / "ecb_usd_eur_daily_all.csv").read_bytes())
            self.assertEqual(info, json.loads((root / "second" / "validation_report.json").read_text()))
            self.assertEqual(next(csv.reader(io.StringIO(first.decode()))), FIELDS)


if __name__ == "__main__":
    unittest.main()
