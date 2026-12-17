# Project Database — ER Diagram & Table Registry

**Current static architecture index (2026-12-08):** [all 95 tables, final PKs and FK parents, 70 views, 22 functions](ER_CURRENT_INDEX_20261208.md), [machine-readable table dictionary](audit/SQL_TABLE_DICTIONARY_20261208.json). This complements and does not erase historical design/evidence below; M3/M4 review and final main reconciliation still pending.

**Responsibility update (2026-12-08):** [Phase 1 final delivery contract](../PHASE1_FINAL_HANDOFF_CONTRACT_20261208.md). This workstream delivers audited, complete-in-scope data, schema, documentation and reproducibility on main. M5 is branch consolidation/merge and technical handoff; physical integrated database build, load and restore are the separate receiving team's tasks. Earlier M5/physical-build references are historical for this workstream, not waived technical validations.

This is the living inventory for SQL Server. **Designed** means a DDL file is versioned in Git; **logical** means fields and keys have been proposed; **candidate** means a destination family is identified. **Deployed** would require a confirmed connection, executed schema and validation; the frozen local persistent build is verified through B03E2, but no final shared-database release is claimed. **Both MASE monthly and weekly datasets were executed and audited on an ephemeral SQL Server 2022 instance** ([combined monthly/weekly SQL run #44904904171](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/44904904171)). Canonical tables use schema `wds`, not legacy `dbo`.

## Database namespace and execution evidence

The `wds` namespace deliberately prevents a name collision with the older `dbo.FuelPrices` table on case-insensitive SQL Server installations. The canonical `wds.fuel_prices` DDL, `source_report_date` migration and the monthly/weekly analytical views are versioned. Consult the [archived integration workflow](../fuel-market/mase-monthly-prices/workflows/mase-sql-validation.yml) and the [MASE canonical loader](../fuel-market/mase-monthly-prices/load_canonical_sqlserver.py) to check actual schema creation and per-row values. [Weekly importer](../fuel-market/mase-weekly-prices/load_weekly_sqlserver.py) and [weekly CI](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/44904904171) also verify 2,946 combined source-aware records.

## Source lineage and defined canonical schema

The station-price diagram represents the final schema after [migration 025](schema/025_mimit_price_original_fuel_binary_key.sql): `source_fuel_label_sha256` is a persisted BINARY(32) computation over the exact original UTF-16 label; `source_fuel_label` is preserved and is not itself a primary-key column. DDL 007 alone is the baseline before that migration.

```mermaid
erDiagram
    DATA_SOURCES ||--o{ SOURCE_SNAPSHOTS : "has versions"
    DATA_SOURCES ||--o{ REPORTED_FUEL_MARKET_OBSERVATIONS : "separate quote and margin sources"
    SOURCE_SNAPSHOTS ||--o{ REPORTED_FUEL_MARKET_OBSERVATIONS : "immutable original PDF SHA"
    DATA_SOURCES ||--o{ FUEL_PRICES : "identifies source"
    SOURCE_SNAPSHOTS ||--o{ FUEL_PRICES : "sourced from"
    DATA_SOURCES ||--o{ EU_OIL_BULLETIN_PRICES : "identifies EC price history"
    SOURCE_SNAPSHOTS ||--o{ EU_OIL_BULLETIN_PRICES : "original EC price XLSX"
    DATA_SOURCES ||--o{ EU_OIL_BULLETIN_FX : "identifies EC FX references"
    SOURCE_SNAPSHOTS ||--o{ EU_OIL_BULLETIN_FX : "original EC FX columns"
    DATA_SOURCES ||--o{ EXCHANGE_RATES : "identifies ECB historical source"
    SOURCE_SNAPSHOTS ||--o{ EXCHANGE_RATES : "original ECB historical ZIP"
    DATA_SOURCES ||--o{ OIL_MARKET_PRICES : "identifies EIA oil price source"
    SOURCE_SNAPSHOTS ||--o{ OIL_MARKET_PRICES : "immutable EIA original XLS"
    DATA_SOURCES ||--o{ EIA_OIL_PRODUCTION_SERIES : "original EIA production series"
    SOURCE_SNAPSHOTS ||--o{ EIA_OIL_PRODUCTION_SERIES : "immutable EIA INTL ZIP"
    EIA_OIL_PRODUCTION_SERIES ||--o{ EIA_OIL_PRODUCTION : "source EIA series-month or year"
    SOURCE_SNAPSHOTS ||--o{ EIA_OIL_PRODUCTION : "original EIA snapshot"
    DATA_SOURCES ||--o{ REFINERY_CAPACITY : "UNSD primary country-year source"
    SOURCE_SNAPSHOTS ||--o{ REFINERY_CAPACITY : "immutable UNdata ZIP original"
    DATA_SOURCES ||--o{ OIL_SUPPLY_NONZERO : "Eurostat source identity"
    SOURCE_SNAPSHOTS ||--o{ OIL_SUPPLY_NONZERO : "immutable stocks/import original"
    DATA_SOURCES ||--o{ OIL_SUPPLY_ZERO_RUNS : "Eurostat zeros source"
    SOURCE_SNAPSHOTS ||--o{ OIL_SUPPLY_ZERO_RUNS : "original zero source vintage"
    DATA_SOURCES ||--o{ STATION_FUEL_PRICES : "identifies station-price feed"
    SOURCE_SNAPSHOTS ||--o{ STATION_FUEL_PRICES : "original quarter archive"
    DATA_SOURCES ||--o{ STATION_REGISTRY_SNAPSHOTS : "registry source"
    SOURCE_SNAPSHOTS ||--o{ STATION_REGISTRY_SNAPSHOTS : "original registry quarter"
    STATIONS ||--o{ STATION_REGISTRY_SNAPSHOTS : "daily attributes"

    DATA_SOURCES {
        varchar source_id PK
        varchar category
        varchar dataset_slug
        nvarchar official_url
    }
    SOURCE_SNAPSHOTS {
        varchar source_id PK,FK
        char snapshot_sha256 PK
        nvarchar raw_file_path
        datetime retrieved_at
        datetime published_at
    }
    STATIONS {
        int station_id PK
    }
    STATION_REGISTRY_SNAPSHOTS {
        varchar source_id PK,FK
        char source_snapshot_sha256 FK
        date snapshot_date PK
        int station_id PK,FK
        nvarchar archive_member
        nvarchar source_manager
        nvarchar source_brand
        nvarchar source_municipality
        nvarchar source_province
        nvarchar source_latitude
        nvarchar source_longitude
        decimal latitude
        decimal longitude
        bit coordinate_anomaly
    }
    STATION_FUEL_PRICES {
        varchar source_id PK,FK
        date snapshot_date PK
        int station_id PK
        nvarchar source_fuel_label
        binary source_fuel_label_sha256 PK
        bit is_self PK
        char source_snapshot_sha256 FK
        nvarchar archive_member
        decimal price_eur_per_unit
        bit price_anomaly
        varchar price_unit
        datetime last_communicated_at
    }
    EXCHANGE_RATES {
        varchar source_id PK,FK
        date quote_date PK
        char base_currency PK
        char quote_currency PK
        char source_snapshot_sha256 FK
        decimal usd_per_eur
        decimal eur_per_usd
    }
    OIL_SUPPLY_NONZERO {
        varchar source_id FK
        char source_snapshot_sha256 FK
        varchar dataset_code PK
        varchar original_series_key PK
        date period_start PK
        varchar geo_code
        varchar product_code
        varchar unit_code
        varchar stock_flow_code
        varchar partner_code
        decimal quantity_thousand_tonnes
        varchar original_numeric_text
        varchar original_flag
        int original_tsv_row
    }
    OIL_SUPPLY_ZERO_RUNS {
        varchar source_id FK
        char source_snapshot_sha256 FK
        varchar dataset_code PK
        varchar original_series_key PK
        date first_period PK
        date last_period
        int number_of_months
        varchar geo_code
        varchar product_code
        varchar stock_flow_code
        varchar partner_code
        varchar original_numeric_text
        varchar original_flag
        int original_tsv_row
    }
    OIL_SUPPLY_MONTH_CALENDAR {
        varchar dataset_code PK
        date period_start PK
    }
    REFINERY_CAPACITY {
        varchar source_id PK,FK
        char source_snapshot_sha256 FK
        char original_member_sha256
        nvarchar original_csv_member
        int original_csv_row
        nvarchar country_or_area_original PK
        nvarchar original_transaction
        int year PK
        nvarchar unit_original
        nvarchar quantity_original_text
        decimal capacity_thousand_metric_tonnes_derived
        bit derived_decimal_rounded
        nvarchar quantity_footnote_1
        nvarchar quantity_footnote_2
        bit estimated_source_flag
    }
    EIA_OIL_PRODUCTION_SERIES {
        varchar source_id PK,FK
        char source_snapshot_sha256 FK
        varchar original_series_id PK
        char frequency
        varchar geo_code
        nvarchar original_geography_expression
        nvarchar original_series_name
        varchar original_unit
        varchar source_series_start
        varchar source_series_end
        varchar source_last_updated
        int original_jsonl_line
    }
    EIA_OIL_PRODUCTION {
        varchar source_id PK,FK
        char source_snapshot_sha256 FK
        varchar original_series_id PK,FK
        char frequency
        varchar geo_code
        date period_start PK
        varchar original_source_period
        varchar original_value_text
        bit source_is_numeric
        decimal quantity_thousand_bpd_derived
        bit numeric_derivation_rounded
        int original_jsonl_line
        int original_series_cell_index
    }
    REPORTED_FUEL_MARKET_OBSERVATIONS {
        char observation_id PK
        varchar source_id FK
        char source_snapshot_sha256 FK
        varchar dataset
        varchar series
        varchar product
        nvarchar market
        varchar service
        varchar frequency
        date period_start
        date period_end
        varchar unit
        decimal value
        nvarchar original_text
        nvarchar original_label
        nvarchar source_path
        nvarchar source_url
        nvarchar report_label
        int pdf_page
        varchar locator
    }
    OIL_MARKET_PRICES {
        varchar source_id PK,FK
        char source_snapshot_sha256 FK
        date observation_date PK
        varchar commodity_code PK
        char quote_currency PK
        varchar quote_unit PK
        varchar source_quote_text
        decimal price_per_unit
    }
    EU_OIL_BULLETIN_PRICES {
        varchar source_id PK,FK
        char source_snapshot_sha256 FK
        date period_start PK
        varchar geography_code PK
        varchar product_code PK
        varchar tax_status PK
        varchar original_unit
        varchar source_header
        int original_excel_row
        varchar original_price_text
        decimal price_per_original_unit
        varchar quality_status
    }
    EU_OIL_BULLETIN_FX {
        varchar source_id PK,FK
        char source_snapshot_sha256 FK
        date period_start PK
        varchar geography_code PK
        varchar source_price_sheet PK
        varchar original_exchange_rate_text
        decimal original_exchange_rate
        int original_excel_row
    }
    FUEL_PRICES {
        varchar source_id PK,FK
        char source_snapshot_sha256 FK
        char country_code PK
        date period_start PK
        date source_report_date
        varchar frequency PK
        varchar fuel_type PK
        varchar fuel_grade PK
        varchar service_mode PK
        int source_product_code
        decimal retail_price_eur_l
        decimal net_price_eur_l
        decimal vat_eur_l
        decimal excise_eur_l
    }
```

The composite foreign key `(source_id, source_snapshot_sha256)` points to the exact raw snapshot. Fact-table keys do **not** merge two agencies' measurements just because their country/date/fuel coincide. `fuel_grade` and `service_mode` preserve source product distinctions; source-specific product codes are retained separately.

## ECB EUR/USD — real-data S09 integration (2026-11-22)

[ECB S09 certification](../fuel-market/ecb-fx/CERTIFICATION.md) · [successful SQL integration run #45055698229](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45055698229). The primary official source history covers **1999-01-04–2026-11-20** (7,141 real observations), which is the actual source-constrained coverage within the project's **1970-to-latest** acquisition horizon.

`wds.exchange_rates` ([DDL 010](schema/010_exchange_rates.sql)) references the immutable official ZIP via `(source_id, source_snapshot_sha256)` FK. Primary key is (source, date, base currency, quote currency). `wds.v_exchange_rates_monthly` ([view 011](schema/011_exchange_rates_monthly_view.sql)) aggregates the original 7,141 quotes into **335** months without calendar imputation; SQL CI confirmed **668** joined MASE monthly fuel-price observations. All values, reimport idempotency, and transaction rollback were verified on an isolated SQL Server 2022 instance. This is **not evidence of a persistent database deployment**.

## Brent Europe primary EIA — full-history S09 integration (2026-11-22)

[Brent EIA certification](../fuel-market/brent-crude/CERTIFICATION.md) · [full real-data SQL Server CI #45061330178](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45061330178). The original EIA daily spot source `RBRTE` (USD/barrel) covers **1987-05-20–2026-11-17**, preserving **9,132 genuine quotes** from the immutable 2026-11-22 BIFF8 workbook, SHA-256 `099cc50c88f3f28452b597744ca4c79147211cf15f9bbe3d7e232107d4e94672`. This is legitimate provider-limited coverage under the project's **1970-to-latest** policy.

- **Canonical real-data entity:** `wds.oil_market_prices`, [DDL 012](schema/012_oil_market_prices.sql), source+date+commodity+currency+unit natural key, exact original-source `source_snapshot_sha256` FK; **9,132** original records loaded/audited row-by-row.
- **Daily FX LEFT JOIN:** `wds.v_brent_eur_daily`, [view 013](schema/013_brent_fx_daily_view.sql), original same-date `wds.exchange_rates` ECB rate; **6,642** rows convert from USD/barrel to EUR/barrel and **2,490** USD rows remain present with NULL EUR conversion, including the pre-euro period.
- **Observed-day monthly mean:** `wds.v_brent_monthly`, [view 014](schema/014_brent_monthly_view.sql), **475** observed months, matched to **740** MASE monthly petrol/diesel facts.
- **S08 checks:** second real-data SQL load **0** inserted and 9,132 unchanged, deliberate quote corruption rejected and transaction rolled back. The integration database is **ephemeral SQL Server 2022**, not a deployed permanent shared SQL Server.

## European Commission Weekly Oil Bulletin — S09 real-data verification (2026-11-22)

[Complete original-source certification](../fuel-market/eu-oil-bulletin/CERTIFICATION.md) · [successful SQL Server 2022 run #45064897959](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45064897959). The official original price matrices contain **1,093** reported Monday weeks from **2005-01-03 through 2026-11-16**, **30** geography/aggregate codes, **6** petroleum products and both taxed/untaxed variants. The requested project acquisition floor remains **1970**, limited by genuine provider historical coverage.

- **Canonical source price table:** `wds.eu_oil_bulletin_prices`, [schema 015](schema/015_eu_oil_bulletin_prices.sql), primary key source/period/geography/product/tax status with original XLSX source SHA-256 FK. **288,711** real price facts loaded and source-replayed row-by-row. Original source values retained even when suspect; quality flags record four zeros and 86 rows implicated in 43 tax-inversion pairs.
- **Original FX reference table:** `wds.eu_oil_bulletin_fx_references`, same [schema 015](schema/015_eu_oil_bulletin_prices.sql). **30,754** source-exchange cells with original header/row and FK, not confused with independently quoted ECB rates.
- **Road-fuel analytic view:** `wds.v_eu_oil_bulletin_road_fuels` ([view 016](schema/016_eu_oil_bulletin_road_fuels_view.sql)): **63,530** week × geography × petrol/diesel groups; EUR/1000L converted to EUR/L for valid quotes, with anomalous or zero source observations excluded from derived numeric values rather than deleted from base tables.
- **Integration proof:** **2,122** original Italian weekly price facts matched to MASE weekly records in real SQL Server. Second EU import inserted **zero** price/FX rows; intentional changed original price was detected and rolled back. The CI database is **ephemeral**, not a permanent WDS deployment.
- **Scope:** The original XLSX also includes Consumption, VAT, Excise and Other Indirect Tax tabs, retained unchanged. These distinct fiscal/demand logical datasets are **not** certified S09 in this weekly-price dataset.

## Eurostat original oil stocks/imports — complete historical S09 SQL integration (2026-11-22)

[Certified source, QA and limits](../fuel-market/oil-imports-stocks/CERTIFICATION.md) · [successful original-source SQL Server CI #45068798448](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45068798448). Both complete official original compressed TSV sources have **distinct SHA-256** snapshot identities under stable `FUEL_MARKET__OIL_IMPORTS_STOCKS`. Eurostat original `nrg_ti_oilm` imports start **2008-01**, `nrg_stk_oilm` stocks start **2013-01**; the frozen 2026-11-22 versions end at **2026-10**. The project's 1970 earliest-period rule is limited by provider coverage.

- [Schema 017](schema/017_eurostat_oil_supply.sql) defines `wds.oil_supply_nonzero` (**2,938,609 original nonzero records**), `wds.oil_supply_zero_runs` (**832,628 reversibly encoded actual source-zero intervals**) and `wds.oil_supply_month_calendar` (exact 166 stock and 226 import months). Every source fact retains dataset, original Eurostat series key, month, geo, product, stock flow or partner, `THS_T` unit, original string/flag/row, and immutable original-file SHA FK.
- [View 018](schema/018_eurostat_oil_supply_view.sql) expands *only original reported zeros*, reconstructing **32,320,255 authentic numeric observations**. **25,355,795 explicitly missing original cells** remain absent, not fabricated zeros. Negatives (**1,840**) and provisional `p` cells (**193,469**) remain distinguishable, with no arbitrary corrections.
- SQL Server 2022 **real-source CI verified every stored row and fully reconciled the expanded original count and flags**. Integration found **448** compatible original Italian monthly MASE price matches to imports and **328** to stock periods, without mixing monthly stock levels with trade flows or summing aggregate source codes.
- Second complete SQL load inserted **0** records; intentional alteration of an original source numeric fact was detected, then the SQL transaction rolled back.
- **Ephemeral SQL Server in CI only.** The DDL and source-audit do *not* imply that a persistent WDS database was deployed.

## MIMIT historical station registry — real-original SQL S09

[Full original source certificate](../fuel-market/mimit-station-registry/CERTIFICATION.md) · [47-quarter source SQL verification](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45157622732) · [original same-day join tests](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45158443326) · [consecutive-quarter single-database tests](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45160221870). Original 2015 Q1–2026 Q3 historical registry: 94,610,645 source rows, 30,008 original-field recoveries, 855 identical source duplicates, **94,609,790** unique station-day SQL-verified facts. All original archive SHA-256 pins preserved. Source gaps and uncertain geography remain unfilled.

**Distinct certifications:** the full historical station registry is S09, the historical station-price series is independently S09, and the current 2026-11-22 daily MIMIT feed has an independently verified one-day S09. Real SQL validations used ephemeral isolated instances; no permanent WDS SQL deployment is claimed.

## MIMIT current daily 2026-11-22 — real original-source S09 SQL integration

[Verified S09 source snapshot](../fuel-market/mimit-daily-prices/CERTIFICATION.md) · [successful real-data SQL Server #45141029110](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45141029110). **92,833** actual source prices (59 original fuel labels) and **23,977** original same-day active-station registry rows were inserted and compared exactly, with two independently hashed original files under `FUEL_MARKET__MIMIT_DAILY_PRICES`. The **115** original unescaped pipe anomalies in the current registry were repaired with a strictly reversible source-text reconstruction rule; **0** original price observations lack same-day registry metadata after repair. **4** original missing/invalid coordinate pairs remain NULL, and **126** derived numeric SQL coordinate pairs were rounded to 15 decimals while full original coordinate strings were kept.

Shared canonical [station price 007](schema/007_station_fuel_prices.sql), [station registry 008](schema/008_station_registry_snapshots.sql), and new [MIMIT current daily exact-date view 019](schema/019_mimit_current_daily_join_view.sql) were executed successfully against these real source facts. **Second import inserted 0 records**, and deliberately altered source price was rejected and rolled back. The test used an **ephemeral SQL Server 2022**, not a deployed/persistent WDS database.

**Do not confuse scope:** historical station registry 2015–2026 Q3 is independently S09 after 47-quarter real SQL validation; the separate original historical station-price series is now S09 after 47 original SQL quarter proofs. Current live S09 covers **only the frozen, manually uploaded 2026-11-22 snapshot**. The original owner-uploaded file hashes and date were verified, while a separate MIMIT HTTPS re-download was unavailable in CI.

## EIA (not OPEC-published) world/OPEC crude+lease-condensate production — full original S09

[Source-specific S09 certification](../fuel-market/opec-production/CERTIFICATION.md) · [successful real SQL Server 2022 CI #45144469223](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45144469223). The original 2026-11-23 [EIA International Energy Statistics ZIP](../fuel-market/opec-production/raw/eia_intl_2026-11-23.zip) is pinned by SHA-256. The source contains **261** monthly producer/geography/aggregate series and **261** annual counterparts, **117,527** original values (including **8,461** original `--` missing markers and **35,718** authentic numeric zeros). Real SQL has all **522** original metadata series and all **117,527** original observation rows, with **696** same-date/frequency EIA OPEC/World aggregate matches, idempotent full reimport **0** new records, deliberate source corruption detection and rollback.

- [Schema 020](schema/020_eia_opec_crude_production.sql): `wds.oil_production_series` and `wds.oil_production`, preserving the publisher's **crude including lease condensate** unit **thousand barrels per day**, original exact value strings and missing tokens, source JSONL line/cell, geography codes **and original group expression**, immutable EIA ZIP SHA FK. Source month begins January **1973** and last monthly reference is July **2026**; annual 1973–2025. The 1970 project floor cannot create pre-source values.
- [View 021](schema/021_eia_opec_crude_production_view.sql): `wds.v_eia_opec_world_production` uses **source-provided** `OPEC` and `WORL`, joins only same frequency/month-or-year; does not reconstruct historic changing membership or infer a missing period.
- **Scientific boundary:** The research folder maintains slug `opec-production`, but this source is **EIA** (not OPEC's own crude-only survey or production target/quotas). OPEC-origin numeric table and policy announcements are **not claimed certified** here.
- **SQL environment:** disposable original-source SQL Server 2022 CI, not an asserted permanent/shared WDS database.

## Table inventory

| SQL table | Role / key | Source folders | Design in Git | DB deployment |
| --- | --- | --- | --- | --- |
| `wds.data_sources` | Stable source identity, PK `source_id` | All 45 | **DDL defined** ([001](schema/001_provenance.sql)) | **CI verified, ephemeral** ([CI run #44903306759](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/44903306759)); persistent DB not verified |
| `wds.source_snapshots` | Raw snapshot ID, PK `(source_id, snapshot_sha256)` | All 45 | **DDL defined** ([001](schema/001_provenance.sql)) | **CI verified, ephemeral** ([CI run #44903306759](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/44903306759)); persistent DB not verified |
| `wds.fuel_prices` | National/aggregate pump prices, PK source + country + date + frequency + fuel + grade + service | MASE monthly/weekly (2,946 verified rows) | **DDL defined** ([002](schema/002_fuel_prices.sql)) | **CI verified, ephemeral** ([CI run #44903306759](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/44903306759)); persistent DB not verified |
| `wds.v_fuel_prices_monthly` | Source-preserving monthly analytical view joining prices, source registry and snapshots | MASE monthly; later compatible sources | **DDL defined** ([004](schema/004_monthly_view.sql)) | **CI verified, ephemeral** ([CI run #44903306759](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/44903306759)); persistent DB not verified |
| `wds.v_fuel_prices_weekly` | Source-preserving weekly view with original report date; no missing-week fill | MASE weekly; EU bulletin is separate (015/016) | **DDL defined** ([005](schema/005_weekly_source_report_date.sql), [006](schema/006_weekly_view.sql)) | **CI verified, ephemeral** ([combined SQL run](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/44904904171)); persistent DB not verified |
| `wds.eu_oil_bulletin_prices` / `wds.eu_oil_bulletin_fx_references` | Complete official EC original price/FX facts with source/period/geo/product/tax and price-sheet keys; immutable workbook FK | EU Weekly Oil Bulletin (**288,711 prices**, **30,754 source FX refs**) | **DDL defined** ([015](schema/015_eu_oil_bulletin_prices.sql)) | **Real-data CI verified, ephemeral** ([run #45064897959](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45064897959)); persistent DB not verified |
| `wds.v_eu_oil_bulletin_road_fuels` | Source-qualified observed prices and tax spreads (EUR/L) for valid petrol/diesel source values | EU Weekly Oil Bulletin + MASE weekly | **View DDL** ([016](schema/016_eu_oil_bulletin_road_fuels_view.sql)) | **Real-data CI verified** (63,530 row groups; 2,122 Italian matched MASE facts) |
| `wds.refinery_capacity` | **4,045** original UNSD annual country/area capacity values, source/year/area PK and original UNdata ZIP SHA FK; both source estimate footnotes | [UNSD/UNdata capacity 1990–2024](../fuel-market/refinery-capacity/CERTIFICATION.md), **not Concawe site counts** | **DDL defined** ([022](schema/022_undata_refinery_capacity.sql)) | **Real-data SQL Server 2022 certified** ([#45148800831](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45148800831)); ephemeral only |
| `wds.v_refinery_capacity_observed` | Original 4,045 source country-years and only genuine consecutive-year deltas (3,898) | UNSD original observed annual capacity | **View defined** ([023](schema/023_undata_refinery_capacity_view.sql)) | **Real-data CI verified**, original absent years not inferred |
| `wds.station_fuel_prices` | Station × original commercial fuel label × service × source snapshot day; immutable original archive SHA, binary label identity | **Historical MIMIT prices S09** (47 quarters); current 2026-11-22 S09 separately | **DDL executed on disposable real SQL Server 2022** ([007](schema/007_station_fuel_prices.sql), [025](schema/025_mimit_price_original_fuel_binary_key.sql)) | 385,935,154 original canonical historical rows verified; 196 quarantined, 3 duplicates; 92,833 current-feed facts separately verified; no persistent deployment |
| `wds.stations` | Observed station identity (never timeless brand or geographic metadata) | Historical registry S09; current 2026-11-22 S09 | Real source data SQL verified ([008](schema/008_station_registry_snapshots.sql)) | All 47 original historical registry quarters SQL-verified in isolated SQL Server 2022; current daily vintage validated separately |
| `wds.station_registry_snapshots` | Source/date/station-specific original historical manager, brand, location with SHA FK | **Historical registry S09**; current 2026-11-22 S09 | Real source SQL verified ([008](schema/008_station_registry_snapshots.sql), [024](schema/024_mimit_registry_original_manager_unbounded.sql)) | **94,609,790** historical station-day facts checked field by field; reimports added zero, deliberate rollback tested; no permanent database populated |
| `wds.v_station_prices_with_registry` | Exact same-day LEFT JOIN; no future metadata imputation | Historical prices S09 + registry S09 | Real-source SQL join tests ([009](schema/009_station_price_registry_view.sql)) | [137,247 original prices on two dates; 133 unmatched preserved](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45158443326); independent full-quarter price and registry S09 does not claim a full-history SQL join |
| `wds.v_mimit_current_daily_price_registry` | LEFT JOIN exact-day **current** original prices to same-source/same-day station registry; source snapshot SHAs retained | MIMIT daily current 2026-11-22 only | **View 019** ([DDL](schema/019_mimit_current_daily_join_view.sql)) | **92,833 real price/registry source joins; 0 unmatched**, [CI #45141029110](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45141029110) |
| `wds.exchange_rates` / `wds.v_exchange_rates_monthly` | ECB EUR/USD original quote dates, source SHA and no-imputation monthly view | ECB (7,141 real rows) | **DDL defined** ([010](schema/010_exchange_rates.sql), [011](schema/011_exchange_rates_monthly_view.sql)) | **CI verified, ephemeral** ([run #45055698229](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45055698229)); persistent DB not verified |
| `wds.oil_market_prices` | Source-aware original oil-market quotations; PK source+date+commodity+currency+unit | EIA Brent (**9,132** real source rows); published refined report observations use distinct DDL 026/028 | **DDL defined** ([012](schema/012_oil_market_prices.sql)) | **Real-data CI verified, ephemeral** ([run #45061330178](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45061330178)); no permanent DB |
| `wds.v_brent_eur_daily` / `wds.v_brent_monthly` | Same-date ECB LEFT JOIN, and observed-day monthly oil-price aggregates | EIA Brent + ECB + MASE monthly | **View DDL** ([013](schema/013_brent_fx_daily_view.sql), [014](schema/014_brent_monthly_view.sql)) | **Real-data CI verified** (6,642 FX matches, 475 oil months, 740 MASE facts); no permanent DB |
| `wds.reported_fuel_market_observations` | Printed original PDF cell; observation ID SHA-256, source+PDF SHA composite FK, separate series/market/product/service/unit/frequency/period | CIF MED + retail margins, separately S09; 3,875 source cells (2,718 + 1,157) | **DDL executed on disposable real SQL Server 2022** ([026](schema/026_reported_fuel_market_observations.sql)) | Full-field equality twice, zero new rows second import, 49 source snapshots, lineage and rollback passed; [real SQL evidence](../fuel-market/refined-wholesale/processed/sql_integration_evidence.json); no persistent DB |
| `wds.v_reported_fuel_market_series` | Source/series/product/market/service/frequency/period/unit agreement; NULL on disagreement | Both independent published series | [027](schema/027_reported_fuel_market_views.sql) real SQL verified | 2,080 series groups exactly matched Python; no arbitrary first-wins |
| `wds.v_mimit_report_components` | Quote and margin from exact same PDF hash, report family, product, period, service, unit | MIMIT structured printed components | [027](schema/027_reported_fuel_market_views.sql) real SQL verified | 1,042 original same-report component pairs exactly matched Python; no full national pump-price arithmetic identity |
| `wds.reported_fuel_market_recovery_observations` | Original 26-column cells; SHA-256 PK, PDF/ZIP provenance, unique PDF/page/locator, original unit, vintage, network and basis | Wholesale + margins (10,147 added cells) | [028](schema/028_reported_fuel_market_recovery.sql) | Real local SQL verified, zero reimports and rollback; [proof](../fuel-market/gap-recovery/recovery_20261125/sql_integration_evidence.json) |
| `wds.v_fuel_market_all_reported` | UNION ALL of base and recovery; explicit corpus and original-unit metadata | Wholesale + margins, 14,022 source cells | [029](schema/029_reported_fuel_market_recovery_views.sql) | All fields and lineage verified, 202 source snapshots |
| `wds.v_fuel_market_all_series` | Exact semantic groups; count, min, max and NULL agreed value on conflict | Both corpora, distinct series and units | [029](schema/029_reported_fuel_market_recovery_views.sql) | 6,566 groups; 36 conflicts retained |
| `wds.v_recovery_report_components` | Designated same-PDF compatible quote/margin pairs, exact period/product/service/network/unit | Recovered MIMIT and FIGISC national cells | [029](schema/029_reported_fuel_market_recovery_views.sql) | 2,348 exact pairs verified |
| `wds.oil_supply_nonzero` / `wds.oil_supply_zero_runs` | All source-observed Eurostat monthly nonzero values + losslessly encoded *numeric* original zeros; source/series/month keys and raw SHA FK | Eurostat stocks and imports (**2,938,609 nonzero + 832,628 zero runs**) | **DDL defined** ([017](schema/017_eurostat_oil_supply.sql)) | **Real-data CI verified** ([run #45068798448](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45068798448)), ephemeral; persistent DB not verified |
| `wds.oil_supply_month_calendar` / `wds.v_oil_supply_all_observed` | Original source monthly axes and observed-only zero-run expansion reconstructing 32,320,255 authentic numeric source observations | Eurostat monthly stocks/imports | **DDL defined** ([017](schema/017_eurostat_oil_supply.sql), [018](schema/018_eurostat_oil_supply_view.sql)) | **Real source CI verified**, missing cells not imputed |
| `wds.oil_production_series` / `wds.oil_production` | All **522** EIA original crude+lease-condensate producer/aggregate monthly+annual source series and **117,527** numeric+missing original facts; primary source SHA, series/geography/period keys | EIA production source / provider-defined OPEC and World aggregates (source folder `opec-production`) | **DDL defined** ([020](schema/020_eia_opec_crude_production.sql)) | **Real-data SQL Server CI verified** ([run #45144469223](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45144469223)); no persistent database |
| `wds.v_eia_opec_world_production` | Same-frequency original EIA provider-defined OPEC and World series, ratio only on numeric same-period observations | EIA OPEC/global production (not original OPEC crude-only/quotas) | **View DDL** ([021](schema/021_eia_opec_crude_production_view.sql)) | **696 real-data same-period OPEC/World matches**, SQL CI verified |
| `wds.incentive_programs` / `wds.policy_events` | Program header and shared dated legal events (program link optional) | ev-incentives (1 program, 28 events); environmental-regulations (35 events; gap recovery 14 events); ev-tax-benefits (12 events); charging-grants (4 programs, 63 events; gap recovery 1 program, 2 events); eu-co2-standards (23 events; gap recovery 10 events); policy sources | **DDL defined** ([048](schema/048_incentive_programs.sql), [049](schema/049_policy_events.sql)) | Disposable SQL Server 2025 (ev-incentives) and 2022 (environmental-regulations), 2026-12-01; disposable SQL Server 2022 (charging-grants), 2026-12-02 |
| `wds.incentive_grant_terms` / `wds.incentive_funding` | Dated grant terms and funding lines per legal act | ev-incentives (171 terms, 110 funding lines); charging-grants (19 terms, 49 funding lines; gap recovery 1 term, 57 funding lines) | **DDL defined** ([050](schema/050_incentive_grant_terms.sql), views [051](schema/051_incentive_views.sql)) | Disposable SQL Server 2025 (ev-incentives), 2026-12-01; disposable SQL Server 2022 (charging-grants), 2026-12-02 |
| `wds.incentive_application_windows` | Application windows per act, Europe/Rome local time; rule text when relative to an unproven publication date | charging-grants (16 windows; gap recovery 1 rule-only window) | **DDL defined** ([059](schema/059_incentive_application_windows.sql)) | Disposable SQL Server 2022 only, 2026-12-02 |
| `wds.incentive_utilization` | Printed point-in-time booking counts, snapshot SHA FK | ecobonus-bookings (79 rows, 74 certified) | **DDL defined** ([052](schema/052_incentive_utilization.sql)) | Disposable SQL Server 2022 only, 2026-12-01 |
| `wds.incentive_utilization_reported` | Utilization figures printed in official text: value in printed unit (bookings, EUR, EUR million, percent, fraction), source approximation word, stated reference date, page publication date, verbatim fragment; unique source + snapshot + program + scope + segment + measure; `incentive_utilization_reported_known_at(@as_of)` from the day after publication | ecobonus-bookings gap recovery (34 rows, two MIMIT releases of 2024) | **DDL defined** ([068](schema/068_incentive_utilization_reported.sql)) | Disposable SQL Server 2022 only, 2026-12-03 |
| `wds.charging_obligations` | Dated charging-infrastructure obligation wordings (EU and Italy); unique source + act + provision + type + scope + metric + period + setting event | afir-charging-mandates (87 rows; gap recovery companion source 4 rows, TEN-T 2024/1679) | **DDL defined** ([055](schema/055_charging_obligations.sql)) | Disposable SQL Server 2022 only, 2026-12-01; gap recovery 2026-12-03 |
| `wds.vehicle_regulation_obligations` | Dated vehicle obligation wordings; unique source + act + provision + type + scope + emission class + period + setting event | environmental-regulations (65 rows, 63 certified; gap recovery companion source 33 rows) | **DDL defined** ([053](schema/053_vehicle_regulation_obligations.sql)) | Disposable SQL Server 2022 only, 2026-12-01 |
| `wds.policy_benefits` | One row per provision text version: payable share or optional reduction ceiling, duration, eligibility window, validity interval, verbatim text | ev-tax-benefits (22 rows: IT national, Piemonte, Valle d'Aosta, Trento, DE, ES); gap recovery under companion ID `POLICIES_AND_INCENTIVES__EV_TAX_BENEFITS_GAP_RECOVERY` (2 rows: Campania 2020-, [certificate](../policies-and-incentives/ev-tax-benefits/gap-recovery/CERTIFICATION_GAP_RECOVERY.md)) | **DDL defined** ([058](schema/058_policy_benefits.sql), [060](schema/060_policy_benefits_validity_basis.sql)) | Disposable SQL Server 2022 only, 2026-12-02; gap recovery 2026-12-03 |
| `wds.fleet_co2_targets` | EU fleet-wide CO2 figures per provision wording, vehicle category (M1/N1), metric and first target year; printed value and original unit; wording validity and end-publication date; `fleet_co2_targets_known_at(@as_of)` | eu-co2-standards (27 rows; gap recovery 28 rows: 2023/1623 absolute 2025/2030 targets, 1999-2000 recommendations, super-credits) | **DDL defined** ([061](schema/061_fleet_co2_targets.sql)) | Disposable SQL Server 2022 only, 2026-12-02 |
| `wds.access_restrictions` / `wds.access_restriction_conditions` / `wds.access_restriction_zone_municipalities` | One rule or planned date per act version; verbatim condition sections; dated zone lists | local-emission-zones (67 / 23 / 560 rows, Lombardy regional acts only; gap recovery 19 / 6 / 0 rows, DGR 4843/2025 Annex 1, companion source) | **DDL defined** ([054](schema/054_access_restrictions.sql)) | Disposable SQL Server 2022 only, 2026-12-01; S09 for a defined subset |
| `wds.ev_registrations` | Source vintage × area/type × frequency × source date × drivetrain; source-defined counts, shares, windows and group flags | Ember (IEA and UNRAE use separate native facts) | [032](schema/032_ev_registrations.sql), real SQL verified for Ember | 47,014 rows; full-field equality, zero reimports |
| `wds.ev_fleet_impact` | Latest-area modelled fleet and annualized energy/oil displacement estimates, separate from observed stock | Ember | [033](schema/033_ev_fleet_impact.sql), real SQL verified | 61 original rows; all reference dates reconciled |
| `wds.v_ember_monthly_ev_share` | Exact vintage/area/month pairing of EV aggregate and all-drivetrain denominator | Ember | [034](schema/034_ev_registrations_view.sql), real SQL verified | 6,355 view rows, 188 retrospective MASE CSV matches |
| `wds.unrae_registration_observations` + `wds.unrae_report_snapshots` | Printed source cells by PDF vintage, page/table/row/column, metric, scope and period; original token, nullable value, quality flags | UNRAE | [035](schema/035_unrae_registration_observations.sql), real SQL Server 2022 verified | 64,169 domestic cells / 229 source PDFs (50,755/199 base + 930/7 R3 + 1,635/5 R4 + 5,198/0 R5 + 176/0 R6 + 1,617/0 R7 + 484/4 R9 + 278/7 R10 + 26/1 R11 + 334/0 R12 + 289/1 R13 + 668/5 R14 + 985/0 R15 + 794/0 R16); full-field equality twice; [base certificate](../electric-mobility/italy-registrations/CERTIFICATION.md), [R16](../electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R16.md) |
| `wds.unrae_european_market_observations` | PDF/page/table/row/column, country or explicit four-market comparator, source metric, annual period and vintage | UNRAE | [047](schema/047_unrae_european_market_observations.sql), real SQL verified | 255 positions, 240 country / 15 comparator; 9 reused snapshots; [R8](../electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R8.md) |
| `wds.v_unrae_monthly_ev_counts` | Restricted exact-label projection of compatible current-month counts; no vintage collapse; not complete historical coverage | UNRAE | [036](schema/036_unrae_registration_views.sql), real SQL verified | 464 rows; 40 Ember and 80 MASE retrospective 2026 matches using certified CSVs in temporary SQL tables |
| `wds.vehicle_fleet` | Typed stock/count or explicitly separate comparison metric by source vintage/physical cell, period, territory, class, fuel and basis | ACI, ISTAT comparison | [037](schema/037_aci_vehicle_fleet.sql), real SQL verified | 30,485 typed positions; [certificate](../electric-mobility/aci-fleet/CERTIFICATION.md) |
| `wds.aci_snapshot_metadata` + `wds.aci_source_sheets` + `wds.aci_source_rows` | Attachment provenance → workbook member/sheet → physical row with JSON cells and hash | ACI | [037](schema/037_aci_vehicle_fleet.sql), real SQL verified | 63 metadata rows (including note/ISTAT), 3,969 sheets, 4,194,257 source rows |
| `wds.aci_stock_matrix_rows` | Count matrix by source sheet/row, typed measures and original header/context JSON | ACI | [037](schema/037_aci_vehicle_fleet.sql), real SQL verified | 3,135,931 rows / 15,576,021 positions; physical readback and SQL field equality passed |
| `wds.v_aci_source_cells` / `wds.v_aci_fleet_matrix_cells` / `wds.v_aci_national_passenger_stock` | Physical cells, source-native counts and exact mapped national passenger-stock facts respectively; overlapping layers | ACI | [038](schema/038_aci_vehicle_fleet_views.sql), real SQL verified | No implicit cross-vintage aggregation |
| `wds.charging_source_documents` | Source/snapshot → original URL and byte-hash occurrence | EAFO; Motus-E | [039](schema/039_charging_infrastructure.sql), real SQL verified | 483 EAFO documents, 449 snapshot hashes (base 470/436 + 5/5 + 8/8); 241 Motus-E documents / 329 source snapshots verified separately |
| `wds.charging_infrastructure` | Geography, source period, metric, unit, regime, original cell; no implicit cross-vintage aggregation | EAFO; Motus-E | [039](schema/039_charging_infrastructure.sql), real SQL verified | 12,162 EAFO positions (10,527 base + 1,514 extension + 121 residual); 1,849 Motus-E positions verified separately |
| `wds.eafo_companion_observations` | Fleet/registration source cells, native share fractions; separate from infrastructure, decimal(38,20) after 046 | EAFO | [039](schema/039_charging_infrastructure.sql), [046](schema/046_eafo_companion_precision.sql), real SQL verified | 5,398 positions (1,056 base + 4,327 extension + 15 residual) |
| `wds.motus_workbook_cells` | Original OOXML physical cell JSON, exact mapped numeric decimal(38,20), composite source/document/snapshot FK | Motus-E | [041](schema/041_motus_workbook_native.sql), real SQL verified | 1,207 raw cells, 762 mapped exact values; real SQL verified |
| `wds.v_motus_charging_observations_exact` | Shared facts with exact native workbook value; source family and section | Motus-E | [041](schema/041_motus_workbook_native.sql), real SQL verified | 1,849 positions; real SQL verified |
| `wds.v_eafo_quarterly_public_points` | AC/DC total only when both numeric, per document/geography/quarter | EAFO | [040](schema/040_charging_infrastructure_views.sql), real SQL verified | 952 rows verified; NULL total if either component missing |
| `wds.eurostat_charging_observations` | Source/snapshot, dataset, native axes, year, unique flat index; original numeric token, flag, nullable DECIMAL(38,12) | Eurostat national charging | [042](schema/042_eurostat_charging.sql), real SQL verified | 4,270 positions; 1,667 numeric, 2,603 without value |
| `wds.v_eurostat_charging_annual_points` | Numeric annual point totals by original dataset code and geography; no cross-table sum | Eurostat national charging | [042](schema/042_eurostat_charging.sql), real SQL verified | 316 positions; 158 matched totals across cubes; select one dataset per series |
| `wds.iea_ev_observations` | Source/snapshot/physical locator; edition, native region/category/parameter/mode/powertrain/year/unit, original value and DECIMAL(38,23), PDF coordinates | IEA Global EV Trends + Vehicle Affordability | [043](schema/043_iea_ev_observations.sql), [045](schema/045_iea_affordability.sql), real joint SQL verified | 108,874 positions: 60,285 trends (57,201 numeric / 3,084 blank) + 48,589 affordability |
| `wds.v_iea_ev_2026_canonical` / `wds.v_iea_ev_historical` / `wds.v_iea_ev_projections` / `wds.v_iea_ev_legacy` | Source-isolated workbook per-snapshot deduplication, valid historical subset, separated scenarios and original legacy numeric cells | IEA Global EV Trends | [043](schema/043_iea_ev_observations.sql), [045](schema/045_iea_affordability.sql), full joint regression verified | 26,778 / 25,512 / 1,261 / 3,615 respectively; views overlap, not additive |
| `wds.mimit_charging_reports` | Source/snapshot, report month, live or archived acquisition, archive hash, URLs, capture and unverified PDF creation timestamps | MIMIT | [044](schema/044_mimit_charging.sql), real SQL verified | 14 report metadata rows |
| `wds.mimit_charging_observations` | Source/snapshot/physical locator, report and observation month, metric, class, group, basis, unit, value and token, method, working allowance and coordinates | MIMIT | [044](schema/044_mimit_charging.sql), real SQL verified | 4,188 selected facts; 346 printed values/labels, 3,842 estimates |
| `wds.v_mimit_charging_exact_prices` / `wds.v_mimit_charging_estimates` / `wds.v_mimit_charging_headlines` / `wds.v_mimit_charging_survey` | Latest exact and estimated series plus vintage-specific headlines and survey facts | MIMIT | [044](schema/044_mimit_charging.sql), real SQL verified | 166 / 667 / 70 / 74; overlapping views, not additive |
| `wds.iea_chart_documents` → `wds.iea_chart_observations` | Shared source/snapshot FK, chart-native CSV or options point/component coordinates, signed decimal and explicit missing state | IEA Vehicle Affordability | [045](schema/045_iea_affordability.sql), real SQL verified | 33 charts, 1,551 positions (1,346 numeric); no harmonized chart-cube claim |
| `wds.v_iea_affordability_annual` / `wds.v_iea_affordability_price_means` / `wds.v_iea_chart_numeric_positions` | Canonical workbook price + API sample-sales, named geography means, native numeric chart positions | IEA Vehicle Affordability | [045](schema/045_iea_affordability.sql), real SQL verified | 26,007 / 3,072 / 1,346 rows; overlapping views, not additive |
| `wds.electricity_prices` | Source snapshot × full original series dimensions × semester; raw token, flag, nullable DECIMAL(19,4), original cell coordinates | Eurostat household prices | [030](schema/030_electricity_prices.sql), real SQL verified | 239,085 cells incl 155,160 missing; exact lineage; zero reimports |
| `wds.v_household_electricity_eur_kwh` | Modern consumption bands, EUR/kWh including taxes, numeric values, from 2007-S2; original vintage retained | Eurostat household prices | [031](schema/031_electricity_prices_view.sql), real SQL verified | 7,805 rows; 444 retrospective MASE monthly-price pairs tested against certified CSV in temporary table |
| `wds.fuel_demand` / `wds.cat4_euro_*` / `wds.cat4_istat_*` / `wds.cat4_document_*` | Consumption and contextual native variables | MASE, ISTAT, Eurostat, MIT | 078–080 scoped SQL verified | Permanent integrated deployment pending |
| `wds.news_events` | MIMIT press items, one row per item: verbatim title, body, section, tags, attachment URLs, published text/date and `datetime` attribute (precision flag), last-update block, listing date; `event_date` only when the text states it; retrieval time via `source_snapshots`. Natural key `(source_id, publisher, item_url, published_date)`, PK `(source_id, source_snapshot_sha256, item_url)`. S06 (2026-12-04) adds `publisher_country` (`IT`), `available_from_date` (published_date + 1 day, Europe/Rome; decision D15: `published_at_precision = day`) and `event_date_status` / `event_date_quoted` / `event_date_rule_version` | official-press (GDELT closed by Category 5 decision D13) | **DDL defined** ([071](schema/071_news_events.sql), S07 2026-12-04; `item_url nvarchar(400)`, not the S06 proposal 1024, OP-013), real SQL verified; `news_events_known_at(@as_of)` (visible from `available_from_date` only) | Disposable SQL Server 2022 (RTM-CU28), 2026-12-04: 1,799 rows, loader twice (second pass 0), 13 S07 checks, 11 negative checks (trailing space, duplicate PK and natural key, FKs, CHECKs), Category 2 / policy-timeline / eu-sanctions unchanged; [S07 log](../events-and-news/official-press/processed/S07_SQL_RUN.log); S08: no leakage of the three as-of functions on every day 2022-10-21..2026-12-06 (4 negative leakage checks detected), RQ1 joins with policy-timeline / eu-sanctions acts, view `v_official_press_monthly_mase` ([072](schema/072_official_press_monthly_view.sql), MASE monthly by `available_from_date`, 740 rows equal to values computed from the CSVs) PASS, [S08 log](../events-and-news/official-press/processed/S08_SQL_RUN.log); **S09 certified** `official-press-S09-v1` (2026-12-04 regression rerun: S07 log now with 72 migrations, S08 log byte-identical) for 1,769 of 1,799 items; 30 items updated after publication loaded but excluded (OP-015, decision D17), listed in `processed/s09_certified_rows.csv`, not in a column ([certificate](../events-and-news/official-press/CERTIFICATION.md)); no persistent deployment Post-S09 P05 (2026-12-05), not loaded: companion source `EVENTS_AND_NEWS__OFFICIAL_PRESS_GAP_RECOVERY`, 1 item after the v1 listing read, no DDL change. |
| `wds.news_event_act_links` / `wds.news_event_relevance` | Derived: press item → cited act event in 049 (`effective_date` read from the linked event, never from press text); each candidate carries `link_status` (`confirmed` / `rejected` / `unverified`), `evidence_basis` and `evidence`, and only `confirmed` rows are links (type+number+year or CELEX with the act heading in the stored source; date-only only on document-level evidence, S05); relevance class per `rule_version` (D10 keyword rule; D15: v2 adopted, `is_adopted_rule = 1`, v1 kept with its `rule_file_sha256`). S06: a link row also carries `linked_source_snapshot_sha256`, needed for the FK to the 049 key `(source_id, source_snapshot_sha256, event_code)` | official-press | **DDL defined** ([071](schema/071_news_events.sql), S07 2026-12-04): FK to `news_events` and to the 049 key (049 unchanged, nothing written to `policy_events`); `CHECK link_status = 'confirmed'`; one adopted rule per item by filtered unique index; `news_event_relevance_known_at(@as_of)`, `news_event_act_links_known_at(@as_of)` (item available and act published) | Same run: 7 links (all 7 targets already loaded by policy-timeline 1, ev-incentives 5, charging-grants 1; 6 visible as of 2026-12-05, OP-014) and 3,598 relevance rows; S08: link visibility checked on every day, OP-014 link never visible (provisional default), content of 30 updated items restricted (OP-015); S09: 3 of 7 links certified (OP-014 link and the 3 links of OP-015 items excluded) and the 1,769 adopted v2 relevance rows of certified items (v1 kept, not certified; keyword rule, not human-reviewed, D15); no persistent deployment |
| `wds.news_snapshot_lineage` | Companion of `wds.source_snapshots` (001, unchanged) for official-press: original URL, kind (item/listing), bytes, raw manifest, GitHub Release tag/asset name/asset ID/asset SHA-256 (key: source, snapshot_sha256; FK to `source_snapshots`; decision D16) | official-press | **DDL defined** ([071](schema/071_news_events.sql)), real SQL verified | Same run: 1,889 rows (1,799 item + 90 listing pages) |
| `wds.market_events` → `wds.market_event_decisions` / `wds.market_event_quantities` | OPEC releases, one row per release (key: source, `release_key` = URL slug): verbatim headline, series, meeting body/number, published date, event date only by `event_date_rule_v1` (intro phrase 0-3 days before publication, 0-45 for Conference resolutions; with its verbatim phrase and rule name), place, owner's save time, OPEC attribution; no full text ([D19](../events-and-news/S02_OPEC_TERMS_DECISION_20261204.md)). Decisions: one row per decision statement (type, quantity and unit as printed, effective-from phrase/date). Quantities: one row per production-table value cell (key adds `row`, `col` = value column): row label and column header as printed, value text as printed, `reading` (`html_cells`, `pdf_words`, `pdf_words_paired_by_order`, `transcribed_from_image`), numeric value (S06), `unit` + `unit_source` (`printed`, or `inferred` = tb/d, [D20](../events-and-news/S05_OPEC_DECISIONS_20261205.md)), `flag` (for example OD-013, excluded from certification), page, file SHA-256. S06 (2026-12-05) adds: events `available_from_date` (published date + 1 day, Europe/Rome, [D21](../events-and-news/S06_OPEC_DECISIONS_20261205.md); the only join time), `meeting_body` / `meeting_number`, `snapshot_file`; quantities `entity_type`, `country_code` (ISO 3166-1 alpha-3) or `group_code` (no membership reconstruction), `measure`, `period_label` / `period_start` / `period_end` / `effective_from` / `period_rule` (only when the header states them), `value_numeric` (DECIMAL-ready, not converted), `note`, `certifiable` (0 for OD-013 and OD-018 cells); decisions `statement_text` (one clause, at most 240 characters), `extraction_rule`, `owner_review`, `certifiable` (0 until the owner's review, OD-020). Decision rows revised by [D22](../events-and-news/S06_OPEC_DECISIONS_20261205.md) item 1 (`normalization_rules_v2`, 2026-12-05): one row per decision clause (quantity may be empty); `decision_type` vocabulary `increase`, `decrease`, `level`, `maintain`, `extension`, `compensation`, `reaffirmation`, `adjustment` (direction not stated; `other` reserved), replacing v1 `cut` / `increase` / `extension` / `compensation` / `other`; same columns. Owner review of the v2 sample (OD-020, 2026-12-05, 30/30 OK): `owner_review` `sample_checked_ok` (30) / `accepted_by_sample` (112), all 142 certifiable | opec-decisions (D2 a, D18, D19, D20, D21, D22) | **DDL defined** ([073](schema/073_market_events.sql), S07 2026-12-05), real SQL verified: PK events `(source_id, release_key)`, decisions `+ decision_index`, quantities `+ table_ref, row, col`; FKs children → `market_events` and every row → its file in `wds.source_snapshots`; CHECKs `available_from_date = published_date + 1 day`, event date with phrase and not after publication, v2 type vocabulary, `certifiable` tied to `owner_review` (decisions) and to `flag` (cells), inferred unit only `tb/d`, real months for periods, D19 attribution; `market_events_known_at(@as_of)`, `market_event_decisions_known_at(@as_of)`, `market_event_quantities_known_at(@as_of)` (visible from `available_from_date` only). Logical design S04/S06: [S06 section](../events-and-news/opec-decisions/README.md#s06-normalization-2026-12-05) | Disposable SQL Server 2022 (RTM-CU28), 2026-12-05: 240 / 142 / 2,250 rows, loader twice (second pass 0), 14 S07 checks, full round trip of every row, 14 negative checks, other rows unchanged; [S07 log](../events-and-news/opec-decisions/processed/S07_SQL_RUN.log); S08 (2026-12-05): analysis views of [074](schema/074_opec_decisions_analysis_views.sql) (row below), 22/22 S08 checks with Brent, MASE monthly and EIA production loaded, [S08 log](../events-and-news/opec-decisions/processed/S08_SQL_RUN.log); after D23, 075 v2 target views and 28/28 S08 checks; S09 (2026-12-05): S07 rerun with 75 migrations, certificate prepared for 240 / 142 / 2,175 of 2,250 rows (75 OD-013/OD-018 cells excluded), **Analysis Ready, human review approved by the owner 2026-12-05** ([certificate](../events-and-news/opec-decisions/CERTIFICATION.md)); no persistent deployment |
| `wds.market_event_snapshot_lineage` | Companion of `wds.source_snapshots` (001, unchanged) for opec-decisions: URL (none for page images), manifest kind (`release_page` / `attachment` / `page_asset`), linked-from page, bytes, saved by, saving method, raw manifest, `storage = owner_local_only (D19)` (CHECK; no GitHub Release asset, the OPEC files stay on the owner's PC) (key: source, snapshot_sha256; FK to `source_snapshots`) | opec-decisions | **DDL defined** ([073](schema/073_market_events.sql)), real SQL verified | Same run: 296 rows (240 release pages, 18 PDFs, 38 page images) |
| `wds.opec_decisions_first_publication_known_at(@as_of)` / `wds.v_opec_decisions_first_publication` / `wds.v_opec_decisions_monthly` / `wds.v_opec_target_production_country_month` / `wds.v_opec_target_vs_eia_country_month` | S08 analysis views over 073 and 020, no table: decision rows with `repeat_rule_v1` and `is_first_publication` (nothing deleted; only rows available on `@as_of` compared); monthly decision features by month of `available_from_date` (releases, decisions, first publications by type, signed changes only within one printed unit, certifiable / restricted cells); country-month targets (certifiable ISO3 cells, `required_production` / `production_level`, unit `tb/d` only, one stated month, `known_at_month_start`, `latest_known_at_month_start`); the same targets next to EIA monthly production of the same ISO3 country and month with `ratio_eia_to_target` (descriptive; groups never joined) | opec-decisions (D19, D20, D21) | **DDL defined** ([074](schema/074_opec_decisions_analysis_views.sql), S08 2026-12-05), real SQL verified | Disposable SQL Server 2022 (RTM-CU28), 2026-12-05: 142 decision rows (3 repeats, 139 first publications), 297 monthly rows (2002-03..2026-11), 732 target cells (716 with an EIA value); 22/22 S08 checks (as-of equality at every month boundary and publication date, month-end publication in the next month, ISO3 codes all in EIA, month grain with MASE monthly and `v_brent_monthly`, median EIA/target ratio in 0.5-2, restricted and non-`tb/d` cells excluded); views equal to values computed from the CSVs; 074 applied twice unchanged; [S08 log](../events-and-news/opec-decisions/processed/S08_SQL_RUN.log); repeat rule confirmed by D23 item 1 (counts use first publications); S09 certificate `opec-decisions-S09-v1`, Analysis Ready (human review approved by the owner 2026-12-05) ([certificate](../events-and-news/opec-decisions/CERTIFICATION.md)); no persistent deployment |
| `wds.v_opec_target_production_country_month_v2` / `wds.v_opec_target_vs_eia_country_month_v2` | D23 item 2 (2026-12-05): the 074 target views with unit `tb/d` or `kbd` (`kbd` read as `tb/d`, no conversion; column `unit_as_printed`, facts keep `kbd`); `t/b`, `b/d`, ranges and headers without one stated month out; same leakage rules; EIA comparison descriptive | opec-decisions ([D23](../events-and-news/S08_OPEC_DECISIONS_20261205.md)) | **DDL defined** ([075](schema/075_opec_target_views_v2.sql), 2026-12-05), real SQL verified; 074 views unchanged | Disposable SQL Server 2022 (RTM-CU28), 2026-12-05: 796 cells (732 `tb/d` + 64 `kbd`), 780 with an EIA value; 6 S08 checks for 075 (28/28 in total), view equal to values computed from the CSVs, 075 applied twice unchanged; [S08 log](../events-and-news/opec-decisions/processed/S08_SQL_RUN.log); S09 certificate `opec-decisions-S09-v1`, Analysis Ready (human review approved by the owner 2026-12-05) ([certificate](../events-and-news/opec-decisions/CERTIFICATION.md)); no persistent deployment |
| `wds.policy_events` (Category 5) | EU sanctions acts (Russia, Iran) and Italian fuel-price acts; `event_code` `RU:<CELEX>` or `IR:<CELEX>` / `IT:<codice_redazionale>:<article>.<sub-article>` | eu-sanctions, policy-timeline | **Logical** (S04, 2026-12-03): reuse of [049](schema/049_policy_events.sql), no DDL change. policy-timeline: **DDL defined, real SQL verified** (S07, 2026-12-04; rerun after D7): 290 events loaded additively, 049 unchanged; S09 certified for 191 of them (PT-017) | policy-timeline: disposable SQL Server 2022 (RTM-CU28), 2026-12-04, with the 16 Category 2 loaders; [log](../events-and-news/policy-timeline/processed/S07_SQL_RUN.log). eu-sanctions: **real SQL verified** (S07, 2026-12-04): 307 events loaded additively, 049 unchanged, 0 acts shared with other sources; [log](../events-and-news/eu-sanctions/processed/S07_SQL_RUN.log); S08: `sanction_events_known_at(@as_of)` (OJ date only), no leakage at 179 publication dates, [S08 log](../events-and-news/eu-sanctions/processed/S08_SQL_RUN.log) Post-S09 (2026-12-05): companion source `EVENTS_AND_NEWS__POLICY_TIMELINE_GAP_RECOVERY` (94 events, codes `IT:<codice>:<art>.<sub>:v1`, `…:p<k>`, `…:p<k>:v1`), no DDL change, **loaded and real SQL verified** (P06: disposable SQL Server 2022 RTM-CU28, all 77 migrations, loader twice, exact readback, Category 2 overlap only L. 190/2014, [P06 log](../events-and-news/policy-timeline/gap-recovery/P06_SQL_RUN.log)); **57 events certified** `policy-timeline-S09-v1+post-s09-r1` ([post-S09 certificate](../events-and-news/policy-timeline/gap-recovery/CERTIFICATION_POST_S09.md)). |
| `wds.sanction_energy_provisions` | Energy-trade provisions of EU sanctions acts: provision_ref (ELI unit), measure_type, product_terms, cn_codes, dated_phrases (verbatim), application_date / transition_end_date each with its verbatim phrase, quoted_text nvarchar(max) (key: source, sha, event_code, provision_ref; FK to the act in 049 and to `source_snapshots`) | eu-sanctions | **DDL defined** ([070](schema/070_sanction_energy_provisions.sql)), real SQL verified; S08: `sanction_energy_provisions_known_at(@as_of)`, `sanction_act_regimes_known_at(@as_of)`, `v_sanction_events_brent` (EIA Brent around each OJ date) and `v_sanction_monthly_mase` (MASE monthly join by publication date) | Disposable SQL Server 2022 (RTM-CU28), 2026-12-04: 466 rows, loader twice (second pass 0), 4 negative checks, Category 2 and policy-timeline unchanged; [S07 log](../events-and-news/eu-sanctions/processed/S07_SQL_RUN.log); S08 no-leakage checks and full Brent (307 acts) / MASE (740 rows) view comparisons PASS, [S08 log](../events-and-news/eu-sanctions/processed/S08_SQL_RUN.log); **S09 certified** `eu-sanctions-S09-v1` (2026-12-04 regression rerun, [certificate](../events-and-news/eu-sanctions/CERTIFICATION.md)); no persistent deployment |
| `wds.sanction_act_regimes` | Sanctions regime(s) of each act event: regime, is_principal, basis (key: source, sha, event_code, regime; FK to 049; one principal per event by filtered unique index) | eu-sanctions | **DDL defined** ([070](schema/070_sanction_energy_provisions.sql)), real SQL verified | Same run: 310 rows (307 principal + 3 `IR` relation rows, EUS-008); S09 certified with the same version; no persistent deployment |
| `wds.sanction_energy_provisions_by_reference` | Post-S09 EUS-005 rows: provisions whose product terms come from the provision the act amends or renews (rule `by_reference_v1`); 070 columns plus `product_terms_basis` (verbatim phrase -> target v1 provisions; key: source, sha, event_code, provision_ref; FK to the act in 049). As-of function `sanction_energy_provisions_by_reference_known_at(@as_of)` (OJ date only) | eu-sanctions | **DDL defined** ([076](schema/076_sanction_provisions_by_reference.sql), 2026-12-05), real SQL verified | Disposable SQL Server 2022 (RTM-CU28), 2026-12-05: 7 rows under the v1 source ID, loader twice (second pass 0), exact readback, 11/11 checks, 5 negative checks, 070 (466 rows) and every other source unchanged; [P06 log](../events-and-news/eu-sanctions/gap-recovery/P06_SQL_RUN.log); **certified** `eu-sanctions-S09-v1+post-s09-r1` ([post-S09 certificate](../events-and-news/eu-sanctions/gap-recovery/CERTIFICATION_POST_S09.md)); no persistent deployment |
| `wds.fuel_excise_rates` | Italian excise rate phrases as printed (key: source, sha, event_code, rate_index; FK to the setting event in 049 and to `source_snapshots`) | policy-timeline | **DDL defined** ([069](schema/069_fuel_excise_rates.sql)), real SQL verified; S08: `policy_timeline_events_known_at(@as_of)`, `fuel_excise_rates_known_at(@as_of)` and `v_policy_timeline_monthly_excise` (MASE monthly join by publication date) | Disposable SQL Server 2022 (RTM-CU28), 2026-12-04, rerun after D7: 421 rows, loader twice, 3 negative checks (one for trailing spaces), Category 2 and 070 unchanged; [S07 log](../events-and-news/policy-timeline/processed/S07_SQL_RUN.log); S08 no-leakage checks at every publication date and MASE monthly join (740 rows) PASS, [S08 log](../events-and-news/policy-timeline/processed/S08_SQL_RUN.log); **S09 certified** `policy-timeline-S09-v1` (2026-12-04 regression rerun, byte-identical logs) for 191 of 290 events and 287 of 421 rates; 99 events / 134 rates loaded but excluded (text version later than entry into force, PT-017), listed in `processed/s09_certified_rows.csv`, not in a column ([certificate](../events-and-news/policy-timeline/CERTIFICATION.md)); no persistent deployment Post-S09 (2026-12-05): 144 rate phrases under `EVENTS_AND_NEWS__POLICY_TIMELINE_GAP_RECOVERY`, FK to the companion events, loaded and real SQL verified (P06); 88 certified with their events ([post-S09 certificate](../events-and-news/policy-timeline/gap-recovery/CERTIFICATION_POST_S09.md)). `v_policy_timeline_monthly_excise` redefined by [077](schema/077_policy_timeline_monthly_view_act_key.sql) (PT-018: act key never negative; same results, v1 rows only). |

The authoritative *source-to-table* mapping for all 43 dataset directories is [source_catalog.csv](source_catalog.csv), also summarized in each dataset/category README. Candidates are architectural placeholders, not empty deployed tables.

## MIMIT historical station prices — shared schema design

[Dataset README](../fuel-market/mimit-station-prices/README.md) · [28-quarter archive manifest](../fuel-market/mimit-station-prices/manifest/archives_2019_2025.csv) · [DDL design](schema/007_station_fuel_prices.sql)

A daily station price is **not** a national aggregate. It requires its own table and retains individual station ID, raw fuel label, service mode, as-of-08:00 snapshot date and original `dtComu`. Quarterly `tar.gz` SHA-256 plus the raw member filename provide lineage to the precise daily source. Historical registry fields are now designed in `wds.stations` (ID only) and `wds.station_registry_snapshots` (daily manager, brand, location). [View 009](schema/009_station_price_registry_view.sql) preserves all station-price rows through LEFT JOIN on matching date+station ID; no later labels are retroactively applied. The view has since been executed in ephemeral real SQL Server 2022 with 137,247 original historical price facts from two daily source snapshots; all 133 unmatched cases retain NULL geography.

**Evidence:** Source structure verified against official MIMIT metadata. The [full two-feed archive plan](../fuel-market/mimit-station-prices/manifest/archives_2015_2026_planned.csv) tracks 47 historic quarters from 2015-Q1 through 2026-Q3 (94 separate price/station-registry files). The 2019–2025 [manifest](../fuel-market/mimit-station-prices/manifest/archives_2019_2025.csv) enumerates 28 exact official links and listed quarter sizes. A [successful SQL Server schema CI test](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/44908303611) checks the canonical table's constraints and repeatable DDL using **only synthetic records**; all 94 original archives are now retained and verified in [GitHub Releases](../fuel-market/mimit-station-prices/manifest/github_release_assets.json). The [real 2019-Q1 price source profile](../fuel-market/mimit-station-prices/processed/2019_Q1_source_profile.json) verifies 90 daily files and 8,398,152 raw records, and identifies 487 suspicious standard-fuel prices ≤0.010 EUR/L. All 47 original source quarters have since been source-profiled, and the separate historical station registry is S09 after complete original SQL verification. Historical station prices are independently S09; see [historical price S09 certificate](../fuel-market/mimit-station-prices/CERTIFICATION.md). The station schema and temporal view have been [successfully executed in disposable SQL Server](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45047392459) with synthetic rows; **94,609,790 historical registry source facts were SQL-validated in disposable SQL Server 2022; no permanent database has been deployed**.

## UNSD national refinery capacity — S09 real original source, 1990–2024

[Full original-country/year UNSD S09 certificate](../fuel-market/refinery-capacity/CERTIFICATION.md) · [successful real SQL Server #45148800831](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45148800831).

The complete first-party UNdata/UNSD Energy Statistics export contains **4,045** observed national/area crude petroleum refinery-capacity values for **146** country/area name strings during **1990–2024** (2024 **partial: only 27** original areas), all in the original unit **`Metric tons,  thousand`**. The source has **685** original footnote-`1` `Estimate` rows and **10** genuine numeric zeros. Its original ZIP SHA `2cbe427064dc46dba5f48d367d41df49cf0c95b5a1f10b7c00e73c3a1b447aa1` and original CSV member SHA are fixed and audited.

- [DDL 022](schema/022_undata_refinery_capacity.sql): `wds.refinery_capacity`, **original exact country/area string + year + source** keys, source-SHA FK, original member SHA, exact original quantity string, published source unit, two separately retained (same-named) source note columns, `Estimate` indicator and derived decimal quantity (not an invented per-day capacity).
- [View 023](schema/023_undata_refinery_capacity_view.sql): preserves 4,045 real source observations, produces **3,898** meaningful consecutive-year changes only where immediately consecutive actual source years exist. Missing countries in 2024 and source-absent years are **not zero-filled**.
- Real SQL Server 2022 on GitHub Actions compared all **4,045** original source strings/values/flags, second load inserted **0** rows, deliberate source corruption was detected and rolled back.
- **Previous Concawe logical S04 plan** `refineries`, `primary_capacity_kbbl_cd`, `pct_eu_total`, `biorefineries`, proposed `country_code` mapping and the old `dbo.Refineries` loader are **not certified** and must not be mistaken for source-backed UNSD fields. The old `raw/dashboard_data_EU.xlsx` holds EV charging data; `raw/refineries_extracted.txt` lacks original provenance. Both retained, **not ingested**.
- No permanent database installed: CI certification used a disposable SQL Server 2022. The overall 1970 lower bound is limited by the UNdata first published **1990** source year.

## MASE monthly: defined mapping

[Dataset README](../fuel-market/mase-monthly-prices/README.md) · [Source JSON](../fuel-market/mase-monthly-prices/raw/prezzi_carburanti_mensili_dati_completi_dal_1996_a_20261118.json) · [Normalized CSV](../fuel-market/mase-monthly-prices/processed/fuel_prices_monthly_all.csv) · [QA report](../fuel-market/mase-monthly-prices/processed/validation_report.json).

| Normalized CSV field | Target `wds.fuel_prices` | Rule |
| --- | --- | --- |
| `source_id` | `source_id` | Constant `MASE_MONTHLY_FUEL_PRICES`; FK to `data_sources` |
| Validation report `source_sha256` | `source_snapshot_sha256` | FK to `source_snapshots`, snapshot registered before insert |
| `date` | `period_start` | First day of reference month |
| `country_code`, `frequency` | Same named columns | `IT`, `month` |
| `fuel_type`, `service_mode` | Same named columns | `petrol`/`diesel`, `self_service` |
| Dataset source convention | `fuel_grade` | `source_defined`, until an independently documented grade exists |
| `product_code` | `source_product_code` | MASE product code 1 or 2, NOT a cross-source fuel ID |
| `retail_price_eur_l`, `net_price_eur_l`, `vat_eur_l`, `excise_eur_l` | Same named columns | Already scaled from EUR/1,000 L to EUR/L in processed CSV |

The SQL schema maps the **processed** CSV (not the original JSON); its monetary fields use `DECIMAL(12,5)`. Exactly 740 monthly petrol/diesel rows are present in that export, including 168 study-window rows (2019–2025). The source has reached **S09 for historical analysis** after verified canonical SQL integration on an ephemeral SQL Server (see [CERTIFICATION.md](../fuel-market/mase-monthly-prices/CERTIFICATION.md)); a persistent shared database has not been provisioned.

## MASE weekly: shared table, different source ID and grain

[Dataset README](../fuel-market/mase-weekly-prices/README.md) · [S09 certification](../fuel-market/mase-weekly-prices/CERTIFICATION.md) · [QA](../fuel-market/mase-weekly-prices/processed/validation_report.json) · [monthly reconciliation](../fuel-market/mase-weekly-prices/processed/monthly_reconciliation.json)

| Original / normalized value | Shared `wds.fuel_prices` field |
| --- | --- |
| `FUEL_MARKET__MASE_WEEKLY_PRICES` | `source_id` (source-specific FK), distinct from monthly |
| Original MASE weekly raw SHA-256 | `source_snapshot_sha256` (FK to exact original JSON) |
| Reference Monday `date` | `period_start`, `frequency='week'` |
| Source `DATA_RILEVAZIONE` / CSV `report_date` | Nullable `source_report_date` (via migration 005) |
| `BENZINA`/`GASOLIO_AUTO` | `fuel_type`, `source_product_code`, `fuel_grade='source_defined'` |
| Official price ÷ 1000 | `retail_price_eur_l DECIMAL(12,5)` |
| Absent source tax components | SQL **NULL**, not calculated or zero-filled |

**Verified SQL coexistence:** [MASE combined integration run](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/44904904171) inserted 740 monthly plus 2,206 weekly observations into the *same* table. All 2,946 identities survived, and the weekly analytical view preserves the 726 historical study rows and reporting dates. The weekly raw series contains two missing 2019 reference weeks and does not prove publication timestamps for forecast backtests.

### 2019–2025 S04 historical source evidence

[Full-year 2019 source QA](../fuel-market/mimit-station-registry/processed/2019_source_year_summary.json) records 365 physically present daily price CSVs, **363 usable daily price snapshots**, 34,787,377 actual price facts, 8,316,189 historical registry station-days and **99.91639%** exact-date price-row match rate. The two original CSVs dated 2019-10-03 and 2019-10-04 contain only repeated extraction metadata (316 copies each) and **no prices**; this is an open original-source coverage gap. Never assert complete 365-day price data or create artificial replacement observations.

The SQL schema/LEFT JOIN is CI-tested against synthetic records and protects unmatched prices. **Historical S04 milestone only.** Both datasets were subsequently independently verified in SQL Server 2022 over all 47 source quarters and certified S09, without persistent deployment.
**2020 source evidence:** [real 2020 yearly QA](../fuel-market/mimit-station-registry/processed/2020_source_year_summary.json) verifies **36,175,861** price rows, **8,608,524** registry station-day rows, **36,044,707** same-day joins and **131,154** unmatched prices. Of 366 physically present daily price files, only **364** contain usable observations (2020-05-07, 2020-12-25 metadata-only). Q2 registry contains a metadata-only duplicate and a valid same-day member; Q3 prices contain two byte-identical valid September 9 entries. Their SHA-256s, TAR offsets and decision rules are recorded in source QA. Historical station registry source facts from 47 original quarters have since been SQL-verified; the full historical station-price series is also S09, with no permanent WDS database populated.

**Full core study-source profile:** the [2019–2025 research-window report](../fuel-market/mimit-station-registry/processed/2019_2025_research_window_source_QA.json) is derived from **28 original price/registry quarter pairs** with exact archive SHA-256 provenance. There are **239,893,681** parseable price rows, **58,428,233** parseable registry station-day rows, **239,187,127** matching exact-day prices and **706,554** unmatched prices retained by the LEFT JOIN. Nine dates have no usable original price observations. Raw originals also have **12,928** malformed registry rows and **6** nonparseable price lines (four malformed + two invalid IDs) in 2022. These are **S05 source-quality issues** and do not establish a certified real SQL load. The 19 extra original quarter-pairs (2015–2018/2026) have subsequently been source-profiled; the historical station registry is now S09.

## Updates to this inventory

At **S04**, add/adjust the logical entity and source mapping. At **S07**, create or migrate the canonical SQL table, record the execution/migration and confirm its existence/constraints in the real DB. Keep this inventory aligned with the per-source README and source catalog; never infer deployment from an unexecuted SQL file.

### Historical station-price original S09 (2026-11-24)

385,935,154 canonical original price facts were field-by-field verified in SQL Server 2022 across all 47 original quarters: 42 successful historical hosted jobs plus five local Developer-edition tests. Exactly 196 anomalous source observations are quarantined and three identical original duplicates are accounted for. Tests used isolated disposable databases, not a persistent WDS instance. The two-date SQL join evidence remains distinct from the full-price tests. [historical price S09 certificate](../fuel-market/mimit-station-prices/CERTIFICATION.md). Original fuel labels remain exact; unclassified labels have NULL mapped family/unit. Source-price date gaps and original-source exceptions are retained rather than imputed.

### Reported CIF MED and gross distribution margins — S09 (2026-11-25)

[Wholesale certification](../fuel-market/refined-wholesale/CERTIFICATION.md) · [Margin certification](../fuel-market/retail-margins/CERTIFICATION.md). The 026 table and 027 views have now been executed and independently reconciled against the expected Python results in owner-run disposable SQL Server 2022. All 3,875 structured original cells are source-vintage-aware, with separate source IDs, exact PDF lineage and published decimal text. The daily Brent table 012 is unchanged. `ddl_defined` denotes a versioned physical definition, not a permanent database deployment. Missing report vintages and source semantics remain documented in the respective READMEs.

## Additive fuel-market historical recovery — DDL 028/029 (2026-11-26)

[028](schema/028_reported_fuel_market_recovery.sql) defines `wds.reported_fuel_market_recovery_observations`: 26 columns, original printed number/unit and normalized value, exact PDF/ZIP provenance, page/cell key, publication vintage, market, service, network, measure and delivery basis, product, frequency and period. The PK is `observation_id`, unique physical cell is (source_snapshot_sha256, pdf_page, locator), and the composite FK to `wds.source_snapshots` preserves both existing source IDs. The certified 026 table is unchanged. [Source catalog](source_catalog.csv) records both 026 and 028 targets under the same two source IDs; recovery is not a separate catalog source.

[029](schema/029_reported_fuel_market_recovery_views.sql): `wds.v_fuel_market_all_reported` combines base and recovery with explicit corpus, `wds.v_fuel_market_all_series` retains evidence count and range with NULL agreed value on conflict, and `wds.v_recovery_report_components` joins only compatible same-PDF period/product/service/network/unit and designated series pairs. FOB, CIF and incompatible margin definitions stay separate. No unverified vintage overrides or unit guesses.

Offline recovery preflight: 10,147 original cells, 153 snapshots, 4,582 semantic groups, 36 conflicting groups, 2,348 pairs. [Proof](../fuel-market/gap-recovery/recovery_20261125/recovery_sql_preflight.json). Combined real SQL result: 14,022 observations and 202 source-ID/PDF snapshots. [Owner-run real SQL runner](../fuel-market/gap-recovery/run_gap_sql_local.py) executed successfully on the owner's PC. Base 026/027 real SQL certification remains intact; no persistent deployment; additive S09 passed.

```mermaid
erDiagram
    DATA_SOURCES ||--o{ SOURCE_SNAPSHOTS : identifies
    SOURCE_SNAPSHOTS ||--o{ REPORTED_FUEL_MARKET_OBSERVATIONS : original_base
    SOURCE_SNAPSHOTS ||--o{ REPORTED_FUEL_MARKET_RECOVERY_OBSERVATIONS : original_recovery
    REPORTED_FUEL_MARKET_RECOVERY_OBSERVATIONS {
        char observation_id PK
        varchar source_id FK
        char source_snapshot_sha256 FK
        char source_archive_sha256
        varchar series
        varchar product
        nvarchar market
        varchar service
        nvarchar network
        nvarchar measure_basis
        nvarchar delivery_basis
        date period_start
        date period_end
        varchar original_unit
        varchar unit
        decimal value
        int pdf_page
        nvarchar locator
    }
```

### Final recovery integration proof — 2026-11-26

**Real SQL Server 2022 Developer 16.0.4325.4 passed** at tested commit `9a839e0a87e1ea36d610b03b65a669db33bc6cc3`. DDL 028/029 executed with the corrected matching binary unit collations. 3,875 base and 10,147 additive original cells, 0 duplicate reimports, 14,022 complete field/lineage matches, 202 snapshots, 6,566 groups (36 conflicts, agreed value NULL), 2,348 recovery same-report pairs and mutation rollback verified. [Owner SQL proof](../fuel-market/gap-recovery/recovery_20261125/sql_integration_evidence.json) · [independent review](../fuel-market/gap-recovery/recovery_20261125/s09_review.json). Source-specific final exports match the recovery preflight fields exactly; [wholesale](../fuel-market/refined-wholesale/CERTIFICATION.md) and [margins](../fuel-market/retail-margins/CERTIFICATION.md) now S09 for both scopes. No persistent deployment. Source catalog records both the base 026 and additive 028 physical targets.


## Category 3 — Eurostat household electricity prices (2026-11-26)

[Dataset certificate](../electric-mobility/electricity-prices/CERTIFICATION.md) · [SQL evidence](../electric-mobility/electricity-prices/processed/sql_integration_evidence.json).

```mermaid
erDiagram
    DATA_SOURCES ||--o{ SOURCE_SNAPSHOTS : source
    SOURCE_SNAPSHOTS ||--o{ ELECTRICITY_PRICES : original_vintage
    ELECTRICITY_PRICES {
        varchar source_id PK,FK
        char source_snapshot_sha256 PK,FK
        varchar frequency PK
        varchar siec PK
        varchar consumption PK
        varchar unit PK
        varchar tax PK
        varchar currency PK
        varchar geo PK
        char period PK
        date period_start
        varchar original_cell
        varchar flag
        decimal value
        int source_row
        int source_column
    }
```

Unique physical cell: (source_id, source_snapshot_sha256, source_row, source_column). All dimensions are source codes; 43 geography codes include aggregates. No imputation; legacy standard-consumer codes are not modern bands. MASE comparison uses the certified 740-row CSV in a temporary SQL table (not a full canonical-table deployment). Select the source vintage explicitly; same-semester comparisons are retrospective, not valid as publication-time forecasting features. Canonical migrations 030/031 are byte-identical to the source-local DDL used in the recorded test. No persistent database.


## Category 3 — Ember EV registrations and fleet impact (2026-11-26)

[Certificate](../electric-mobility/ev-registrations/CERTIFICATION.md) · [SQL evidence](../electric-mobility/ev-registrations/processed/sql_integration_evidence.json).

```mermaid
erDiagram
    DATA_SOURCES ||--o{ SOURCE_SNAPSHOTS : source
    SOURCE_SNAPSHOTS ||--o{ EV_REGISTRATIONS : sales_vintage
    SOURCE_SNAPSHOTS ||--o{ EV_FLEET_IMPACT : estimate_vintage
    EV_REGISTRATIONS {
        varchar source_id PK,FK
        char source_snapshot_sha256 PK,FK
        nvarchar area PK
        varchar area_type PK
        varchar frequency PK
        date source_date PK
        nvarchar drivetrain PK
        int source_row
        varchar iso3
        date period_start
        bit is_aggregate
        bigint registrations
        decimal share_pct
        bigint ytd_registrations
        bigint rolling3_registrations
        bigint rolling12_registrations
    }
    EV_FLEET_IMPACT {
        varchar source_id PK,FK
        char source_snapshot_sha256 PK,FK
        nvarchar area PK
        varchar area_type PK
        date latest_date PK
        int source_row
        varchar iso3
        bigint fleet_vehicles
        decimal electricity_gwh_year
        decimal oil_kboe_year
        decimal oil_value_musd_year
        decimal brent_usd_bbl
    }
```

Unique original row in each table: (source_id, source_snapshot_sha256, source_row). Both FKs are composite. Remaining sales columns (YoY, shares and regional membership flags) are defined in 032. The two fact tables have distinct original snapshot hashes; latest-date validation uses the explicitly paired sales and impact vintages, not an unrestricted cross-vintage join. Quarterly source dates denote the last month, with derived quarter start; no monthly disaggregation. World is modelled; EU may carry forward small markets. Use source-specific scope and drivetrain definitions; future providers need separate semantic validation before sharing the table. The view and 188 MASE comparisons are retrospective (MASE certified CSV in temporary SQL table). Canonical migrations 032–034 are byte-identical copies of the tested source-local DDL; no persistent deployment.


## Category 3 — UNRAE national registration tables (2026-11-26)

[Certificate](../electric-mobility/italy-registrations/CERTIFICATION.md) · [Scope and gaps](../electric-mobility/italy-registrations/gap-recovery/README.md).

```mermaid
erDiagram
    DATA_SOURCES ||--o{ SOURCE_SNAPSHOTS : source
    SOURCE_SNAPSHOTS ||--o| UNRAE_REPORT_SNAPSHOTS : report_metadata
    UNRAE_REPORT_SNAPSHOTS ||--o{ UNRAE_REGISTRATION_OBSERVATIONS : printed_cells
    UNRAE_REPORT_SNAPSHOTS {
        varchar source_id PK,FK
        char snapshot_sha256 PK,FK
        char archive_sha256
        nvarchar archive_name
        nvarchar member_path
        nvarchar url
        date published_date
        varchar publication_date_status
    }
    UNRAE_REGISTRATION_OBSERVATIONS {
        varchar source_id PK,FK
        char cell_id PK
        char source_snapshot_sha256 FK
        int page
        varchar table_key
        int row_no
        int column_no
        char geo
        varchar market_scope
        nvarchar label
        varchar role
        nvarchar parent_label
        varchar metric
        date period_start
        date period_end
        nvarchar original_token
        varchar cell_state
        decimal value
        varchar quality_flag
    }
```

Composite FKs preserve source/snapshot identity; unique physical key (source_id, source_snapshot_sha256, page, table_key, row_no, column_no). Remaining columns in 035. Reuses common provenance instead of forcing report-cell/YTD/revision grain into Ember's wide registration table. View 036 projects exact compatible labels with binary collation; BEV and EV aggregate exact-label rows begin 2020-07, PHEV 2018-02. Earlier raw labels remain in observations and need semantic mapping before wider analysis. Retrospective joins only; 22 publication dates remain unknown. Canonical 035–036 are byte-identical to tested source-local DDL; no permanent deployment.

## ACI fleet — S09 defined stock scope (2026-11-27)

```mermaid
erDiagram
    DATA_SOURCES ||--o{ SOURCE_SNAPSHOTS : source
    SOURCE_SNAPSHOTS ||--o| ACI_SNAPSHOT_METADATA : attachment
    SOURCE_SNAPSHOTS ||--o{ ACI_SOURCE_SHEETS : workbook_sheets
    ACI_SOURCE_SHEETS ||--o{ ACI_SOURCE_ROWS : printed_rows
    ACI_SOURCE_ROWS ||--o| ACI_STOCK_MATRIX_ROWS : typed_matrix
    SOURCE_SNAPSHOTS ||--o{ VEHICLE_FLEET : fact_vintage
    ACI_SOURCE_ROWS o|--o{ VEHICLE_FLEET : optional_workbook_lineage
```

Composite source/snapshot and sheet/row FKs; generic fleet fact PK (source_id, fact_id), explicit period and population basis. Historical note/ISTAT facts have nullable sheet FK and explicit source locator. All columns and constraints in [037](schema/037_aci_vehicle_fleet.sql). [Real SQL evidence](../electric-mobility/aci-fleet/processed/sql_integration_evidence.json): all fields verified twice, 0 second-pass inserts, 26,801,148 source and 15,576,021 matrix view positions, 30,485 fact lineage matches, 24 owner annual national totals, 10 historical overlaps, seven Ember stock/flow pairs. Reference periods verified for mapped facts; release dates not verified. No permanent deployment or complete semantic mapping of all source-native cells.

## EAFO charging — S09 defined CSV scope (2026-11-29)

```mermaid
erDiagram
 DATA_SOURCES ||--o{ SOURCE_SNAPSHOTS : source
 SOURCE_SNAPSHOTS ||--o{ CHARGING_SOURCE_DOCUMENTS : byte_vintage
 CHARGING_SOURCE_DOCUMENTS ||--o{ CHARGING_INFRASTRUCTURE : physical_cells
 CHARGING_SOURCE_DOCUMENTS ||--o{ EAFO_COMPANION_OBSERVATIONS : physical_cells
```

Composite source/document/snapshot FK, physical CSV row and column PK. [QA](../electric-mobility/charging-infrastructure/NORMALIZATION_REVIEW.md). Shared structure is source-native; Motus-E selected quantitative scope verified separately; Eurostat uses the separately verified native cube (042). No permanent database.

[EAFO certificate](../electric-mobility/charging-infrastructure/CERTIFICATION.md) · [real SQL evidence](../electric-mobility/charging-infrastructure/processed/sql_integration_evidence.json). SQL Server 2022: 436 snapshots, 470 documents, 10,527 infrastructure and 1,056 companion cells; exact field equality on both imports, zero second-pass inserts; 952 quarterly view rows and six retrospective Italian Q4/Ember BEV registration pairs; invalid negative rejected and rollback passed. Reference periods are source labels, latest quarter partial; no inferred publication dates or permanent database. Motus-E mapping subsequently verified; Eurostat uses the separately verified native cube (042).

## Motus-E — S09 selected quantitative scope (2026-11-29)

Shared source snapshots (326) → charging documents/sections (192) → 1,657 mapped facts; native workbook coordinates (1,207 rows) link to the same document. Exact decimal(38,20) view prevents loss of precision on 117 flagged shared-decimal projections. Source document coordinates are sheet cells, HTML heading/measure or selected PDF/figure section cells. EAFO schema unchanged. [Certificate](../electric-mobility/motus-e-charging/CERTIFICATION.md) · [SQL evidence](../electric-mobility/motus-e-charging/processed/sql_integration_evidence.json): 3,382 rows checked field by field twice, zero second-pass inserts; exact view 1,657 positions, 762 native numeric values; six annual comparison rows and negative mutation rollback verified. Comparisons use separately sourced EAFO Q4 counts and Ember registration flows loaded into temporary tables; no simultaneous full-source integration, agreement of provider counts or permanent database claimed.

## Eurostat national charging — S09 (2026-11-29)

```mermaid
erDiagram
 DATA_SOURCES ||--o{ SOURCE_SNAPSHOTS : source
 SOURCE_SNAPSHOTS ||--o{ EUROSTAT_CHARGING_OBSERVATIONS : native_cube
```

Two frozen JSON-stat snapshots, full native dimension keys and unique flat indices. DDL 042 is additive; EAFO/Motus-E facts unchanged. SQL Server 2022 verified 4,272 rows field by field twice, zero second-pass inserts, 316 view positions, 479 reconciliations (28 source residuals retained), two Italian annual comparison rows and negative-value rollback. Comparison uses certified Motus-E/EAFO/Ember reference values in a temporary table, not a simultaneous full-source load. Both alternate original TSVs match all 1,669 numeric/flagged positions. No permanent DB or first-publication dates inferred. [Certificate](../electric-mobility/eurostat-charging/CERTIFICATION.md) · [SQL evidence](../electric-mobility/eurostat-charging/processed/sql_integration_evidence.json).

## IEA Global EV Trends — S09 (2026-11-29)

```mermaid
erDiagram
 DATA_SOURCES ||--o{ SOURCE_SNAPSHOTS : source
 SOURCE_SNAPSHOTS ||--o{ IEA_EV_OBSERVATIONS : physical_locator
```

Additive DDL 043 reuses provenance 001; IEA native decimal observations are not forced into Ember registrations or ACI stock. Six snapshots, 60,285 positions, exact all-field comparison on both imports, zero second inserts. 23 legacy tables include 335 numeric pre-2010 positions. Modern canonical workbook view deduplicates 15 identical keys; historical view excludes five out-of-range shares; scenario and legacy views retain their own definitions. Two retrospective Italy comparisons use certified Eurostat/EAFO/Motus/Ember reference values, not a simultaneous full-source join. No permanent database or first-publication guarantee. [Certificate](../electric-mobility/global-ev-trends/CERTIFICATION.md) · [SQL evidence](../electric-mobility/global-ev-trends/processed/sql_integration_evidence.json).

## MIMIT public charging — S09 (2026-11-29)

```mermaid
erDiagram
 DATA_SOURCES ||--o{ SOURCE_SNAPSHOTS : source
 SOURCE_SNAPSHOTS ||--o| MIMIT_CHARGING_REPORTS : report
 MIMIT_CHARGING_REPORTS ||--o{ MIMIT_CHARGING_OBSERVATIONS : physical_locator
```

Additive DDL 044, 14 snapshots, 14 report rows and 4,143 physical facts. Exact and approximate readings retain separate method/allowance fields; 23 observation months, 14 vintages. R1 aligns temporary MASE keys to canonical binary collation; no schema or data change. Full field equality twice, zero second inserts and 46 retrospective MASE comparisons, not a full combined database load. [Certificate](../electric-mobility/public-charging-costs/CERTIFICATION.md) · [SQL evidence](../electric-mobility/public-charging-costs/processed/sql_integration_evidence.json). No inferred first publication or permanent deployment.


## IEA Vehicle Affordability — S09 (2026-11-30)

```mermaid
erDiagram
 DATA_SOURCES ||--o{ SOURCE_SNAPSHOTS : source_id
 SOURCE_SNAPSHOTS ||--o{ IEA_EV_OBSERVATIONS : annual_native_locator
 SOURCE_SNAPSHOTS ||--o{ IEA_CHART_DOCUMENTS : chart_snapshot
 IEA_CHART_DOCUMENTS ||--o{ IEA_CHART_OBSERVATIONS : native_coordinate
```

[045](schema/045_iea_affordability.sql) reuses 043 for annual data; two chart tables preserve native shapes and signed/missing states. Joint real SQL 2022 verified 108,874 annual/legacy positions across distinct source IDs, 41 snapshots, 33 chart documents and 1,551 chart positions. Exact source-scoped readback twice, second insert zero, both negative/state rollback checks and full regression of four Trends views passed. Twelve retrospective IEA sample-sales / Ember registrations comparisons are not equivalent totals. [Certificate](../electric-mobility/vehicle-affordability/CERTIFICATION.md). No persistent database.

## EAFO R3 selected extension — S09 (2026-11-30)

[046](schema/046_eafo_companion_precision.sql) widens only the existing companion decimal and adds native share bound. No new table or FK. Five new documents/snapshots, 1,514 infrastructure and 4,327 companion positions; 17,424 combined EAFO positions. Exact readback twice, zero reinserts, migration twice, invalid share rollback and unchanged 952-row quarterly view. [Certificate](../electric-mobility/charging-infrastructure/gap-recovery/CERTIFICATION_R3_EXTENSION.md). Motus-E and full integrated database not re-executed in this scope.

## EAFO residual S09 (2026-11-30)

Same 039/040/046 tables and constraints; eight documents/snapshots, 121 infrastructure and 15 companion positions. Combined 17,560 EAFO observations; all fields twice, zero reinserts, 952 quarterly view rows unchanged, mutation rollback passed. [Certificate](../electric-mobility/charging-infrastructure/gap-recovery/CERTIFICATION_RESIDUAL.md). No new DDL, Motus-E/full integrated database not re-executed.

## UNRAE R3 additive S09 (2026-11-30)

Same 035/036 and provenance tables; 930 cells and seven snapshots, combined 51,685 / 206. Native annual/Q1 shares, annual counts, channel mix and auto-registration metrics preserve original coordinates, hierarchy and denominator. Full 464-row monthly view regression, 40 Ember/80 MASE pairs, exact readback twice, zero reinserts and rollback passed. [Certificate](../electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R3.md). No new DDL or full integrated database claim.

## UNRAE R4 additive S09 (2026-11-30)

Same 035/036 and provenance tables; 1,635 cells and five new snapshots, combined 53,320 / 211. Native regional all-fuel and CO2/channel metrics preserve labels, hierarchy, scope and period. Exact readback twice, zero reinserts, lineage, full 464-row view regression, 40 Ember/80 MASE pairs and rollback PASS. [Certificate](../electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R4.md). No new DDL or persistent database.

## UNRAE R5 additive S09 (2026-11-30)

Same 035/036 and provenance tables; 5,198 cells from nine existing snapshots, combined 58,518 / 211. Source-native province/brand, vehicle fuel and CO2 protocol metrics use existing labels, scope, hierarchy and period fields. Exact readback twice, zero repeat inserts, lineage, 464-row view regression, 40 Ember/80 MASE pairs, 40 MIT aggregates and rollback PASS. [Certificate](../electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R5.md). No new DDL or persistent database.

## UNRAE R6 additive S09 (2026-11-30)

Same 035/036 and provenance tables; 176 numeric cells from nine existing contributors, 58,694 / 211 combined. Fuel demand (thousand tonnes), annual distance and fuel per circulating car, and new-car CO2 with unspecified protocol preserve native metrics, provider and vintage. Exact readback twice, zero repeat inserts, lineage, 51 R6 grouped SQL checks, 40 MIT aggregates, 464-row view regression, 40 Ember/80 MASE pairs and rollback PASS. [Certificate](../electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R6.md). No new DDL or integrated deployment.

## UNRAE R7 additive S09 (2026-11-30)

Same 035/036 and provenance tables; 1,617 regional CO2 and emission-band cells from six baseline snapshots, 60,311 / 211 combined. Region labels within Italian scope, vintage and protocol-specific metrics, one original blank. Exact readback twice, zero repeat inserts, lineage, 211 R7 / 51 R6 / 40 MIT SQL aggregates, 464-row view regression and 40 Ember/80 MASE pairs PASS. [Certificate](../electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R7.md). International geography is not mapped to IT; separate schema evaluation pending.

## UNRAE R8 European companion — additive S09 (2026-11-30)

[047](schema/047_unrae_european_market_observations.sql): `wds.unrae_european_market_observations` FK (source_id, source_snapshot_sha256) → `wds.unrae_report_snapshots`; grain PDF/page/table/row/column. Native country label and ISO-2 for countries; `four_major_markets_ex_it` comparator with NULL geo (not EU). Observation/report/comparison years, source metric, token, value, bbox and flags. No new snapshots; 255 certified comparative observations separate from 60,311 certified Italian 035 rows (60,566 combined). [R8 design](../electric-mobility/italy-registrations/gap-recovery/R8_EUROPEAN_MARKET_20261130.md). Actual SQL double migration, full readback, 48 technical aggregates, five negative checks and trusted constraints PASS. [Certificate](../electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R8.md). 035/036 unchanged; no integrated deployment.

## UNRAE R9 press extension — additive S09 (2026-11-30)

Existing 035/036/047; four newly contributing snapshots (originals already archived), 484 numeric domestic positions. CO2 band rows preserve channel in parent_label and overlapping subtotal role; monthly vs YTD periods distinct. Point-in-time stock uses period_start=period_end, no report_month, estimated fleet scope separate. Metric names exclude monthly_count to isolate 036. Verified 60,795 domestic + 255 comparative = 61,050 / 215. [R9 design](../electric-mobility/italy-registrations/gap-recovery/R9_PRESS_CO2_MARKET_20261130.md). No migration added. Exact readback twice, 27 technical aggregates, 43 flag checks, two negative SQL tests and full prior regression PASS. [Certificate](../electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R9.md). No integrated deployment.

## UNRAE R10 historical raster extension — additive S09 (2026-12-01)

Reuse 035/036/047 unchanged. 278 manually transcribed annual chart-label positions, 14 charts, seven newly contributing snapshots. Grain PDF/page/table/logical metric row/year column; bbox describes full chart region, not token. Distinct literal electric/hybrid categories and subset components; printed growth, share and count metrics separate from monthly_count. Explicit identical-variant and arithmetic discrepancy flags. Verified 61,073 domestic + 255 comparative = 61,328 / 222. [R10 design](../electric-mobility/italy-registrations/gap-recovery/R10_HISTORICAL_RASTER_EV_HYBRID_20261130.md). Real SQL exact readback twice, 51 technical aggregates, visual/variant/discrepancy flags, two negative checks and full regression PASS. No new DDL. [Certificate](../electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R10.md). No integrated deployment.

## UNRAE R11 credit/market press extension — additive S09 (2026-12-01)

Reuse 035/036/047 unchanged. 26 exact native prose claim positions with native word bbox and QA paragraph hashes, one newly contributing archived snapshot. Grain PDF/page/logical claim row/column; scope new, used or commercial, annual/month/YTD period represented explicitly, report vintage year 2025 and publication date 2026-02-19. Source metric distinguishes funding requests, registrations, transfers, source-worded financing shares, percent and percentage points; flags preserve contextual signs, rounded press precision and unknown denominators. No microdata, grant counts, or causal assertions inferred. Verified 61,099 domestic + 255 comparative = 61,354 / 223. Exact readback twice, 13 technical aggregates, two negative checks and full prior regression PASS. No new DDL. [Certificate](../electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R11.md). No integrated deployment.

## UNRAE R12 historical textless panels — additive S09 (2026-12-01)

Reuse 035/036/047. 334 manually transcribed numeric positions, grain PDF/page/logical row/column, bbox whole panel, two existing R10 snapshots. Scope distinguishes buyer, geographic extreme rankings, commercial body method, used counterparties, export age, turnover and Assofin funded credit; preserve partial-year periods, subsets, and source units. Verified 61,433 domestic + 255 comparative = 61,688 / 223. [R12 design](../electric-mobility/italy-registrations/gap-recovery/R12_HISTORICAL_TEXTLESS_PANELS_20261201.md). Real SQL exact readback twice, 28 aggregate checks and full regression PASS; no new DDL. [Certificate](../electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R12.md).

## UNRAE R13 full credit report — additive S09 (2026-12-01)

Reuse 035/036/047. 289 printed numeric chart positions, grain PDF/page/chart/logical row/column, bbox whole embedded chart region; one verified new original and snapshot. Preserve 2024/25, Jan–Nov vs full year, vehicle-price vs requested amount and financing-request vs registration/transfer series. No inferred credit approvals. Verified 61,722 domestic + 255 comparative = 61,977 / 224. [R13 design](../electric-mobility/italy-registrations/gap-recovery/R13_CREDIT_MOBILITY_FULL_20261201.md). Real SQL exact readback twice and full regression PASS; no new DDL. [Certificate](../electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R13.md).

## UNRAE R14 credit vintages and regional charts — additive S09 (2026-12-01)

Reuse 035/036/047, existing PDF/page/chart/logical row/column grain. 174 native token bbox and 494 chart-region bbox positions; five new report snapshots, 668 additional domestic facts. Preserve literal period labels, geographic scope, provisional and cross-vintage flags. Verified 62,390 domestic + 255 comparative = 62,645 / 229. [R14 design](../electric-mobility/italy-registrations/gap-recovery/R14_CREDIT_VINTAGES_REGIONAL_20261201.md). Real SQL exact readback twice and full regression PASS. [Certificate](../electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R14.md). No new DDL.

## UNRAE R15 residual and native credit panels — additive S09 (2026-12-01)

Reuse 035/036/047. 985 selected observations, 677 native word bbox / 308 chart-region bbox, three existing source identities. Explicit monthly periods within annual report family; exact chart-window share or denominator unspecified, year-only nominal bounds and repeat-chart flags. Verified 63,375 domestic + 255 comparative = 63,630 / 229. [R15 design](../electric-mobility/italy-registrations/gap-recovery/R15_CREDIT_RESIDUAL_NATIVE_20261201.md). Real SQL exact readback twice and full regression PASS. [Certificate](../electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R15.md). No new DDL.

## UNRAE R16 demographics and monthly credit — additive S09 (2026-12-01)

Reuse 035/036/047. 794 positions, 177 native word bbox / 617 chart-region bbox, five existing source identities. Explicit mixed series windows, uncertain denominators and original share-sum discrepancy flags. Verified 64,169 domestic + 255 comparative = 64,424 / 229. [R16 design](../electric-mobility/italy-registrations/gap-recovery/R16_CREDIT_DEMOGRAPHICS_MONTHLY_20261201.md). Real SQL and replay PASS. [Certificate](../electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R16.md). No new DDL; separate 048–051 unchanged.

## Fiscal incentives (ev-incentives), 2026-12-01

```mermaid
erDiagram
    source_snapshots ||--o{ incentive_programs : "source_id + sha"
    source_snapshots ||--o{ policy_events : "source_id + sha"
    policy_events ||--o{ incentive_grant_terms : "measure_code, same sha"
    policy_events ||--o{ incentive_funding : "measure_code, same sha"
    policy_events ||--o{ incentive_application_windows : "measure_code, same sha"
```

`program_code` is a label without a foreign key, so sources without a program can use `policy_events`. S09 for a defined row subset only: [certificate](../policies-and-incentives/ev-incentives/CERTIFICATION.md).

Gap recovery (2026-12-02): the 2013-2015 scheme (4 events, 18 terms, 9 funding lines) uses the same tables under the companion source ID `POLICIES_AND_INCENTIVES__EV_INCENTIVES_GAP_RECOVERY`; `wds.v_incentive_terms` and `wds.incentive_terms_known_at` are not source-filtered and show both. [Additive certificate](../policies-and-incentives/ev-incentives/gap-recovery/CERTIFICATION_GAP_RECOVERY.md).

Gap recovery (2026-12-03): DM Ambiente 22 dicembre 2000 (1 program, 1 event, 1 term, 1 rule-only window) and the 2018 PNIRE regional table (1 event, 57 funding lines) use the same tables under the companion source ID `POLICIES_AND_INCENTIVES__CHARGING_GRANTS_GAP_RECOVERY`; filter by `source_id`. [Additive certificate](../policies-and-incentives/charging-grants/gap-recovery/CERTIFICATION_GAP_RECOVERY.md).

## Incentive utilization (ecobonus-bookings), 2026-12-01

```mermaid
erDiagram
    source_snapshots ||--o{ incentive_utilization : "source_id + sha"
    incentive_programs }o..o{ incentive_utilization : "program_code label, no FK"
```

Point-in-time counts; dimensions overlap and must not be summed together. S09 for one snapshot subset only: [certificate](../policies-and-incentives/ecobonus-bookings/CERTIFICATION.md).

Gap recovery (2026-12-03): `wds.incentive_utilization_reported` ([068](schema/068_incentive_utilization_reported.sql)) holds figures printed in MIMIT releases under the same source ID, linked to `source_snapshots` by source + SHA and to programs by label only. Allocation tables restated on the portal are not stored here, because they belong to `wds.incentive_funding` (no double counting). [Additive certificate](../policies-and-incentives/ecobonus-bookings/gap-recovery/CERTIFICATION_GAP_RECOVERY.md).

```mermaid
erDiagram
    source_snapshots ||--o{ incentive_utilization_reported : "source_id + sha"
    incentive_programs }o..o{ incentive_utilization_reported : "program_code label, no FK"
```

## Vehicle environmental regulations (environmental-regulations), 2026-12-01

```mermaid
erDiagram
    source_snapshots ||--o{ policy_events : "source_id + sha"
    source_snapshots ||--o{ vehicle_regulation_obligations : "source_id + sha"
    policy_events ||--o{ vehicle_regulation_obligations : "setting event: source_id + event sha + event_code"
```

`wds.vehicle_regulation_obligations_known_at` returns the latest wording published by a date and hides repeal dates. S09 for a defined subset only: [certificate](../policies-and-incentives/environmental-regulations/CERTIFICATION.md). Post-S09 (2026-12-03): companion source `POLICIES_AND_INCENTIVES__ENVIRONMENTAL_REGULATIONS_GAP_RECOVERY` reuses 049 and 053 unchanged (14 events, 33 obligations: amending EU acts 1975-2013 and the authentic D.Lgs. 187/2021 shares); [gap-recovery](../policies-and-incentives/environmental-regulations/gap-recovery/README.md). The known-at function partitions by `source_id`: filter by source.

## Charging obligations (afir-charging-mandates), 2026-12-01

```mermaid
erDiagram
    source_snapshots ||--o{ policy_events : "source_id + sha"
    source_snapshots ||--o{ charging_obligations : "source_id + sha"
    policy_events ||--o{ charging_obligations : "setting event: source_id + event sha + event_code"
    policy_events ||--o{ fleet_co2_targets : "setting event: source_id + event sha + event_code"
```

One row per provision, wording and metric (`target_value` in the original unit; deadline, application and wording-validity dates separate; relative deadlines stored as a metric, never as a date). `wds.charging_obligations_known_at` returns the latest wording published by a date and hides wording end dates. S09 for a defined subset only: [certificate](../policies-and-incentives/afir-charging-mandates/CERTIFICATION.md). Post-S09 (2026-12-03), no new DDL: companion source `POLICIES_AND_INCENTIVES__AFIR_CHARGING_MANDATES_GAP_RECOVERY` reuses 049 and 055 for 1 event and 4 obligations of TEN-T Regulation (EU) 2024/1679 (Art. 38(1)(b), 41(1)(c), 10(2)). Filter by `source_id`: the v1 S08 check `no_obligation_attached_to_another_source` fails by design once both sources are loaded (AFIR-010). [Additive certificate](../policies-and-incentives/afir-charging-mandates/gap-recovery/CERTIFICATION_GAP_RECOVERY.md).

Gap recovery (2026-12-03), no new DDL: companion source `POLICIES_AND_INCENTIVES__EU_CO2_STANDARDS_GAP_RECOVERY` reuses 049/061 for 10 events and 28 `fleet_co2_targets` rows (new metric codes `RECOMMENDED_COLLECTIVE_TARGET`, `SUPER_CREDIT_MULTIPLIER`, `SUPER_CREDIT_CAP`, `SUPER_CREDIT_VEHICLE_CAP`; `FLEET_WIDE_TARGET` from Implementing Decision 2023/1623). Filter by `source_id`: the v1 S08 check `no_target_attached_to_another_source_event` fails by design once both sources are loaded. [Additive certificate](../policies-and-incentives/eu-co2-standards/gap-recovery/CERTIFICATION_GAP_RECOVERY.md).

## Local access restrictions (local-emission-zones), 2026-12-01

```mermaid
erDiagram
    source_snapshots ||--o{ access_restrictions : "source_id + sha"
    source_snapshots |o--o{ access_restrictions : "supporting sha"
    source_snapshots ||--o{ access_restriction_conditions : "source_id + sha"
    source_snapshots ||--o{ access_restriction_zone_municipalities : "source_id + sha"
```

Natural key of rules: source, snapshot, jurisdiction, act, record type, vehicle category, fuel, Euro class, area. Conditions: source, snapshot, act, condition type. Zones: source, snapshot, zone, list position. No foreign key links rules to conditions or zones; zone lists apply only to their own vintage. View `wds.v_access_restriction_euro5_schedule` and retrieval-time function `wds.access_restrictions_known_at`. Rows are act texts, not an in-force history. Lombardy regional acts only; no municipal ZTL/LEZ. [Dataset](../policies-and-incentives/local-emission-zones/README.md). Post-S09 gap recovery (2026-12-03): companion source `POLICIES_AND_INCENTIVES__LOCAL_EMISSION_ZONES_GAP_RECOVERY` reuses 054 unchanged (no new entity or key) for 19 rules and 6 condition sections of DGR 4843/2025 Annex 1; `supporting_snapshot_sha256` points to the official act snapshot registered under the companion ID ([workspace](../policies-and-incentives/local-emission-zones/gap-recovery/README.md)).

## Motus-E post-S09 territorial and availability recovery — P05 (2026-12-01)

Reuse 001/039/041 and existing source/document keys; 192 candidate facts, 49 source sections, three new snapshots, expected 1,849 observations and 329 snapshots. `geography` distinguishes region, province, national; installed vs active, power bands and fraction units retain explicit series labels. No new entities/DDL. [Design and SQL gate](../electric-mobility/motus-e-charging/gap-recovery/POST_S09_CANDIDATE_20261201.md). Existing certified scope unchanged.

## Motus-E post-S09 additive S09 — 2026-12-01

192 additions using existing 001/039/041; 329 snapshots, 241 sections, 1,849 facts and 1,207 native cells. Exact view and readback twice, six comparative pairs, 18 additional aggregate groups and three negative rollbacks PASS. [Certificate](../electric-mobility/motus-e-charging/gap-recovery/CERTIFICATION_POST_S09.md). No new entities/DDL. Distinguish region/province and installed/active/current-type; preserve partial ranks and vintages.

## MIMIT October 2026 post-S09 candidate

Reuse 001/044 without schema change: one report/snapshot and 45 new physical observations (October only); expected 15 reports/snapshots and 4,188 facts, four views 174/696/75/79. [Design](../electric-mobility/public-charging-costs/gap-recovery/OCTOBER_CANDIDATE_20261201.md). Real SQL pending; 48 MASE comparison pairs planned. Original baseline S09 unchanged.

## MIMIT October additive S09 — 2026-12-02

Existing 001/044, 15 snapshots/reports and 4,188 facts, exact readback twice and zero repeat inserts; views 174/696/75/79, geometry/PUN/extrema 90/228/192 and 48 MASE comparisons PASS. [Certificate](../electric-mobility/public-charging-costs/gap-recovery/CERTIFICATION_POST_S09.md). No schema change or integrated build claim.

## Eurostat electricity post-S09 scope review — 2026-12-02

[Source audit and acquisition plan](../electric-mobility/electricity-prices/gap-recovery/POST_S09_REVIEW_20261202.md). Existing 030/031 household semantics unchanged; proposed separate consumer category and annual component dimensions for complementary data, distinct source IDs/frequencies and price versus component measures. Actual schema decision after payload audit; no DDL modification yet.

## Electricity complementary S06 — proposed extension (2026-12-02)

[Candidate](../electric-mobility/electricity-prices/gap-recovery/COMPLEMENTARY_CANDIDATE_20261202.md). 287,133 non-household semester positions and 267,750 annual component positions; separate non-household fact and shared annual component fact with source-specific consumer class/keys. Preserve 030/031 household semantics including TOT_KWH; no cross-consumer view pollution. No migration applied or reserved yet. Historic annex review and cumulative SQL pending.

## Eurostat electricity final S06 candidate — 2026-12-02

[Final candidate](../electric-mobility/electricity-prices/gap-recovery/FINAL_CANDIDATE_20261202.md). Candidate 056/057 preserve 030/031 and the original source registry; each of five added snapshots has its own source ID. All new tables have composite source-snapshot + original dimension + period keys and unique physical locator, nullable decimal and raw flags/tokens. Separate historical standard-consumer codes, no automatic mapping.

| Entity | Grain | Candidate cells |
| --- | --- | ---: |
| electricity_nonhousehold_prices | snapshot × frequency/siec/consumption/unit/tax/currency/geo × semester | 287,133 |
| electricity_price_components | snapshot × frequency/consumption/component/currency/geo × year; consumer class via source ID | 267,750 |
| electricity_historical_annex | snapshot × frequency/product/consom/unit/tax/currency/geo × semester | 133,800 |

New EUR views 28,309/50,027 expected; household 7,805 unchanged. Source snapshots 1→6, physical positions 239,085→927,768 including legacy vintages. SQL/Release pending; no deployment claim.

## Eurostat electricity additive S09 — 2026-12-02

056/057 verified in same disposable SQL DB as 001/030/031. Three physical fact tables: 287,133 semester non-household, 267,750 annual component, 133,800 historical; six sources/snapshots, 927,768 total cells. Exact readback twice, zero repeat inserts, views 28,309/50,027 and household 7,805, 444 MASE comparisons, six mutation rollbacks and three FK negatives. [Certificate](../electric-mobility/electricity-prices/gap-recovery/CERTIFICATION_POST_S09.md). Source catalog extended with five IDs; historic codes and modern bands remain distinct. No integrated deployment claim.

## ACI turnover post-S09 design review — 2026-12-02

[Scope and acquisition](../electric-mobility/aci-fleet/gap-recovery/POST_S09_REVIEW_20261202.md). Preserve 037/038 stock/source-native facts; prospective annual/monthly registration and deregistration flow grain requires source-specific period, category, geography, cause/basis and vintage. No assumption that all deregistrations are scrappage. Actual table/key design after original review; no DDL change yet.

## ACI turnover S06 candidate — 2026-12-02

[Scope and pins](../electric-mobility/aci-fleet/gap-recovery/TURNOVER_FINAL_CANDIDATE_20261202.md). 062/063 candidate only. `wds.aci_turnover_source_rows`: source snapshot × member hash × original sheet × row, JSON cells and payload hash. `wds.aci_turnover_observations`: unique source/member/sheet/row/column, event metric, original labels and period (0=annual; 1–12=month), original token and nonnegative count. Separate source IDs, snapshot FK and exact native workbook locator validation; PDF locator in sheet/page/table and logical count column. `v_aci_autotrend_national` retains all vintages; `v_aci_turnover_counts` excludes specifically flagged printed totals, not a fully harmonized panel. Stock facts and overlapping native/typed rows must not be summed. Existing 001/037/038 unchanged; actual SQL pending.

## ACI turnover additive S09 — 2026-12-02

062/063 certified: source-native rows 28,197 / 294,195 populated cells, typed facts 93,031, 49 snapshots, views 10,225 Auto-Trend and 92,777 filtered counts. 27 stock-flow pairs, exact readback twice, zero repeat inserts, three negative rollbacks. Existing stock preserved; no integrated database claim. [Certificate](../electric-mobility/aci-fleet/gap-recovery/CERTIFICATION_POST_S09.md).

## Eurostat Charging post-S09 design review — 2026-12-02

[Scope and acquisition](../electric-mobility/eurostat-charging/gap-recovery/POST_S09_REVIEW_20261202.md). Preserve 042 national grain. Prospective separate native regional charging and stock facts (NUTS code/version, access, class, vehicle category, unit and time as present). Determine exact schema and source registry only after payload audit. Do not blend geographic levels or source vintages. No DDL changes yet.

## Eurostat regional transport P05 candidate — 2026-12-02

[Candidate](../electric-mobility/eurostat-charging/gap-recovery/REGIONAL_CANDIDATE_20261202.md). Proposed additive 064 native regional fact with source/snapshot/dataset/index and distinct native key; access, power and vehicle axes remain separate, absent axes explicitly empty, original flags and nullable decimal(38,12). Five new snapshots; 596,808 positions; 163,452 charging and 159,338 stock numeric view rows expected. 042 unchanged. No actual schema change on main yet; real SQL and S09 pending.

## Eurostat regional transport additive S09 — 2026-12-02

064 certified; wds.eurostat_regional_transport references shared snapshot registry. PK source/snapshot/code/flat_index; unique native axes; frequency, geo, year, unit, access, power, vehicle, original token, flag, state and nullable decimal(38,12). Two numeric views (163,452 / 159,338); 042 unchanged. [Certificate](../electric-mobility/eurostat-charging/gap-recovery/CERTIFICATION_POST_S09.md).

## IEA supplementary trend P05 candidate — 2026-12-02

[Candidate](../electric-mobility/global-ev-trends/gap-recovery/CUMULATIVE_CANDIDATE_20261202.md). Proposed 065: `wds.iea_trend_supplement_documents` (snapshot FK) and `wds.iea_trend_supplement_cells` (document FK, physical locator, representation, edition, optional native year, native labels, token/state/decimal and JSON context). 176 new snapshots/documents, 35,051 positions. Separate workbook vintage, legacy, model assumption, periodic and native chart views; no changes to 043/045. Real SQL pending.

## IEA supplementary trend additive S09 — 2026-12-02

065 certified: snapshot registry → iea_trend_supplement_documents → iea_trend_supplement_cells (PK source/snapshot/locator). 176 documents, 35,051 cells; native workbook/annex/printed/assumption/periodic/chart coordinates and decimal(38,23); five views. 043/045 unchanged. [Certificate](../electric-mobility/global-ev-trends/gap-recovery/CERTIFICATION_POST_S09.md).

## IEA affordability supplementary P05 candidate — 2026-12-02

[Review](../electric-mobility/vehicle-affordability/gap-recovery/CUMULATIVE_CANDIDATE_20261202.md). Proposed 066: shared snapshot registry → iea_affordability_supplement_documents → iea_affordability_supplement_cells (source/snapshot/locator PK). 20 documents, 985 positions, five views incl. 624 references to existing 065. Existing 043/045/065 unchanged; real SQL pending.

## IEA affordability supplementary additive S09 — 2026-12-02

066 certified: snapshot registry → iea_affordability_supplement_documents → iea_affordability_supplement_cells (PK source/snapshot/locator); 20 documents, 985 cells; five views incl. 624 shared 065 references. 043/045/065 unchanged. [Certificate](../electric-mobility/vehicle-affordability/gap-recovery/CERTIFICATION_POST_S09.md).

## Final three category 3 P05 candidate (2026-12-02)

[Review](../electric-mobility/gap-recovery/FINAL_THREE_CANDIDATE_20261202.md). Existing tables support new Ember vintages, EAFO workbook/CSV and UNRAE observations; proposed 067 native UNRAE November token table references report snapshots, with page/line/bbox and no analytical aggregation. SQL pending.

## Final three mobility — additive S09 (2026-12-03)

067 `wds.unrae_november_native_tokens` references `wds.unrae_report_snapshots` (source/snapshot), preserves native token/coordinate identity; 10,879 rows separate from 65,720 structured UNRAE positions. Existing Ember and EAFO tables retain distinct vintages. [Joint certificate](../electric-mobility/gap-recovery/CERTIFICATION_FINAL_THREE.md). 67 migrations; integrated B01–B06 pending.

## Persistent integration checkpoint — 2026-12-05

**Persistent build checkpoint (2026-12-05):** B03D R2 PASS, 26/31 frozen primary datasets, 6,115,550 physical rows, 64 tables, migrations 001–068, 38 source IDs and 1,536 snapshots. [Independent evidence review](b03d_review_20261205.json). B03E1 IEA [candidate](B03E1_INTEGRATED_LOAD_20261205.md) is staged; E2 ACI, B03F historical MIMIT, residual replay and B04–B06 remain open. Later categories and migrations 069+ are separate from this frozen build. No published final database/restore claim.
068 adds `wds.incentive_utilization_reported` and its inline as-of function; 064–067 were already applied in B02. B03E1 uses existing 043/045/065/066 without new DDL. Later migrations may be versioned separately.

## Persistent IEA checkpoint — 2026-12-05

**Persistent build checkpoint (2026-12-05):** B03E1 PASS, 28/31 frozen primary datasets, 6,262,479 physical rows, 64 tables, migrations 001–068, 40 source IDs and 1,773 snapshots. [Independent evidence review](b03e1_review_20261205.json). [B03E2 ACI streaming candidate](B03E2_INTEGRATED_LOAD_20261205.md) staged; B03F historical MIMIT, residual replay and B04–B06 remain open. Later categories and migrations 069+ are separate from this frozen build. No published final database/restore claim.
IEA 043/045/065/066 tables populated in the persistent build. ACI 037/038/062/063 already applied; E2 populates their existing tables. No new DDL.

## Persistent ACI checkpoint — 2026-12-05

**Persistent build checkpoint (2026-12-05):** B03E2 PASS, 29/31 frozen primary datasets, 13,748,528 physical rows, 64 tables, migrations 001–068, 44 source IDs and 1,885 snapshots. [Independent evidence review](b03e2_review_20261205.json). B03F historical MIMIT is capacity-gated; [B03F0 trial](B03F0_CAPACITY_20261205.md) staged. Residual raw replay and B04–B06 remain open. Later categories and migrations 069+ are separate from this frozen build. No published final database/restore claim.
ACI tables populated with native rows, matrix rows and typed facts separately. B03F0 tests physical compression of existing MIMIT 007/008/025 indexes without changing the persistent logical schema.

## Category 4 numbered extension (2026-12-07)
| Object family | Migration | Verified scope |
| --- | --- | --- |
| fuel_demand, evidence, decisions, core references | [078](schema/078_fuel_demand.sql) | [MASE S09](../socioeconomic-demand/fuel-consumption/CERTIFICATION.md), unchanged historical DDL |
| cat4_document_objects/cells + numeric candidate view | [079](schema/079_cat4_document_native.sql) | 81,149 baseline + 2,702 final delta = 83,851 cumulatively evidenced; separate scoped SQL, not simultaneous census |
| cat4_native_scopes/originals/batches, cat4_euro_*, cat4_istat_* + native views | [080](schema/080_cat4_native_scopes.sql) | 30/30 native scopes, 47,522,741 numeric positions; 25 complete individual scopes and five exhaustively isolated HICP scopes; final simultaneous persistence pending |
| cat4_oil_revision_pairs/revisions + separate candidate view | [081](schema/081_cat4_oil_revision_overlay.sql) | 151,522 delta rows and full bounded 32,471,084 refreshed numeric observations; 017/018 unchanged |
81/81 numbered migrations PASS; seven full canonical scopes cohabitation verified, 18 additional ISTAT individually and 47 HICP isolated batches. [Scoped S09](../socioeconomic-demand/CAT4_S09_CERTIFICATION_20261208.md). Whole-phase persistence and restore pending.

## Current ER verification boundary — 2026-12-08

81 numbered migrations on the audit branch, 77 on parallel main; all 77 shared filenames and blob SHA values identical. 078–081 add 19 physical tables; exact object list and reuse constraints in the [delivery contract](../PHASE1_FINAL_HANDOFF_CONTRACT_20261208.md#architecture-checkpoint-not-final-er-approval). Main's independent B03F0 capacity/B03F1 preparation must be preserved at consolidation. Final exhaustive DDL-to-ER and source-to-table reconciliation is pending M3/M4; this is not yet a frozen final ER. Physical database execution remains a separate workstream.

## 2026-12-08 additive ISTAT mileage

The existing 079 document tables accommodate the new companion source (3 snapshots/48 objects/4753 positions). No new entity or FK. [Source routing](audit/DATASET_SOURCE_ROUTING_20261208.json) and [owner review](../gap-audit/M2_MILEAGE_OWNER_PASS_20261208.md).

Current [domain relationship diagrams](ER_DOMAIN_RELATIONSHIPS_20261208.md) and [shared-table semantic rules](audit/SHARED_TABLE_SEMANTIC_REVIEW_20261208.json) complement the historical ER. No new entities or FK changes.

## Physical capacity checkpoint — 2026-12-08

**Capacity checkpoint (2026-12-08):** [B03F0 PASS](b03f0_review_20261208.json), 10,408,803 original rows, six PAGE indexes, measured 7.747 GB to 0.868 GB, no change to B03E2. Estimated 40.43 GB additional full-history indexes/data, 178.41 GB host free after trial; one-quarter extrapolation only. [B03F1 first persistent quarter](B03F1_INTEGRATED_LOAD_20261208.md) staged, real SQL pending. Persistent census remains 29/31, 13,748,528 rows; remaining categories and final restore open.
007/008/025 logical schema unchanged. PAGE indexes only in temporary test so far; B03F1 applies physical compression to persistent station tables, subject to owner gate.
