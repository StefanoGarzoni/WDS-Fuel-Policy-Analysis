"""Tests using small synthetic immutable TAR inputs, no source fabrication claims."""
import gzip,hashlib,io,json,tarfile,tempfile,unittest
from pathlib import Path
from normalize_registry_quarter import emit,geo
from decimal import Decimal
class S06Tests(unittest.TestCase):
    def test_full_source_row_conservation_and_idempotent_gzip(self):
        with tempfile.TemporaryDirectory() as root:
            d=Path(root)
            archive=d/"source.tar.gz"
            payload=("Estrazione del 2026-04-01\n"+
                "idImpianto|Gestore|Bandiera|Tipo Impianto|Nome Impianto|Indirizzo|Comune|Provincia|Latitudine|Longitudine\n"+
                "1|Manager|Brand|Stradale|N|A|Brescia|BS|45.500000000000000|10.200000000000000\n"+
                "1|Manager|Brand|Stradale|N|A|Brescia|BS|45.500000000000000|10.200000000000000\n"+
                "2|Manager|Brand|Stradale|N|A|Brescia|BS|wrong|10.2\n"+
                "3|Manager|Brand|Stradale|N|A|Brescia|BS|45.4|10.2|extra\n").encode()
            with tarfile.open(archive,"w:gz") as tf:
                m=tarfile.TarInfo("anagrafica_impianti_attivi-20260401.csv");m.size=len(payload)
                tf.addfile(m,io.BytesIO(payload))
            pin=hashlib.sha256(archive.read_bytes()).hexdigest()
            def go(suffix):
                return emit(archive,pin,d/f"{suffix}.csv.gz",d/f"{suffix}.json",d/f"{suffix}.ledger.gz")
            a=go("a");b=go("b")
            self.assertEqual(a["counts"]["source_rows"],4)
            self.assertEqual(a["counts"]["normalized_rows"],2)
            self.assertEqual(a["counts"]["duplicate_exact_rows"],1)
            self.assertEqual(a["counts"]["quarantined_rows"],1)
            self.assertEqual(a["normalized_csv_sha256"],b["normalized_csv_sha256"])
            with gzip.open(d/"a.csv.gz","rt") as f:self.assertEqual(len(f.readlines()),3)
            with gzip.open(d/"a.ledger.gz","rt") as f:self.assertEqual(len(f.readlines()),2)
    def test_original_manager_over_300_characters_kept_without_truncation(self):
        with tempfile.TemporaryDirectory() as root:
            d=Path(root); archive=d/"source.tar.gz"
            manager="A"*540
            row=("Estrazione del 2015-01-01\n"+
                 "idImpianto;Gestore;Bandiera;Tipo Impianto;Nome Impianto;Indirizzo;Comune;Provincia;Latitudine;Longitudine\n"+
                 f"1;{manager};Brand;Stradale;N;Street;Brescia;BS;45.5;10.2\n").encode()
            with tarfile.open(archive,"w:gz") as tf:
                m=tarfile.TarInfo("anagrafica_impianti_attivi-20150101.csv")
                m.size=len(row);tf.addfile(m,io.BytesIO(row))
            pin=hashlib.sha256(archive.read_bytes()).hexdigest()
            qa=emit(archive,pin,d/"norm.gz",d/"qa.json",d/"ledger.gz")
            self.assertEqual(qa["max_source_field_length"]["source_manager"],540)
            with gzip.open(d/"norm.gz","rt") as f:
                self.assertIn(manager,f.read())
    def test_geo_not_replaced_by_future_data(self):
        self.assertEqual(geo("999",Decimal(35),Decimal(49))[1],True)
        self.assertEqual(geo("45.23456789012345678",Decimal(35),Decimal(49))[2],True)
if __name__=="__main__":unittest.main()
