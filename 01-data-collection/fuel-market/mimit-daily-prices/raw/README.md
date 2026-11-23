# Original MIMIT daily 08:00 CSV snapshots — awaiting first-party files

This folder exists so the project owner can upload the **unmodified original files directly downloaded from MIMIT**. Do not transform, open/resave in Excel, change encoding, rename columns, or normalize delimiters before storing original CSV bytes.

Official live source page:
https://www.mimit.gov.it/it/open-data/elenco-dataset/carburanti-prezzi-praticati-e-anagrafica-degli-impianti

Official source downloads:
- [prezzo_alle_8.csv](https://www.mimit.gov.it/images/exportCSV/prezzo_alle_8.csv)
- [anagrafica_impianti_attivi.csv](https://www.mimit.gov.it/images/exportCSV/anagrafica_impianti_attivi.csv)

Upload both under this `raw/` directory on **branch `work/mimit-daily-current-s09`**, using original filenames. Once present, record each exact byte SHA-256, extract the dates from the *file content* (`Estrazione del YYYY-MM-DD`, which can precede the acquisition date), freeze the source vintage without mutating original bytes, then run S04–S09.

**As of 2026-11-23 this source is BLOCKED at S02:** direct HTTPS download failed in [official probe #45135484757](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45135484757) after five connection timeouts. Independent official host probe [#45135849590](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45135849590) also could not connect. Do not treat a third-party mirror as first-party original or claim S09 until source authenticity and real SQL tests succeed.

The separate 2015–2026 historical MIMIT quarterly price/registry archives remain distinct S04 datasets. Certifying a live single daily source vintage **does not certify** that full historical period.
