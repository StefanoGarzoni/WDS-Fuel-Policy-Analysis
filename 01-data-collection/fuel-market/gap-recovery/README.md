# Gap Recovery / Coverage Extension

[Project](../../../README.md) → [Phase 01](../../README.md) → [Category 1](../README.md)

**Completed (2026-11-26): additive S09 for 10,147 recovered cells.** Shared recovery workspace, not a new dataset or source ID. Existing 13/13 certificates remain valid.

## Purpose and results

Recover missing publications and expand historical coverage using alternate official URLs, direct PDF attachments, Wayback and international report archives. 145/161 PDF candidates acquired; 24/26 previously missing Italian publications recovered.

| Source | PDFs acquired / attempted | Certified added cells | Destination |
| --- | ---: | ---: | --- |
| MIMIT monthly | 22/24 | 3,188 | 1,594 wholesale + 1,594 margin |
| FIGISC national | 4/4 | 3,016 | 2,262 wholesale + 754 margin |
| FIGISC network | 3/3 | 2,304 | Margin |
| IEA | 11/22 | 1,091 | Wholesale (separate FOB/summary series) |
| OPEC | 105/108 | 548 | Wholesale (separate grades/basis) |
| Total | 145/161 | 10,147 | 5,495 wholesale + 4,652 margin |

127 contributing PDFs, 18 without verified target tables; 182 exclusions, 36 conflicting groups. Original PDF values retained; no artificial interpolation or equivalence across benchmarks. [Discrepancies](DISCREPANCIES.md).

## Files and validation

| Stage | Evidence / code |
| --- | --- |
| Research | [Search audit](HISTORICAL_GAP_RECOVERY_20261125.md), [handoff review](RECOVERY_HANDOFF_REVIEW_20261125.md), [collector](recover_cif_gaps.py) |
| Inventory and extraction | [Inventory](recovery_20261125/inventory.json.gz), [national extractor](extract_figisc_historical.py), [other extractor](extract_recovered_reports.py), [completion audit](EXTRACTION_COMPLETION_20261126.md), [QA](recovery_20261125/recovered_qa.json.gz) |
| Frozen intermediate inputs | [FIGISC national](recovery_20261125/figisc_historical_observations.csv.gz), [other wholesale](recovery_20261125/recovered_wholesale.csv.gz), [other margins](recovery_20261125/recovered_margin.csv.gz) |
| SQL and routing | [Preflight](recovery_20261125/recovery_sql_preflight.json), [runner](run_gap_sql_local.py), [routing script](route_recovery_exports.py), [SQL evidence](recovery_20261125/sql_integration_evidence.json), [review](recovery_20261125/s09_review.json) |

Intermediate inputs are retained for reproduction only; do not load in addition to the final routed exports.

## Original archive retention

- Base original archive: [certified Release](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/releases/tag/cif-med-original-handoff-20261124), unchanged.
- Recovery archive: `WDS_CIF_MED_GAP_RECOVERY.zip`, 228,289,667 bytes, SHA-256 `2013a6f03188f42d2a62b604a70cf8e4695ac36c90823f8656c90d7dd72c3375`. Owner local copy verified; 189/189 internal hashes independently passed in prior review.
- **Retention PASS (2026-11-25).** [Pinned original archive](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/tree/9cdd2804edeac8c4aa2e7a49238c847a6254ae41) at `9cdd2804edeac8c4aa2e7a49238c847a6254ae41`, branch `archive/cif-med-gap-recovery-20261125`. All seven binary parts (228,289,667 bytes total) are present. Original SHA-256 `2013a6f03188f42d2a62b604a70cf8e4695ac36c90823f8656c90d7dd72c3375`. Owner's actual fresh remote clone verified every part and full concatenated archive; independently recomputed SHA-256 of all seven slices of the supplied original ZIP matched the remote manifest and all seven Git blob IDs matched the live remote tree. [Machine-readable retention evidence](recovery_20261125/archive_retention_evidence.json). The original Release attempt failed and was superseded; no Release asset is claimed. No merge of archival branch, no force push, no LFS.

## Final additive S09 review — 2026-11-26

Real SQL Server 2022: 14,022 combined rows (3,875 base + 10,147 recovered), 202 snapshots, 6,566 groups, 36 conflicts, 2,348 recovery pairs, 0 duplicate reinserts, full-field and rollback PASS. [Proof](recovery_20261125/sql_integration_evidence.json) · [Independent review](recovery_20261125/s09_review.json). No persistent database.

| Destination | Final certified recovery export | Total including base |
| --- | --- | ---: |
| [Wholesale](../refined-wholesale/CERTIFICATION.md) | [5,495 cells](../refined-wholesale/processed/wholesale_recovery_observations.csv.gz) | 8,213 |
| [Margins](../retail-margins/CERTIFICATION.md) | [4,652 cells](../retail-margins/processed/margin_recovery_observations.csv.gz) | 5,809 |

[DDL 028](../../database/schema/028_reported_fuel_market_recovery.sql) and [views 029](../../database/schema/029_reported_fuel_market_recovery_views.sql) add recovery without modifying base 026/027. The original Release failed; archived ZIP retained via the pinned Git branch, no merge or deletion. [Archive tool](archive_recovery_git.py). Historical troubleshooting and detailed stages: [Previous detailed documentation](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/blob/06ed63609abdd705f6b49390b2ffd18dbede77ae/01-data-collection/fuel-market/gap-recovery/README.md) (historical states; not current status).
