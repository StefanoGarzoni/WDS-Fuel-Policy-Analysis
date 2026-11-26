# UNRAE Italian registration reports

[Project](../../../README.md) · [Phase 01](../../README.md) · [Electric Mobility](../README.md)

**S05 source checks complete for the selected frozen corpus; S06 candidate locally reproduced (2026-11-26).** SQL execution, repository integration, historical scope/redistribution review and S09 pending.

## Sources and scope

| Source | Intended scope |
| --- | --- |
| [Historical archive](https://www.unrae.it/pubblicazioni/sintesi-statistica/5108/dati-storici) | Related monthly market structure publications, listed from December 2012; archive advertised 2000–2025 |
| [Monthly registrations](https://www.unrae.it/dati-statistici/immatricolazioni/tag/2026) | Latest passenger-car market structure, through October 2026 |
| [Annual summaries](https://www.unrae.it/pubblicazioni/sintesi-statistica) / [historical list](https://www.unrae.it/dati-statistici/dati-storici) | Annual powertrain tables, identified from 2000 |
| [2013 Book](https://unrae.it/files/Book_UNRAE_2013_1.pdf) / [2025 Book](https://unrae.it/files/Book_UNRAE_2025_69a1881ec0b09.pdf) | Annual total passenger-car market from 1928 in the 2025 statistical summary; 1943–1945 collectively missing. |

Preserve relevant original periods and publication vintages, not just 2019–2025. Frozen scope: 167 consecutive indexed monthly publications (2012-12–2026-10), 14 additional legacy reports (25 observation-month hints including comparison years), 18 annual-summary tables and 18 historical-market tables. No bulk machine-readable UNRAE archive verified. Public access is not an open redistribution license: review terms and permissions before publishing originals/derivatives.

## Acquisition

[acquire_unrae.py](acquire_unrae.py) discovers targeted article links from official indexes, downloads PDF attachments and retains HTML, URL, retrieval time, SHA-256, failures and month hints in a single ZIP. PDF hashes deduplicate physical files, not publication identities. It is an acquisition helper, not proof of complete coverage or normalization. Run outside Git:

```powershell
python 01-data-collection/electric-mobility/italy-registrations/acquire_unrae.py --out "$HOME/Downloads/WDS_UNRAE_originals"
```

## Acquisition evidence and recovery

Base archive `WDS_UNRAE_20261126_153548.zip`: SHA-256 `d20d4cb0ffca45762469e94d1a59987786a86c9c564138273e0ae1e2b44ed21f`; ZIP CRC and all 406 manifest references verified. 192 unique PDFs, 3,547 pages; 153/167 monthly publication hints have an acquired document with a detectable powertrain section. This is not a completed cell census. [Acquisition review](ACQUISITION_REVIEW.md).

[recover_unrae.py](recover_unrae.py) retries failed article URLs with Unicode path encoding, adds official January–September 2026 article references and the 2023 annual report PDF, archives a separate recovery bundle, and references existing PDF hashes instead of duplicating their bytes. Originals remain local; no redistribution authorization established.

First recovery ZIP verified: SHA-256 `bfd40abe2be8b8118d98fb11f902680a731cd67e55b4c7791ccb67eacae7820a`, 31 manifest references, 8 new unique PDFs. Seven monthly publication hints recovered (2012-12–2013-04, 2026-01 and 2026-09); 2023 annual report also recovered. Document-level coverage after first recovery was 160/167 months. [recover_unrae_mobile_pdfs.py](recover_unrae_mobile_pdfs.py) retries the seven remaining official mobile PDF paths via the main and apex hosts, based on the frozen recovery manifest. Main-host retry succeeded for all seven.

Final recovery SHA-256 `3ea06cb934a6eb51250063d4c3fe5643e369c9840611022548388f5d51f57b27`: 7 new PDFs; all three archives verified, 207 distinct PDFs, 3,701 pages, 444 manifest references. All 167 indexed monthly publication hints (2012-12–2026-10) have a powertrain section. [Profiling review](PROFILING_REVIEW.md) records preliminary monthly and annual extraction and Ember reconciliation.

An [April 2011 official PDF](https://unrae.it/files/apr11_strut_merc.pdf) exists outside the indexed interval. [Legacy probe](recover_unrae_legacy.py) tests bounded filename candidates for 2010-01–2012-11; no earlier exhaustive coverage claim. The reviewer cannot fetch original PDFs (DNS). Keep downloaded originals local pending reuse-rights review.

Legacy archive SHA-256 `0d4387846b6626b156b13946c4c2a2015ddd6f6e479c2a00bc2e9d47f1c33ca1`: 14 verified single-page monthly reports; 21/35 filename-probed publication months unresolved, no absence claim. Across four archives: 221 PDFs, 3,715 pages. [Acquisition review](ACQUISITION_REVIEW.md).

## Normalization and candidate SQL

| Artifact / property | Status |
| --- | --- |
| Source cells | 50,755: 49,541 numeric; 469 dashes; 744 blanks; 1 printed source error |
| Provenance | 199 PDFs used, 326 pages; exact physical token checks 50,011; 177 verified article publication dates, 22 unknown |
| Local exports | `unrae_cells.csv`, `unrae_snapshots.csv`; both reproduced with identical SHA-256 |
| Source ID | `ELECTRIC_MOBILITY__ITALY_REGISTRATIONS` |
| Candidate tables | `wds.unrae_report_snapshots`, `wds.unrae_registration_observations` |
| Candidate view | `wds.v_unrae_monthly_ev_counts` (464 expected source-aware rows; 40 exact Jan–Oct 2026 Ember matches) |

Source-native long cells retain PDF/page/table/row/column, original token, nullable exact numeric, dates and comparison period, scope, parent/category hierarchy and quality flag. An explicit view projects only verified compatible labels for cross-provider analysis. Do not force PDF cells or revised YTD into Ember's wide table or collapse vintages. [ER](../../database/ER.md) · [source catalog](../../database/source_catalog.csv).

[Normalization review](NORMALIZATION_REVIEW.md) records hashes, limitations and planned real SQL test. No source PDFs or complete derived CSVs committed while redistribution permission remains unverified; local originals and replay are required. The code-only handoff is not yet in the repository. No permanent database or S09 claim.
