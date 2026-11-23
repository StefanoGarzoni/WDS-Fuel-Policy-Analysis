"""Synthetic source structure regressions. Original archive tests run in CI separately."""
import unittest
from s05_validate_recovery import recover
class SourceRepairTests(unittest.TestCase):
    def test_old_unquoted_address_semicolon(self):
        row=["16246","Manager","Tamoil","Altro","Station","ex s.s. 100 km","70010","SAMMICHELE DI BARI","BA","40.8873193","16.9489167"]
        result,rule,lossless=recover(row,";")
        self.assertEqual((result[5],rule,lossless),("ex s.s. 100 km;70010","exact_unquoted_address_semicolon",True))
    def test_split_html_entity_is_in_address(self):
        row=["1","M","B","Stradale","N","VIA D&#039","ANCONA","C","AN","43.2","13.1"]
        value,rule,rev=recover(row,";")
        self.assertEqual((value[5],rule,rev),("VIA D&#039;ANCONA","exact_unquoted_address_semicolon",True))
    def test_split_vendor_literal_on_name(self):
        row=["1","M","B","Stradale","SANTORO PETROLI - FIUMARA "," gestori.prezzibenzina.it",
             "CONTRADA FIUMARA","CARIFE","AV","41.01","15.18"]
        value,rule,rev=recover(row,"|")
        self.assertEqual((value[4],rule,rev),("SANTORO PETROLI - FIUMARA | gestori.prezzibenzina.it","exact_vendor_literal_pipe_name",True))
    def test_2025_explicit_extra_empty_field_audited(self):
        row=["1","METIS","","Agip Eni","Stradale","Station","Street","FONTEVIVO","PR","44.8","10.2"]
        v,rule,rev=recover(row,";")
        self.assertEqual((v[2],v[3],rule,rev),("Agip Eni","Stradale","explicit_extra_empty_after_manager",False))
    def test_double_vendor_original_manager_and_name(self):
        source=["54386","PRADELLI - MONTEOMBRARO "," gestori.prezzibenzina.it",
                "Pompe Bianche","Stradale","PRADELLI - MONTEOMBRARO ",
                " gestori.prezzibenzina.it","Via dei Martiri 255 41059",
                "ZOCCA","MO","44.37912317059676","11.004677838023897"]
        result,rule,reversible=recover(source,"|")
        self.assertEqual(rule,"exact_vendor_literal_pipe_manager_and_name")
        self.assertTrue(reversible)
        self.assertEqual(len(result),10)
        self.assertEqual("|".join(result),"|".join(source))
        self.assertEqual(result[1],"PRADELLI - MONTEOMBRARO | gestori.prezzibenzina.it")
        self.assertEqual(result[4],"PRADELLI - MONTEOMBRARO | gestori.prezzibenzina.it")
    def test_original_2026_q2_alternate_manager_vendor(self):
        source=["24344","START SERVICE - FOMBIO "," BENZINA.IT","Pompe Bianche",
                "Stradale","START SERVICE - FOMBIO "," gestori.prezzibenzina.it",
                "VIA BOCCASERIO 1 26861","FOMBIO","LO","45.14897884834186",
                "9.697519249026513"]
        row,rule,reversible=recover(source,"|")
        self.assertIsNotNone(row)
        self.assertEqual(rule,"exact_vendor_literal_pipe_manager_and_name")
        self.assertTrue(reversible)
        self.assertEqual("|".join(row),"|".join(source))
        self.assertEqual(row[1],"START SERVICE - FOMBIO | BENZINA.IT")
        self.assertEqual(row[4],"START SERVICE - FOMBIO | gestori.prezzibenzina.it")
    def test_ambiguous_source_refused(self):
        row=["1","M","extra","B","Stradale","N","Street","City","PR","44.8","10.2"]
        self.assertIsNone(recover(row,";")[0])
    def test_original_non_numeric_id_refused(self):
        row=["not-id","M","B","Stradale","N","Street","City","PR","44.8","10.2"]
        self.assertIsNone(recover(row,";")[0])
    def test_unchanged_original_provenance(self):
        row=["1","M","B","Stradale","N","Street","City","PR","44.8","10.2"]
        self.assertEqual(recover(row,";"),(row,"source_complete",True))
if __name__=="__main__":unittest.main()
