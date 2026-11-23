import csv,gzip,hashlib,io,json,tarfile,tempfile,unittest
from pathlib import Path
from normalize_full_original_price_quarter import create,SQL_COLUMNS
class OriginalPriceS06Tests(unittest.TestCase):
 def test_lossless_all_labels_corruption_quarantine_and_deterministic_gzip(self):
    with tempfile.TemporaryDirectory() as path:
      root=Path(path);archive=root/"original.tar.gz"
      content=("Estrazione del 2022-12-27\n"
          "idImpianto;descCarburante;prezzo;isSelf;dtComu\n"
          "1;Benzina;1.769;0;15/12/2022 17:42:31\n"
          "2;Unusual Future Fuel;2.345;1;25/12/2022 11:04:09\n"
          "3;Gasolio;0.000;1;\n"
          "3;Gasolio;0.000;1;\n"
          "4;Benzina;1.2345;0;\n"
          "idImpianto;descCarburante;prezzo;isSelf;dtComu\n").encode()
      with tarfile.open(archive,"w:gz") as tf:
        info=tarfile.TarInfo("prezzo_alle_8-20221227.csv")
        info.size=len(content)
        tf.addfile(info,io.BytesIO(content))
      sha=hashlib.sha256(archive.read_bytes()).hexdigest()
      a=create(archive,sha,root/"one.csv.gz",root/"one.json",root/"one.errors.gz")
      b=create(archive,sha,root/"two.csv.gz",root/"two.json",root/"two.errors.gz")
      self.assertEqual(a["counts"]["original_source_rows"],6)
      self.assertEqual(a["counts"]["normalized_source_rows"],3)
      self.assertEqual(a["counts"]["source_rows_quarantined"],2)
      self.assertEqual(a["counts"]["identical_duplicate_source_price_rows"],1)
      self.assertEqual(a["counts"]["unknown_type_unclassified_original_rows"],1)
      self.assertEqual(a["normalized_full_fuel_csv_sha256"],b["normalized_full_fuel_csv_sha256"])
      with gzip.open(root/"one.csv.gz","rt") as f:
        data=list(csv.DictReader(f))
        self.assertEqual(len(data),3)
        commercial=next(x for x in data if x["source_fuel_label"]=="Unusual Future Fuel")
        self.assertEqual(commercial["fuel_type"],"")
        self.assertEqual(commercial["price_unit"],"")
        self.assertEqual(commercial["raw_original_price_text"],"2.345")
      with gzip.open(root/"one.errors.gz","rt") as f:self.assertEqual(len(f.readlines()),3)
if __name__=="__main__":unittest.main()
