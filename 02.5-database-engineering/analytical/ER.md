# Analytical ER — proposed logical delta

The [Phase 1 ER index](../../01-data-collection/database/ER_CURRENT_INDEX_20261208.md) remains the common source/schema reference. This diagram is conceptual; physical names, FK keys and constraints finalized at OPT02.

```mermaid
erDiagram
    DATA_SOURCE ||--o{ SOURCE_SNAPSHOT : registers
    AGGREGATION_RUN ||--o{ AGGREGATION_INPUT : consumes
    SOURCE_SNAPSHOT ||--o{ AGGREGATION_INPUT : references
    AGGREGATION_RUN ||--o{ AGGREGATION_QUALITY : reconciles
    AGGREGATION_RUN ||--o{ FUEL_PRICES_PROVINCE_DAILY : produces
    AGGREGATION_RUN ||--o{ FUEL_PRICES_PROVINCE_WEEKLY_BRAND : produces
    AGGREGATION_RUN ||--o{ FUEL_PRICES_PROVINCE_MONTHLY : produces
    TERRITORY ||--o{ FUEL_PRICES_PROVINCE_DAILY : groups
    TERRITORY ||--o{ FUEL_PRICES_PROVINCE_WEEKLY_BRAND : groups
    TERRITORY ||--o{ FUEL_PRICES_PROVINCE_MONTHLY : groups
    BRAND ||--o{ FUEL_PRICES_PROVINCE_WEEKLY_BRAND : groups
```

| Fact | Proposed unique grain within a pinned aggregation version |
| --- | --- |
| fuel_prices_province_daily | snapshot day, historical province/unknown, comparable fuel group, unit, service |
| fuel_prices_province_weekly_brand | ISO week start, historical province/unknown, comparable fuel group, unit, service, historical brand/unknown |
| fuel_prices_province_monthly | calendar month start, historical province/unknown, comparable fuel group, unit, service |
| aggregation_input | run, source snapshot/quarter, content hash |
| aggregation_quality | run, input/scope, reconciliation metric and reason |

Keys include source/mapping version identity as needed to prevent combining incompatible vintages. Non-MIMIT tables remain at certified grains; actual physical schema and profile capability manifest must explicitly identify unavailable historical station views. See [field contract](AGGREGATION_METHODOLOGY.md). Territory/brand dimensions reuse existing validated identities where possible.

## HICP physical representation (083 candidate)

Analytical uses `hicp_packed_scope` 1:N `hicp_packed_original`, `hicp_packed_axis`, `hicp_packed_series`. Series are lossless compressed JSON runs with original flags and exact decimal projection strings. The filtered `fn_hicp_packed_positions` expands by scope and geography. Original Phase 1 080 remains Full's canonical representation; do not activate unpopulated FULL scopes. Final ER and actual SQL equivalence pending.

## Current implementation status (2026-12-10)

OPT06A/OPT06B R3 candidate SQL loads completed. The table names in this diagram are conceptual until checked against the actual OPT07A schema snapshot; do not treat it as the final physical ER. OPT07A corrects an empty R3 census and exports exact tables/columns/keys. OPT07B supplies reviewed historical territory and mapping semantics. [Acceptance](OPT07_ACCEPTANCE.md).
