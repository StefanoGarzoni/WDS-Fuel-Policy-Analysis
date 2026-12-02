# S09 certification — IEA Vehicle Affordability

**Status: S09 — PASS, defined frozen annual and native chart scope.** 2026-11-30.

[Dataset](README.md) · [Discrepancies](DISCREPANCIES.md) · [Frozen contract](processed/sql_candidate_manifest.json) · [Artifact manifest](processed/s06_artifact_manifest.json) · [SQL proof](processed/sql_integration_evidence.json) · [Independent review](processed/s09_review.json).

## Certified input and normalization scope

- Shared IEA 2026 workbook and API historical CSV; three original input hashes in the frozen contract, including the companion acquisition ZIP.
- Companion archive: 49 manifest objects (33 primary chart pages, four PDFs, 12 metadata pages). 29 CSV matrices and five explicit options-series representations (one mixed).
- 48,589 annual physical positions: 26,007 API and 22,582 workbook; 22,582 common keys exact decimal equality; 3,425 API-only price-sample sales keys. 3,226 complete price groups, 199 sales-only groups. No duplicate annual keys or invented geographic/unit data.
- 35 affordability source snapshots, 33 chart documents and 1,551 native scalar chart positions: 1,346 numeric, 159 explicit null, 28 blank, 18 ragged absent. Numeric subset includes 88 negatives and 134 zeros. Charts retain native coordinates, axes and time-status labels rather than a harmonized analytical cube.
- Five normalized exports independently regenerated and matched byte-for-byte after the owner's SQL run; 13 local file blob identities independently matched the remote candidate, all 15 manifest path/blob/length identities checked.

## Real SQL Server 2022

Tested candidate [4bfa962](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/commit/4bfa962e4f30ff204263f47b2b057e868d9d4707); base [e9fe7ce](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/commit/e9fe7cefa80039ffc1302d8d4d3cc9e65daa8ada). Owner SQL Server Developer 16.0.4325.4; disposable Linux Docker. DDL 001, 043 and [045](../../database/schema/045_iea_affordability.sql) match frozen hashes. Shared annual table and provenance reused; charts require native document and position tables.

| Source/table group | First load | Second load | Exact all-field readback twice |
| --- | ---: | ---: | --- |
| Trends snapshots | 6 | 0 | PASS |
| Trends observations | 60,285 | 0 | PASS |
| Affordability snapshots | 35 | 0 | PASS |
| Affordability annual observations | 48,589 | 0 | PASS |
| Affordability chart documents | 33 | 0 | PASS |
| Affordability chart positions | 1,551 | 0 | PASS |

Combined annual/legacy table count 108,874. Full contents of four previously certified Trends views identical before/after 045 and affordability load (26,778 canonical / 25,512 historical / 1,261 projections / 3,615 legacy). New views: 26,007 canonical annual, 3,072 named-geography price means, 1,346 numeric native chart positions. Overlapping views are not additive. Negative annual mutation and invalid chart state both rejected and rolled back. Twelve country/year Ember comparisons retained as retrospective contextual comparisons, not equal population measures.

## Scientific limitations and remaining recovery

Prices are sales-weighted means/percentiles of MSRP in constant 2025 USD (not post-incentive transaction prices); source unit fields blank, sample-sales unit unspecified. Italy/France 2010–2019 and 2021–2022; Germany 2010–2019 and 2021–2025; Spain absent. 1,238 canonical blank-geography entries retained and flagged. No imputation of missing 2020 or later national coverage. Mixed chart units and future announcement groups require source-specific interpretation. Four PDFs / 790 pages screened, 136 candidate pages; PDF-only numerical extraction is outside this certificate. No blanket source redistribution rights or first-publication dates inferred.

All inputs, exports, code, requirements and the exact handoff are indexed in private GitHub. Prior originals passed fresh archive retrieval; new artifacts are remote-identity verified, with fresh retrieval included in the final category audit. Reviewer independently reran normalization and preflight, not the real SQL server. No persistent shared SQL database, integrated backup or full-history completeness is claimed.

**Additive supplementary scope:** [post-S09 certificate](gap-recovery/CERTIFICATION_POST_S09.md), 985 new positions and 066 certified; original scope unchanged.
