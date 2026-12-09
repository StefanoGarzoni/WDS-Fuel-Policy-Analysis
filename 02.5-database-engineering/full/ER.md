# Full ER — design reference

The authoritative source-grain physical ER and dictionary are [Phase 1 current ER index](../../01-data-collection/database/ER_CURRENT_INDEX_20261208.md). Do not duplicate or revise its 95 table definitions in this draft. Full retains all existing certified tables and views, adding the Analytical ER's summary and quality/lineage entities.

```mermaid
erDiagram
    DATA_SOURCE ||--o{ SOURCE_SNAPSHOT : records
    SOURCE_SNAPSHOT ||--o{ STATION_PRICE : provenance
    SOURCE_SNAPSHOT ||--o{ STATION_REGISTRY_DAY : provenance
    STATION ||--o{ STATION_REGISTRY_DAY : history
    AGGREGATION_RUN ||--o{ AGGREGATION_INPUT : consumes
    SOURCE_SNAPSHOT ||--o{ AGGREGATION_INPUT : references
    AGGREGATION_RUN ||--o{ PROVINCE_DAILY : produces
    AGGREGATION_RUN ||--o{ PROVINCE_WEEKLY_BRAND : produces
    AGGREGATION_RUN ||--o{ PROVINCE_MONTHLY : produces
```

Conceptual subset, not an asserted new physical FK layout. Price-to-registry match is a same-day LEFT JOIN on station ID/date with source identity rules, not a mandatory FK: unmatched price observations remain valid. Full final ER and physical DDL/dictionary will be reconciled in OPT02/07.
