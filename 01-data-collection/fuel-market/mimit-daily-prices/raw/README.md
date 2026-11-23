# MIMIT original live daily source snapshot, immutable

**Uploaded and audited successfully** for both original files on reference/extraction date **2026-11-22**. Source bytes are not normalized or corrected here.

| File | SHA-256 (original uploaded bytes) |
| --- | --- |
| `prezzo_alle_8.csv` | `45bf4e59513f52e2cd2faf6e2c2f1cce9ecba7522ab6dd667a2eb4fc4f87664c` |
| `anagrafica_impianti_attivi.csv` | `88aa720926d15ba0734ea67f5efb198c17ab2b3a250da3393b7f9ee90048514e` |

Official primary data page: https://www.mimit.gov.it/it/open-data/elenco-dataset/carburanti-prezzi-praticati-e-anagrafica-degli-impianti

Source download endpoints:
- https://www.mimit.gov.it/images/exportCSV/prezzo_alle_8.csv
- https://www.mimit.gov.it/images/exportCSV/anagrafica_impianti_attivi.csv

**Actual provenance:** originals manually acquired and uploaded by the repository owner because the ministerial HTTPS downloads timed out from GitHub Actions. The 2026-11-22 original dates, official-source file shape and exact uploaded byte fingerprints were checked by CI, but a second independent HTTPS re-download was unavailable. [Full certification and restrictions](../CERTIFICATION.md).

**Do not overwrite the 2026-11-22 originals.** For new daily acquisitions, preserve each separate two-file original pair in a **dated subdirectory** under `raw/vintages/YYYY-MM-DD/` based on the source's first-line `Estrazione del YYYY-MM-DD`, with SHA-256, UTC acquisition timestamp and official direct URLs logged. Re-downloads of the *same* source-extraction date with differing hashes must be quarantined as revisions and never silently replace certified bytes. The historical 2015–2026 quarterly MIMIT originals already exist in GitHub Releases and are managed separately.

This current feed is *not* a bulk historical source. Completing one daily S09 version cannot fill missing days or certify the separate full historical price/registry datasets.
