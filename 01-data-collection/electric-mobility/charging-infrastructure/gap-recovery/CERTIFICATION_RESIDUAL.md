# Additive S09 — EAFO selected residual native observations (2026-11-30)

**PASS, selected literal news/PDF scope only.** [Original CSV certificate](../CERTIFICATION.md) · [R3 native extension](CERTIFICATION_R3_EXTENSION.md) · [Residual extraction review](RESIDUAL_REVIEW_20261130.md) · [Frozen contract](recovery_20261130/residual_contract.json) · [Artifact manifest](recovery_20261130/residual/artifact_manifest.json) · [SQL proof](recovery_20261130/residual/sql_integration_evidence.json) · [Independent review](recovery_20261130/residual/s09_review.json).

Owner real SQL Server 2022 Developer 16.0.4325.4, tested [5eabb19](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/commit/5eabb19a70db4ef09aebbdb2e29758e9d3b41288) based on [7b2b8d7](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/commit/7b2b8d7cb47a820524b856f071eb91224f6085d4). Reviewer reran the residual normalizer with PyMuPDF 1.26.7 and exact R3 archive; all three export SHA-256 and Git blob identities matched. Eight independently recomputed local identities and all eleven manifest path/blob/length entries matched; historical handoff ZIP CRC passed. Reviewer did not independently rerun SQL.

| Source-scoped group | Original | R3 extension | Residual | Combined |
| --- | ---: | ---: | ---: | ---: |
| Snapshots | 436 | 5 | 8 | 449 |
| Documents | 470 | 5 | 8 | 483 |
| Infrastructure | 10,527 | 1,514 | 121 | 12,162 |
| Companion | 1,056 | 4,327 | 15 | 5,398 |
| Observations | 11,583 | 5,841 | 136 | 17,560 |

All fields verified twice across all three loads; second inserts zero. [039](../../../database/schema/039_charging_infrastructure.sql), [040](../../../database/schema/040_charging_infrastructure_views.sql) and [046](../../../database/schema/046_eafo_companion_precision.sql) unchanged; 046 applied twice, companion decimal(38,20), both invalid-share and residual mutation rollback passed. Full regression of 952 original quarterly view rows. No new table, migration or persistent database.

136 numeric reported positions: 25 from five monthly communications, 26 from two HDV publications and 85 from printed PDF labels (pages 30, 31, 32, 37). All 27 printed 2025 national totals match workbook sums. Different reporter populations, geography context, unknown dates, denominator conflict and preliminary status retained. These are physical observations, not 136 unique independent analytical indicators.

## Outstanding scope

[Comparison](recovery_20261130/residual/comparison.json) identifies 87 unique map URLs/paths, zero exact URL matches and four path matches against the original 470 CSV occurrences, leaving 83 paths not represented in that corpus. Four path matches do not establish same bytes/vintage. No new map downloaded. The 25 exact original missing URLs and 53 R4 remaining jobs still open. Map and R4 pending paths have zero overlap (local inventory comparison). November 2025 HDV workbook lead remains unacquired; other country prose and vehicle/price chart labels inventoried but not exhaustively normalized. All remain documented in [recovery disposition](RECOVERY_DISPOSITION_20261130.md), not certified or imputed.

## Replay

From the dataset folder in a clean checkout, with Python 3.11+, PyMuPDF 1.26.7, ODBC 18 and Linux Docker: `python gap-recovery/run_eafo_residual_sql.py --repo <repo-root> --out <new-directory> --ddl ../../database/schema/046_eafo_companion_precision.sql`. Add `--preflight-only` to skip SQL. Original ZIPs and historical handoff are retained in Git; fresh retrieval of post-baseline artifacts and integrated build/restore remain final category gates.
