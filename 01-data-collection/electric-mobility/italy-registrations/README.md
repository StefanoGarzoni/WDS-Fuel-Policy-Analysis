# UNRAE Italian registration reports

[Project](../../../README.md) · [Phase 01](../../README.md) · [Electric Mobility](../README.md)

**S02 · Catalogued (2026-11-26).** S03 acquisition in progress: frozen base archive received and verified; targeted recovery and rights review pending.

## Sources and scope

| Source | Intended scope |
| --- | --- |
| [Historical archive](https://www.unrae.it/pubblicazioni/sintesi-statistica/5108/dati-storici) | Related monthly market structure publications, listed from December 2012; archive advertised 2000–2025 |
| [Monthly registrations](https://www.unrae.it/dati-statistici/immatricolazioni/tag/2026) | Latest passenger-car market structure, through October 2026 |
| [Annual summaries](https://www.unrae.it/pubblicazioni/sintesi-statistica) / [historical list](https://www.unrae.it/dati-statistici/dati-storici) | Annual powertrain tables, identified from 2000 |
| [2013 Book](https://unrae.it/files/Book_UNRAE_2013_1.pdf) / [2025 Book](https://unrae.it/files/Book_UNRAE_2025_69a1881ec0b09.pdf) | Annual total market history identified from 1978; earlier availability remains open |

All available original relevant periods and publication vintages; not just 2019–2025. Actual coverage awaits PDF profiling. No bulk machine-readable UNRAE archive verified. Public access is not an open redistribution license: review terms and permissions before publishing originals/derivatives.

## Acquisition

[acquire_unrae.py](acquire_unrae.py) discovers targeted article links from official indexes, downloads PDF attachments and retains HTML, URL, retrieval time, SHA-256, failures and month hints in a single ZIP. PDF hashes deduplicate physical files, not publication identities. It is an acquisition helper, not proof of complete coverage or normalization. Run outside Git:

```powershell
python 01-data-collection/electric-mobility/italy-registrations/acquire_unrae.py --out "$HOME/Downloads/WDS_UNRAE_originals"
```

## Acquisition evidence and recovery

Base archive `WDS_UNRAE_20261126_153548.zip`: SHA-256 `d20d4cb0ffca45762469e94d1a59987786a86c9c564138273e0ae1e2b44ed21f`; ZIP CRC and all 406 manifest references verified. 192 unique PDFs, 3,547 pages; 153/167 monthly publication hints have an acquired document with a detectable powertrain section. This is not a completed cell census. [Acquisition review](ACQUISITION_REVIEW.md).

[recover_unrae.py](recover_unrae.py) retries failed article URLs with Unicode path encoding, adds official January–September 2026 article references and the 2023 annual report PDF, archives a separate recovery bundle, and references existing PDF hashes instead of duplicating their bytes. Originals remain local; no redistribution authorization established.

First recovery ZIP verified: SHA-256 `bfd40abe2be8b8118d98fb11f902680a731cd67e55b4c7791ccb67eacae7820a`, 31 manifest references, 8 new unique PDFs. Seven monthly publication hints recovered (2012-12–2013-04, 2026-01 and 2026-09); 2023 annual report also recovered. Current document-level coverage 160/167 months. [recover_unrae_mobile_pdfs.py](recover_unrae_mobile_pdfs.py) retries the seven remaining official mobile PDF paths via the main and apex hosts, based on the frozen recovery manifest. Main-host success not yet verified.

## Candidate data model

Source ID `ELECTRIC_MOBILITY__ITALY_REGISTRATIONS`. Preserve original report SHA, printed row/column and publication date, vehicle scope, powertrain hierarchy, period and metric (month, YTD, annual, count, share, YoY). Keep original and prior-year/revised observations distinct; do not convert annual totals into monthly facts. Reuse `wds.ev_registrations` only for compatible facts after S04 profiling; other printed measures may need a source-specific evidence table. [ER](../../database/ER.md) · [source catalog](../../database/source_catalog.csv).

Cross-check monthly and annual totals, reported shares, rounding and revisions, including [Ember Italy October 2026 discrepancy](../ev-registrations/DISCREPANCIES.md). No SQL evidence or deployment claimed. [Discrepancies](DISCREPANCIES.md).
