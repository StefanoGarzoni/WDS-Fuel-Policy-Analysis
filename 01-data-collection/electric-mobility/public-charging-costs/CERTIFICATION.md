# MIMIT public charging — S09 certification

**S09 · Analysis Ready (2026-11-29), selected extraction scope.** [Dataset](README.md) · [Discrepancies](DISCREPANCIES.md).

| Scope | Verified count |
| --- | ---: |
| Indexed reports / pages | 14/14 / 126 |
| Live / archived official-URL captures | 9 / 5 |
| Physical observations | 4,143 |
| Printed text / manually read printed labels | 144 / 186 |
| Vector / raster estimates | 3,441 / 372 |
| SQL rows including report metadata and provenance | 4,171 |
| Exact-price / estimate / headline / survey views | 166 / 667 / 70 / 74 |

Report vintages August 2025–September 2026; observations November 2024–September 2026 (23 consecutive months for core series). Not every raster vintage or metric is complete.

## Frozen originals and exports

| Local original | SHA-256 |
| --- | --- |
| `WDS_MIMIT_CHARGING_20261129_193707_038402.zip` | `b5bb98d073236f738c098f8e527aae6a146f5f6df7f6a67e1866f7f2792e2004` |
| `WDS_MIMIT_CHARGING_RECOVERY_20261129_194246_246875.zip` | `e7de6175eb65ecb2354f5f3ea257631bd742d34eaa5ce0e9ed492030a92d51a5` |

[Manifest](processed/sql_candidate_manifest.json) pins all five exports, DDL and MASE reference. [Normalizer](normalize_mimit.py) · [DDL 044](../../database/schema/044_mimit_charging.sql) · [R1 SQL runner](run_mimit_sql_local.py). Tested candidate [2ed485c](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/commit/2ed485c0f6ce9158f8d1e9612fd774670f329019). Full original archives and CSVs retained locally.

## Gates

| Stage | Evidence |
| --- | --- |
| S01–S03 | 14/14 indexed reports; 22/22 archive members verified; five official-URL Wayback captures with capture timestamps and hashes |
| S04–S05 | 84 headline/vector comparisons, 227 PUN groups and 186 extrema groups within working allowances; no conflicting overlapping printed means |
| S06 | Independent replay from both archives, five export SHA-256 matches, 11 frozen candidate Git blobs match; 12 handoff checksum entries verified |
| S07 | SQL Server 2022 Developer 16.0.4325.4, 14 + 14 + 4,143 rows; all fields checked twice, zero second inserts |
| S08 | Four exact view sets; 84/227/186 quality groups passed; 46 MASE monthly pairs; negative mutation rejected and rolled back |
| S09 | [SQL evidence](processed/sql_integration_evidence.json) · [Independent review](processed/s09_review.json) · [QA](processed/qa_summary.json); parent documentation and ER synchronized |

R1 fixes only the temporary MASE text-key collation conflict (SQL error 468). DDL and frozen exports unchanged. Owner ran real SQL; reviewer replayed extraction and preflight independently, checked all 46 reference prices and implied-consumption ratios against the pinned MASE reference, but did not run a second real SQL server.

## Limits and planned recovery

- Five archived official-URL captures cannot be byte-compared with unavailable live files; archive timestamps and PDF metadata are not first-publication dates.
- Printed labels manually transcribed, not independently retranscribed. Geometric/raster allowances are operational digitization tolerances, not confidence intervals or independently proven bounds. No silent source correction.
- 36 intermediate raster price charts and four raster cost charts remain unextracted. Seek non-indexed reports and structured primary tables during category gap recovery; no complete source extraction claim.
- Exact and approximate views overlap; do not sum vintages, survey groups, replicated PUN, or different tariff bases. MASE comparisons are retrospective implied consumption, not observed vehicle efficiency.
- Originals and full CSVs remain local pending redistribution review; no permanent database, new CI, or blanket redistribution rights claimed.

## Additive certificate — 2026-12-02

[Post-S09 closure](gap-recovery/CERTIFICATION_POST_S09.md), 4,188 facts / 15 snapshots. This baseline certificate remains immutable in scope; October additive evidence is linked separately.
