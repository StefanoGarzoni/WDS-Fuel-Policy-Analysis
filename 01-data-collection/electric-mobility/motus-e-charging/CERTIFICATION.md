# Motus-E territorial charging — S09 certification

**S09 · Analysis Ready (2026-11-29), selected quantitative scope.** Source-labelled retrospective periods only. Ambiguous dates, missing and conflicting observations remain explicit.

[Dataset](README.md) · [Normalization](NORMALIZATION_REVIEW.md) · [Recovery](gap-recovery/README.md) · [Discrepancies](DISCREPANCIES.md).

## Scope

| Layer | Verified count |
| --- | ---: |
| Manifest references / distinct original bytes | 359 / 326 |
| XLSX / sheets / raw populated or formula cells | 12 / 22 / 1,207 |
| Mapped workbook / HTML / PDF / image positions | 792 / 234 / 345 / 286 |
| Selected total positions (numeric / blank) | 1,657 (1,627 / 30) |
| Documents or source sections | 192 |

Seven annual editions (V public summary only), nine PDFs/249 pages retained; 101 distinct images retained. Earliest labelled history September 2019, irregular early dates and 25 quarterly HTML headings September 2020–September 2026. Selected national, regional, city, power and motorway figures. No complete municipal/territorial history or exhaustive PDF transcription claim.

## Frozen version

| Local original | SHA-256 |
| --- | --- |
| `WDS_MOTUS_20261129_151412.zip` | `a047561053e94895a1ae8ac75fe2e363351103a03bfe46676c8befbf19229e76` |
| `WDS_MOTUS_RECOVERY_20261129_160229.zip` | `f68b7a85943ee67a1dd23ba0ff035d1521b75323b3c909ded0d8fe486ea10bea` |

| Local export | SHA-256 |
| --- | --- |
| `motus_annual_headlines.csv` | `88a00fbf8805fc819458f2e64807d6f76b44f1b188159d729944aabf2881e716` |
| `motus_documents.csv` | `9c6eb1d4712ad280810ae868a86a3e27cd9347d6d146cd2f771b746929338eda` |
| `motus_observations.csv` | `814d63d1bb7c1db923b8b8d173dc6be28fabb0fabb46d6d1f32d8e99389260d6` |
| `motus_snapshots.csv` | `13fc93a479a44ea4786e535723009cec234f4719cc7097287c472cf6ece09a6a` |
| `motus_workbook_cells.csv` | `252d3bafe7ff2f77b6eb3696478d870725a31ae24bae4ece522acbb145740684` |

[Frozen contract](processed/sql_candidate_manifest.json) · [Replay](README.md#replay-and-loading) · [Tested candidate](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/commit/10651a7d0bc0cd236e793cc596cbb9c773a89ee6).

## Gates

| Stage | Result |
| --- | --- |
| S01–S03 | Official original-source acquisition, 359/359 references, 58/58 targeted recovery |
| S04–S05 | 1,207 workbook cells preserved; 31/31 workbook sums within tolerance, 8/8 regional column checks, 16/16 power distributions including unknowns; 5 nonzero visual residuals retained |
| S06 | 1,657 unique physical positions; 117 shared decimal projections flagged; original tokens and exact native mapped values retained; independent full replay byte-identical |
| S07 | SQL Server 2022 Developer 16.0.4325.4: 3,382 rows, all fields verified twice, zero second import |
| S08 | 1,657 exact view rows, 762 native numeric positions, 6 annual Motus-E/EAFO/Ember comparison rows and negative constraint rollback |
| S09 | [Owner SQL proof](processed/sql_integration_evidence.json) · [Independent review](processed/s09_review.json): full replay and preflight passed, Git code/QA and DDL hashes matched |

## Use and limits

- Do not sum source vintages, installed and active points, stations, pools or locations. The six annual comparisons verify joins to EAFO and Ember reference values (temporary tables), not equality of different provider counts or a full combined database load.
- Report 2025 headline 73,047 installed / 62,145 active, regional columns sum to one more each. Six HTML conflicts, 30 undated HTML positions, ambiguous early dates, workbook fractional counts and additional residuals preserved.
- Public 2023 summary only; paid full report and XLS excluded; two 404 links, non-exhaustive PDF/figure mapping, incomplete territorial detail and unverified historical publication dates. Manual visual transcriptions not independently repeated; replay checks frozen transcription, not a new reading.
- Both original ZIPs and exports remain local; retain durably. No new network retrieval, blanket redistribution permission, permanent deployment or independent second real SQL run claimed.

## Additive certificate — 2026-12-01

[Post-S09 selected recovery closed](gap-recovery/CERTIFICATION_POST_S09.md), cumulative 1,849 facts / 329 snapshots. This baseline certificate remains immutable in scope; additive evidence and original archive publication are linked separately.
