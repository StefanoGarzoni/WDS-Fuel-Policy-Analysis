"""Regression fixtures for exact delimiter reconstruction of malformed MIMIT source rows."""
import tempfile,unittest
from pathlib import Path
from decimal import Decimal
from normalize_daily import normalize_registry_row,parse_decimal_geo,process,RECON_RULE

class CurrentMIMITTests(unittest.TestCase):
    def test_exact_twice_split_website(self):
        raw=("40820","STOIL SIMPLE "," gestori.prezzibenzina.it","Pompe Bianche",
             "Stradale","STOIL SIMPLE "," gestori.prezzibenzina.it",
             "VIA CORSO","ALESSANDRIA","AL","44.9","8.7")
        fixed,rule=normalize_registry_row(list(raw))
        self.assertEqual(len(fixed),10)
        self.assertEqual("|".join(fixed),"|".join(raw))
        self.assertEqual(rule,RECON_RULE)
        self.assertEqual(fixed[1],"STOIL SIMPLE | gestori.prezzibenzina.it")
        self.assertEqual(fixed[4],"STOIL SIMPLE | gestori.prezzibenzina.it")
    def test_empty_fragment_and_vendor_extra_delimiter_preserved_exact(self):
        raw=("32772","STAROIL - ANZIO","Pompe Bianche","Stradale",
             "STAROIL - ANZIO ",""," gestori.prezzibenzina.it",
             "VIA NETTUNENSE KM. 34,750","ANZIO","RM","41.47366181263028","12.625812292098999")
        fixed,rule=normalize_registry_row(list(raw))
        self.assertEqual(rule,RECON_RULE)
        self.assertEqual(len(fixed),10)
        self.assertEqual(fixed[4],"STAROIL - ANZIO || gestori.prezzibenzina.it")
        self.assertEqual("|".join(fixed),"|".join(raw))
    def test_non_vendor_ambiguous_pipe_fails(self):
        raw=["10","MANAGER","Brand","Stradale","NAME","random","extra",
             "ADDR","COMUNE","BS","45.5","10.3"]
        with self.assertRaisesRegex(ValueError,"Unresolved"):
            normalize_registry_row(raw)
    def test_coordinate_is_derived_original_text_kept_separately(self):
        value,rounded,invalid=parse_decimal_geo("37.3889509274457059",Decimal(-90),Decimal(90))
        self.assertTrue(rounded)
        self.assertFalse(invalid)
        self.assertEqual(value,"37.388950927445706")
        self.assertEqual(parse_decimal_geo("",Decimal(-90),Decimal(90)),("",False,True))
    def test_real_original_source_all_rows_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            qa=process(Path(tmp))
            self.assertEqual(qa["original_price_rows"],92833)
            self.assertEqual(qa["original_registry_rows"],23977)
            self.assertEqual(qa["source_registry_pipe_reconstructions"],115)
            self.assertEqual(qa["same_day_price_station_ids_without_registry"],0)
            self.assertEqual(qa["unrepairable_registry_source_rows"],0)

if __name__=="__main__":
    unittest.main()
