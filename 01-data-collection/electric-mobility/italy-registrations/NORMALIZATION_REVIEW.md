# UNRAE selected-corpus normalization review — 2026-11-26

**Historical S06 checkpoint (superseded by [S09 certificate](CERTIFICATION.md)).** Source checks and two extraction/normalization replays passed; real SQL and repository code integration pending.

| Family | Cells |
| --- | ---: |
| Indexed monthly reports (167 months; 276 tables) | 36,675 |
| 14 legacy reports | 1,120 |
| 18 annual summary vintages | 8,830 |
| 18 historical market vintages (1928–2025) | 4,130 |
| Total | 50,755 |

All four archive hashes pinned in [acquisition review](ACQUISITION_REVIEW.md). 50,011 nonblank token/coordinate matches; 744 blank positions; no reused physical words. 49,541 numeric, 469 dashes, 1 printed source error. 199 used PDFs / 326 pages; 177 unique official article publication dates, 22 not verified. 221 PDFs acquired, including books and ancillary PDFs outside this selected extraction; completeness of all relevant tables in the remaining PDFs is not established. 21 legacy publication hints unresolved. Historical grouped gap 1943–1945 retained; 70 core year/metric groups vary by vintage.

## Arithmetic review

| Check | Checks | Exceptions |
| --- | ---: | ---: |
| Monthly market components (complete/partial) | 1,092 / 26 | 6 one-unit legacy residuals |
| Monthly shares | 14,760 | 222 |
| Monthly changes | 7,163 | 20 |
| Annual share checks | 3,822 | 31 |
| Historical foreign share checks | 468 | 0 |
| Annual component and total reconciliation | 540 | 0 |

80 additional annual shares without usable numerator/denominator flagged. All source tokens preserved; no corrections. Physical token equality is not proof of exhaustive table selection or all semantics. Use scope and vintage explicitly; recompute analytical shares from compatible counts if appropriate, not as corrections to originals. See [discrepancies](DISCREPANCIES.md).

## Frozen local outputs

| Export | Rows | SHA-256 |
| --- | ---: | --- |
| unrae_cells.csv | 50,755 | `d2fecd4fa8e7f860606a7c176780b1a3ff061fa1aec2588f3efb7f117c3a90a8` |
| unrae_snapshots.csv | 199 | `87448c5a87fea620af12b9d03698f2d42bc39d6dd3c4434e3e76072f7a03355f` |

Both hashes identical after second extraction and normalization replay. PyMuPDF 1.26.7. Code-only local handoff `WDS_UNRAE_S06_SQL_HANDOFF.zip`, SHA-256 `08430afc2dbed823897bdf43c8ac8701802282ade660e7fee9e4f62344e51955`. No raw or complete derived CSV included. Python preflight passed 50,755 cells / 199 snapshots / 464 expected view rows / 40 exact 2026 Ember matches. Candidate DDL preserves physical cell grain; compatible view restricts source labels. Real SQL Server 2022 test requires owner local Docker/ODBC 18 and the four original archives. Planned full-field equality, zero reimports, lineage, view equality, 2026 Ember and MASE comparisons, mutation rollback. Original archives and exports remain local pending reuse rights; no new CI or persistent DB. The code and aggregate evidence may be staged on a separate work branch after real SQL execution. No S09 claimed.

R1 real SQL test subsequently passed; independent replay matched both frozen export hashes. See [certificate](CERTIFICATION.md) and [gap recovery](gap-recovery/README.md). The prior pending-test statements describe the historical checkpoint.
