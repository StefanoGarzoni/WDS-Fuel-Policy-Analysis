# S05 — Quality and verification (2026-12-01)

Reproduce: `python -B -m unittest -v test_local_emission_zones` (needs `pdftotext`). Result on 2026-12-01: **15 tests, all pass** ([machine summary](S05_QA_REPORT.json)).

| Check | Result |
| --- | --- |
| Raw integrity | 47 stored files match manifest SHA-256 and size; no unlisted file |
| Duplicates | Restriction IDs and natural keys, condition keys, list positions and (province, name) are unique |
| Dates | Five enacted dates match the printed session date; three annex starts and both "from BURL publication" clauses found in the text |
| Evidence | Each annex row's printed label is on its cited PDF page (or continues on the next); restated and postponement rows are on their cited pages. A first run failed because two page numbers had been typed from printed numbering; pages are now computed |
| Copy consistency | Annex 1 of DGR 2634: standalone and bundled copies give identical text |
| Cross-version | The 16 non-Euro-5 regimes (category, fuel, class, area, days flag, hours, season) are identical in 1008, 2634 and 6846 |
| Arithmetic | 4843 category dates equal the 2634 dates plus one year, as 4843 states |
| FAQ (separate regional document) | Agrees on the 2024-04-01 start for gas Euro 0/1 and on the 2027-10-01 postponement |
| Completeness of extraction | Condition sections concatenate back to the whole annex body from section A, with nothing lost |
| Municipality lists | 207 + 353 rows, no overlap; printed position 280 absent (LEZ-012) |
| Gaps and conflicts | LEZ-001 to LEZ-013 in the [register](../DISCREPANCIES.md) |

**Limits.** The transcription and this review were done by one AI agent; there is no independent human review. Automatic checks tie each class label to its page, the area code to its section B bullet, and the A1 hours and season to the sentence preceding the label; vehicle-category and fuel codes are the transcriber's reading. All sources are from one publisher, so the cross-checks are internal consistency, not independent confirmation. Outlier tests do not apply (no measurements). No enforcement or compliance data was acquired.
