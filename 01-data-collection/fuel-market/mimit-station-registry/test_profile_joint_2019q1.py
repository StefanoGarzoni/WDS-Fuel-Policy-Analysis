"""Synthetic daily TAR fixtures test parsing; real-data claims come from CI Release files."""
import io
import tarfile
import tempfile
import unittest
from pathlib import Path
from profile_joint_2019q1 import REGISTRY_HEADER, PRICE_HEADER, audit

def build(path, label, header, data, extra_metadata=False):
    with tarfile.open(path, "w:gz") as t:
        metadata = "Estrazione del 2019-01-01\n"
        body = (metadata + (metadata if extra_metadata else "") +
                ";".join(header) + "\n" + data + "\n").encode("utf-8")
        info=tarfile.TarInfo(f"ftproot/osservaprezzi/copied/{label}-20190101.csv")
        info.size=len(body)
        t.addfile(info,io.BytesIO(body))

class JoinDateTest(unittest.TestCase):
    def test_exact_date_match(self):
        with tempfile.TemporaryDirectory() as d:
            a=Path(d)/"registry.tar.gz";p=Path(d)/"prices.tar.gz"
            build(a,"anagrafica_impianti_attivi",REGISTRY_HEADER,
                  "100;GESTORE;MARCHIO;Altro;A;via 1;Milano;MI;45.4;9.2")
            build(p,"prezzo_alle_8",PRICE_HEADER,"100;Benzina;1.500;1;01/01/2019 07:00:00")
            r=audit(a,p)
            self.assertEqual(r["counts"]["price_rows_joinable_same_day"],1)
            self.assertEqual(r["counts"].get("price_rows_without_same_day_registry",0),0)
            self.assertEqual(r["counts"]["registry_rows"],1)
    def test_unmatched_price_detected(self):
        with tempfile.TemporaryDirectory() as d:
            a=Path(d)/"registry.tar.gz";p=Path(d)/"prices.tar.gz"
            build(a,"anagrafica_impianti_attivi",REGISTRY_HEADER,
                  "100;GESTORE;MARCHIO;Altro;A;via 1;Milano;MI;45.4;9.2")
            build(p,"prezzo_alle_8",PRICE_HEADER,"101;Gasolio;1.400;1;01/01/2019 07:00:00")
            r=audit(a,p)
            self.assertEqual(r["counts"]["price_rows_without_same_day_registry"],1)
            self.assertEqual(r["days_with_unmatched_station_ids"],1)


    def test_duplicate_header_metadata_is_audited_not_silent(self):
        with tempfile.TemporaryDirectory() as d:
            a=Path(d)/"registry.tar.gz";p=Path(d)/"prices.tar.gz"
            build(a,"anagrafica_impianti_attivi",REGISTRY_HEADER,
                  "100;GESTORE;MARCHIO;Altro;A;via 1;Milano;MI;45.4;9.2")
            build(p,"prezzo_alle_8",PRICE_HEADER,
                  "100;Benzina;1.500;1;01/01/2019 07:00:00", extra_metadata=True)
            result=audit(a,p)
            self.assertEqual(result["counts"]["price_rows_joinable_same_day"],1)
            self.assertEqual(result["nonstandard_price_header_preambles"],{"2019-01-01": 2})


    def test_original_metadata_only_day_reported_as_missing_data(self):
        with tempfile.TemporaryDirectory() as d:
            registry=Path(d)/"registry.tar.gz"
            price=Path(d)/"price.tar.gz"
            build(registry, "anagrafica_impianti_attivi", REGISTRY_HEADER,
                  "100;GESTORE;MARCHIO;Altro;A;via 1;Milano;MI;45.4;9.2")
            raw = ("Estrazione del 2019-01-01\n" * 20).encode("utf-8")
            with tarfile.open(price,"w:gz") as tar:
                member=tarfile.TarInfo("ftproot/prezzo_alle_8-20190101.csv")
                member.size=len(raw)
                tar.addfile(member,io.BytesIO(raw))
            result=audit(registry,price)
            self.assertEqual(result["counts"]["price_daily_files"],1)
            self.assertEqual(result["counts"]["price_metadata_only_files"],1)
            self.assertEqual(result["price_days_without_usable_records"],["2019-01-01"])
            self.assertEqual(result["counts"].get("price_rows",0),0)
            self.assertEqual(
                result["unparseable_price_members"]["2019-01-01"]["repeated_extraction_metadata_lines"],20)


    def test_metadata_only_and_valid_same_day_registry_are_preserved_and_audited(self):
        with tempfile.TemporaryDirectory() as d:
            registry=Path(d)/"registry.tar.gz"
            price=Path(d)/"prices.tar.gz"
            day="2019-01-01"
            with tarfile.open(registry,"w:gz") as tar:
                name="ftproot/anagrafica_impianti_attivi-20190101.csv"
                for body in (
                    "Estrazione del 2019-01-01\n" * 5,
                    "Estrazione del 2019-01-01\n"+";".join(REGISTRY_HEADER)+
                    "\n100;TEST;Q8;Altro;A;via 1;Milano;MI;45.4;9.2\n",
                ):
                    data=body.encode("utf-8")
                    member=tarfile.TarInfo(name)
                    member.size=len(data)
                    tar.addfile(member,io.BytesIO(data))
            build(price,"prezzo_alle_8",PRICE_HEADER,
                  "100;Benzina;1.500;1;01/01/2019 07:00:00")
            r=audit(registry,price)
            self.assertEqual(r["counts"]["registry_tar_csv_members"],2)
            self.assertEqual(r["counts"]["registry_daily_files"],1)
            self.assertEqual(r["counts"]["registry_metadata_only_files"],1)
            self.assertEqual(r["counts"]["registry_rows"],1)
            self.assertEqual(r["counts"]["price_rows_joinable_same_day"],1)
            entries=r["duplicate_registry_daily_tar_entries"]["2019-01-01"]
            self.assertEqual([e["data_status"] for e in entries],
                             ["metadata_only","csv_header_present"])
            self.assertEqual(r["registry_days_without_usable_records"],[])

    def test_two_populated_duplicate_dates_fail_closed(self):
        with tempfile.TemporaryDirectory() as d:
            registry=Path(d)/"registry.tar.gz"
            price=Path(d)/"prices.tar.gz"
            body=("Estrazione del 2019-01-01\n"+";".join(REGISTRY_HEADER)+
                  "\n100;TEST;Q8;Altro;A;via 1;Milano;MI;45.4;9.2\n").encode()
            with tarfile.open(registry,"w:gz") as tar:
                for i in range(2):
                    content=body.replace(b"TEST", b"OTHER") if i else body
                    member=tarfile.TarInfo("ftproot/anagrafica_impianti_attivi-20190101.csv")
                    member.size=len(content)
                    tar.addfile(member,io.BytesIO(content))
            build(price,"prezzo_alle_8",PRICE_HEADER,
                  "100;Gasolio;1.400;1;01/01/2019 07:00:00")
            with self.assertRaisesRegex(ValueError,"Ambiguous duplicate USABLE"):
                audit(registry,price)


    def test_two_byte_identical_usable_daily_price_members_count_once(self):
        with tempfile.TemporaryDirectory() as d:
            registry=Path(d)/"registry.tar.gz"
            prices=Path(d)/"prices.tar.gz"
            build(registry, "anagrafica_impianti_attivi", REGISTRY_HEADER,
                  "100;TEST;Q8;Altro;A;via 1;Milano;MI;45.4;9.2")
            body=("Estrazione del 2019-01-01\n"+";".join(PRICE_HEADER)+
                  "\n100;Benzina;1.500;1;01/01/2019 07:00:00\n").encode("utf-8")
            with tarfile.open(prices,"w:gz") as t:
                for _ in range(2):
                    member=tarfile.TarInfo("ftproot/prezzo_alle_8-20190101.csv")
                    member.size=len(body)
                    t.addfile(member,io.BytesIO(body))
            r=audit(registry,prices)
            self.assertEqual(r["counts"]["price_rows"],1)
            self.assertEqual(r["counts"]["duplicate_identical_price_source_members"],1)
            self.assertEqual(r["counts"]["price_daily_files"],1)
            self.assertEqual(r["counts"]["price_tar_csv_members"],2)
            entries=r["duplicate_price_daily_tar_entries"]["2019-01-01"]
            self.assertEqual(entries[0]["csv_sha256"],entries[1]["csv_sha256"])

if __name__=="__main__":
    unittest.main()
