# ACI Italian vehicle fleet — S09 certification

**S09 · Analysis Ready, 2026-11-27, defined stock scope.** Reference periods and source-coordinate evidence verified; not a certificate of every acquired attachment, all source semantics, or publication-date availability.

[Sources and usage](README.md) · [Recovery](gap-recovery/README.md) · [Discrepancies](DISCREPANCIES.md) · [Frozen manifest](processed/sql_candidate_manifest.json).

## Verified scope

| Layer | Size |
| --- | ---: |
| Source archive: 124 selected workbooks, 3,969 sheets | 4,194,257 physical rows / 26,801,148 populated or formula cells |
| Source-native count matrices: 2,405 sheets | 3,135,931 rows / 15,576,021 positions (11,338,211 numeric) |
| Typed core | 30,485 positions: 29,927 ACI + 558 ISTAT comparison |
| Source snapshots | 63 |

Historical ACI 45 observation years 1921–2011; overlapping owner national totals continuous 1978–2025. Owner stock 2002–2025; user stock 2025 separate. National fuel note evidence 1995 onward, regional Annuario counts from 1990. Distinct vintages and overlapping layers are not additive. ISTAT tax-paid definition is not PRA stock.

## Immutable originals and exports

| Original (local, exact filename) | SHA-256 |
| --- | --- |
| `WDS_ACI_20261126_205553.zip` | `89ece425a56aa7e5d3bdc4b641189b099aefea51169502be7f0bd9e92753e26e` |
| `WDS_ACI_HISTORICAL_20261127_091626.zip` | `412b4606418ce49291f8619a75b287123589ec027913c828f33ba72dfafe61b1` |
| `WDS_ACI_EARLY_COMPARISON_20261127_093221.zip` | `9ce86cf6be7c4c26283dc59b98763aaddb9766524cbf2993b9f143483751d5b5` |

| Frozen export (local) | SHA-256 |
| --- | --- |
| `aci_matrix_rows.csv.gz` | `6e52aa7c54ea61f3fbe259ff84b8cec5666af963d07b670fb36cca678eab1b58` |
| `aci_sheets.csv` | `6a79adf0346c2cba5ed494f370ea2b1e5e3a7cf69688ff541da531d9e00c01dd` |
| `aci_snapshots_final.csv` | `d61ab832ebaef285a01006821c739d05b42baa2d857a744f52e71ae9a028464e` |
| `aci_source_rows.csv.gz` | `e47bbc80dccbd019683977e8917744894828f03c0cef7247e1bd170d64428371` |
| `aci_vehicle_fleet_final.csv` | `3a33948d573731cd13f395c52431bc96715dd8786eef97310777085c334da91b` |

## Evidence and gates

| Gate | Verified result |
| --- | --- |
| S01–S03 | Official source identification; frozen originals, hash/CRC and recovery evidence |
| S04–S05 | Full selected-workbook inventory, physical source coordinates and 15,576,021 matrix readbacks; 37 arithmetic residuals preserved; 890 national ODS/XLSX comparisons, zero numeric discrepancies |
| S06 | Five frozen exports independently rehashed and preflight rerun; [QA](processed/final_fact_summary.json), [matrix QA](processed/matrix_final_qa.json), [readback](processed/matrix_physical_readback.json) |
| S07 | SQL Server 2022 Developer 16.0.4325.4; 7,364,768 physical rows across six tested tables; exact field checks twice, zero second inserts; lineage and payload checks passed |
| S08 | 26,801,148 source-cell and 15,576,021 matrix-cell view positions; 24 national owner totals, ten historical overlaps, seven annual Ember stock/flow pairs; invalid negative rejected and rolled back |
| S09 | [Owner SQL proof](processed/sql_integration_evidence.json), [independent evidence review](processed/s09_review.json), [candidate commit](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/commit/bf46a2b242fac7b4c68c96bc5fab7d2556c70ad6); canonical 037/038 byte-identical to tested DDL, common 001 differs only by LF/CRLF. [Replay and runner](README.md#replay-and-loading) |

## Usage limits

- Six missing PRA years 1970, 1972–1974, 1976–1977 remain missing; separate ISTAT series supplies tax-paid counts, not replacement PRA observations. Historical territories and fuel categories change; no invented harmonization.
- 30,485 typed core positions include blanks, dashes, whitespace and one negative source count. Counts in source-native matrices require table/period/geography/denominator review before aggregation; not all 26.8 million source cells are facts. 37 matrix residuals and earlier anomalies retained; do not silently correct.
- Acquired flow-support material, additional non-stock tables, OPV export, image-only 2005 note, and further semantic mappings outside scope. Historical note and ISTAT manual transcriptions remain traceable; not independent double transcription. Publication dates unverified, retrospective analysis only.
- Full second original-extraction replay not executed. Reviewer reassembled and revalidated frozen exports and code/evidence, not a second SQL execution. Originals and full exports remain local (retain durably); license applicability for historical/third-party material not asserted. No permanent DB or new CI.

## Additive certificate — 2026-12-02

[Post-S09 closure](gap-recovery/CERTIFICATION_POST_S09.md). Original stock certificate unchanged in scope.
