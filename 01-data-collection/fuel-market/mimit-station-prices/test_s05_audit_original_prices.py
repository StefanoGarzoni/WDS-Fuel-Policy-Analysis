import unittest
from decimal import Decimal
from s05_audit_original_prices import classify,parse_original_communication,audit
class OriginalSourceTests(unittest.TestCase):
    def test_standard(self):
        self.assertEqual(classify(["123","Benzina","1.769","0","15/12/2022 17:42:31"])[0],"valid_source_price")
    def test_nonstandard_retained(self):
        self.assertEqual(classify(["123","Commercial Label","1.769","1",""])[0],"valid_source_price")
    def test_corrupted_nul(self):
        self.assertEqual(classify(["55220","Benzina","1."+chr(0)*5])[0],"malformed_source_field_count")
    def test_intrusive_header_not_price(self):
        self.assertEqual(classify(["idImpianto","descCarburante","prezzo","isSelf","dtComu"])[0],"invalid_original_station_id")
    def test_never_round_source_price(self):
        self.assertEqual(classify(["1","Benzina","1.2345","1",""])[0],"unrepresentable_original_price_precision")
    def test_valid_date_only(self):
        self.assertEqual(classify(["3516","Benzina","1.555","0","13/10/2012"])[0],"valid_source_price")
        self.assertEqual(parse_original_communication("13/10/2012"),("date_only","2012-10-13"))
    def test_valid_original_iso(self):
        self.assertEqual(classify(["3464","Benzina","2.019","0","2022-12-21 13:30:07"])[0],"valid_source_price")
        self.assertEqual(parse_original_communication("2022-12-21 13:30:07"),("second_iso","2022-12-21 13:30:07"))
    def test_corrupt_tail_is_rejected_from_first_damage(self):
        import tempfile,tarfile,io,hashlib
        from pathlib import Path
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);src=root/"source.tar.gz"
            blob=("Estrazione del 2022-12-27\n"
                 "idImpianto;descCarburante;prezzo;isSelf;dtComu\n"
                 "3464;Benzina;2.009;0;23/12/2022 14:00:09\n"
                 "broken;row;fragment\n"
                 "3464;Benzina;2.014;0;28/12/2022 19:00:07\n").encode()
            with tarfile.open(src,"w:gz") as tar:
                info=tarfile.TarInfo("prezzo_alle_8-20221227.csv")
                info.size=len(blob)
                tar.addfile(info,io.BytesIO(blob))
            pin=hashlib.sha256(src.read_bytes()).hexdigest()
            qa=audit(src,pin,root/"qa.json",root/"ledger.gz")
            self.assertEqual(qa["counts"]["canonical_source_rows"],1)
            self.assertEqual(qa["counts"]["quarantined_original_rows"],2)
            self.assertEqual(qa["counts"]["corrupted_daily_tail_members"],1)
    def test_zero_valid_but_flagged_later(self):
        self.assertEqual(classify(["1","Benzina","0.000","0",""])[1][1],Decimal("0.000"))
if __name__=="__main__":unittest.main()
