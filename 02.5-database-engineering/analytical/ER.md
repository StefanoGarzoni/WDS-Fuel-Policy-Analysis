# Analytical ER — verified physical profile

Actual SQL Server schema observed at OPT07A and byte-identical after OPT09 restore: **107 tables, 70 views, 23 inline table-valued functions, 124 foreign keys, 280 check constraints, 0 untrusted/disabled constraints, 2,432 table/view columns**. [OPT09 evidence review](evidence/opt09_restore_review_20261211.json). The complete authoritative physical dictionary (columns, types, lengths, keys, FK column pairs, check constraints and SQL module definitions) is `validation/schema_snapshot.json` in the exact OPT09 ZIP, SHA-256 `12f052627f6350fd433085f1aa6cf941afb4a5b67a0fe48cc424eaf081c92b09`. [Private Release](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/releases/tag/wds-analytical-opt08-20261211); OPT09_EVIDENCE.zip is archived as the 16th Release asset. [Final certificate](DELIVERY_FINAL.md). Baseline domain semantics and common table relationships: [Phase 1 ER index](../../01-data-collection/database/ER_CURRENT_INDEX_20261208.md), [domain relationships](../../01-data-collection/database/ER_DOMAIN_RELATIONSHIPS_20261208.md), [key cardinalities](../../01-data-collection/database/ER_KEY_CARDINALITIES_20261208.md).

## Analytical physical delta

All arrows below are observed FK relations, not inferred geography/brand dimensions.

```mermaid
erDiagram
 aggregation_run ||--o{ aggregation_input : owns
 aggregation_run ||--o{ aggregation_quality : owns
 aggregation_run ||--o{ opt_mimit_receipt : owns
 aggregation_run ||--o{ fuel_prices_province_daily : owns
 aggregation_run ||--o{ fuel_prices_province_weekly_brand : owns
 aggregation_run ||--o{ fuel_prices_province_monthly : owns
 data_sources ||--o{ hicp_packed_scope : registers
 hicp_packed_scope ||--o{ hicp_packed_axis : owns
 hicp_packed_scope ||--o{ hicp_packed_original : owns
 hicp_packed_scope ||--o{ hicp_packed_series : owns
 source_snapshots ||--o{ hicp_packed_original : references
```

| Physical table | Primary key | Rows |
|---|---|---:|
| aggregation_run | aggregation_run_id | 1 |
| aggregation_input | aggregation_run_id, quarter | 47 |
| aggregation_quality | aggregation_run_id, scope_key, metric | 8 |
| opt_mimit_receipt | aggregation_run_id, grain, partition_sha256 | 182 |
| opt06b_receipt | step_key | 52 |
| fuel_prices_province_daily | aggregation_run_id, group_sha256 | 12,750,038 |
| fuel_prices_province_weekly_brand | aggregation_run_id, group_sha256 | 6,418,780 |
| fuel_prices_province_monthly | aggregation_run_id, group_sha256 | 423,402 |
| hicp_packed_scope | scope_id | 5 |
| hicp_packed_original | scope_id, original_sha256, role | 10 |
| hicp_packed_axis | scope_id, pos | 1,775 |
| hicp_packed_series | scope_id, row_id | 182,712 |

MIMIT physical grouping key is hash of period, native province state/code, fuel family/label/unit/service (weekly additionally native brand). Exact integer moments preserve valid weighted means and population variance; original grain quantiles/distinct counts are not mergeable. No physical territory/brand dimension; V1 derived region-only crosswalk is not a historical provincial boundary harmonization. HICP uses lossless packed series with original flags and filtered expansion; Full uses the original representation. Historical station views are not historical microdata access in Analytical. Current feed retains 92,833 station price rows and 23,977 registry rows. [Methodology](AGGREGATION_METHODOLOGY.md) · [Analysis scope](ANALYSIS_SCOPE.md).
