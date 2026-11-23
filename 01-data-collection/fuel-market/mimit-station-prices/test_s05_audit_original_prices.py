import unittest
from decimal import Decimal
from s05_audit_original_prices import classify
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
    def test_zero_valid_but_flagged_later(self):
        self.assertEqual(classify(["1","Benzina","0.000","0",""])[1][1],Decimal("0.000"))
if __name__=="__main__":unittest.main()
