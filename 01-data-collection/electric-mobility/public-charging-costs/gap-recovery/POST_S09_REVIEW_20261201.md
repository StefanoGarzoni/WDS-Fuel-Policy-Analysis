# MIMIT charging costs — post-S09 P01–P05 checkpoint (2026-12-01)

[Baseline certificate](../CERTIFICATION.md) · [Audit](post_s09_audit.json) · [P01–P07 protocol](../../../POST_S09_RECOVERY.md) · [Final conditional gate](post_s09_gate.py).

| Check | Result |
| --- | ---: |
| Physical observations / unique physical keys | 4,143 / 4,143 |
| Reports (2025-08–2026-09) | 14/14 |
| Printed values or labels | 330 |
| Semantic comparison keys / repeated / differing groups | 838 / 477 / 324 |
| Same-edition repeated groups | 129 |
| Differing exact mean-price groups | 0 |
| Invalid domain / internal calendar gaps across 40 series | 0 / 0 |
| Full monthly series (2024-11–2026-09) | 32/32 target series |
| Mean public pay-per-use AC/DC/HPC, all and major groups | 6/6 × 23 exact months |

Comparison keys deliberately ignore report vintage/method. Differing values include geometric estimates and multiple source renderings; not proven errors. Keep distinct physical keys, exact vs estimate, uncertainty and source provenance. Existing QA: 84 same-edition price/PUN reconciliations, 227 PUN replica groups and 186 extrema groups within working tolerances; no exact mean-price conflicts. Do not aggregate repeated observations or overlapping respondent groups.

## P02/P03 materiality and source search

All target price means, extrema, PUN curves, dispersion and cost-per-100-km series have all 23 retrospective months; survey and domestic/wholesale headlines cover their own printed ranges. Preserve no pre-2024-11 invented values. Coverage-approximate survey values published for only four months; no extrapolation. 36 intermediate raster price charts (12 editions x 3) and four raster cost charts retained in original archives but deferred: additional same-period vintages, not missing series/months; existing exact price means and selected extrema suffice for retrospective study. Revisit only when material source revisions or release-time analysis require it. Estimates remain estimates, not official exact values.

Bounded web review on 2026-12-01: [official index](https://osservaprezzi.mise.gov.it/garante-per-la-sorveglianza-dei-prezzi/monitoraggi-2/carburanti/approfondimenti-mensili-ricarica-elettrica-per-autovetture) indexed/cached older than the verified 2026-11-29 archive (September 2026). Searches for October/November editions and machine-readable CAWI tariff tables did not verify new originals; not proof of no publication. Prior 2024–2025 probes and five Wayback-capture provenance limits remain explicit. Home electricity (Eurostat), retail fuel (MASE), wholesale electricity (PUN) are complementary, not equivalent public-charging series. Do not add incompatible current operator tariff snapshots as historical observations.

## One owner gate

[post_s09_gate.py](post_s09_gate.py) (local fixture self-test PASS; real network and SQL not yet executed). Reuses two already Git-published pinned archives; verifies all frozen export hashes. Fresh official index, five live-original checks, bounded Oct/Nov 2026 probes and only newly indexed relevant assets; records outcomes, original bytes for new objects, deduplicates known hashes, stops on HTTP 429. If new bytes appear, preserve package and stop **before SQL** for one consolidated review. Otherwise run canonical full replay and final real SQL regression once, with pinned PyMuPDF 1.26.7 and ODBC 18/pyodbc; existing SQL 001/044, exact views, 46 MASE reference joins and rollback. Source refresh failure remains a documented limitation, not nonexistence. No DDL change. P07 after owner evidence review. No fresh SQL claimed yet.
