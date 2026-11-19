# Project Database — ER Diagram & Table Registry

This is the living inventory for SQL Server. **Designed** means a DDL file is versioned in Git; **logical** means fields and keys have been proposed; **candidate** means a destination family is identified. **Deployed** would require a confirmed connection, executed schema and validation; no such shared-database deployment is claimed here.

## Source lineage and defined canonical schema

```mermaid
erDiagram
    DATA_SOURCES ||--o{ SOURCE_SNAPSHOTS : "has versions"
    DATA_SOURCES ||--o{ FUEL_PRICES : "identifies source"
    SOURCE_SNAPSHOTS ||--o{ FUEL_PRICES : "sourced from"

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
    FUEL_PRICES {
        varchar source_id PK,FK
        char source_snapshot_sha256 FK
        char country_code PK
        date period_start PK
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

## Table inventory

| SQL table | Role / key | Source folders | Design in Git | DB deployment |
| --- | --- | --- | --- | --- |
| `dbo.data_sources` | Stable source identity, PK `source_id` | All 45 | **DDL defined** ([001](schema/001_provenance.sql)) | Not verified |
| `dbo.source_snapshots` | Raw snapshot ID, PK `(source_id, snapshot_sha256)` | All 45 | **DDL defined** ([001](schema/001_provenance.sql)) | Not verified |
| `dbo.fuel_prices` | National/aggregate pump prices, PK source + country + date + frequency + fuel + grade + service | MASE monthly/weekly, EU oil bulletin | **DDL defined** ([002](schema/002_fuel_prices.sql)) | Not verified |
| `dbo.refinery_capacity` | Annual country capacity, natural key source + country + year | EU refinery capacity | **Logical draft (S04)** | Not verified |
| `dbo.stations` / `dbo.station_fuel_prices` | Station dimension and timestamped station-level fuel prices | MIMIT registry and station price feeds | Candidate | Not verified |
| `dbo.oil_market_prices` / `dbo.exchange_rates` / `dbo.fuel_margins` | Market quotes, FX and margin indicators | Brent, CIF MED, ECB, MIMIT | Candidate | Not verified |
| `dbo.oil_supply` / `dbo.oil_production` | Stocks, imports and production | Eurostat, OPEC | Candidate | Not verified |
| `dbo.fuel_tax_rates` / `dbo.policy_events` | Dated fiscal validity and legal policy events | ADM and policy sources | Candidate | Not verified |
| `dbo.incentive_programs` / `dbo.incentive_utilization` / `dbo.policy_benefits` / `dbo.access_restrictions` | Funding programs, bookings and location-dependent rules | Ecobonus and policy sources | Candidate | Not verified |
| `dbo.ev_registrations` / `dbo.vehicle_fleet` | New registrations versus circulating vehicles | Ember, UNRAE, ACI, IEA | Candidate | Not verified |
| `dbo.charging_infrastructure` / `dbo.electricity_prices` / `dbo.charging_tariffs` / `dbo.vehicle_prices` | Charging capacity and vehicle/running-cost economics | EAFO, Motus-E, Eurostat, MIMIT, IEA | Candidate | Not verified |
| `dbo.fuel_demand` / `dbo.macro_controls` / `dbo.transport_activity` / `dbo.tourism_activity` | Consumption and contextual variables | MASE, ISTAT, Eurostat, MIT | Candidate | Not verified |
| `dbo.news_events` / `dbo.market_events` | Published events and market decisions | GDELT, press, sanctions, OPEC | Candidate | Not verified |

The authoritative *source-to-table* mapping for all 45 dataset directories is [source_catalog.csv](source_catalog.csv), also summarized in each dataset/category README. Candidates are architectural placeholders, not empty deployed tables.

## Draft: refinery capacity (S04)

Logical entity `refinery_capacity` for annual structural supply, retained separately from price time series:

| Attribute | Source field | Proposed SQL column / type |
| --- | --- | --- |
| Source ID, raw version | Directory + raw file fingerprint | `source_id VARCHAR(64)`, `source_snapshot_sha256 CHAR(64)` |
| Country and reporting year | `country`, `year` | `country_code CHAR(2)`, `[year] SMALLINT` |
| Refineries | `refineries` | `refineries INT NULL` |
| Primary technical throughput | `primary_capacity_kbbl_cd`, `primary_capacity_mt_a` | `DECIMAL(14,3) NULL` |
| Share of EU capacity | `pct_eu_total` | `DECIMAL(10,6) NULL` |
| Biorefineries | `biorefineries` | `INT NULL` |

**Proposed key:** `(source_id, country_code, year)`; planned composite snapshot FK to `source_snapshots`. Country names must be normalized to ISO-2 codes, annual alignment checked against the original workbook and source discrepancies resolved before physical DDL is approved. The existing `dbo.Refineries` loader creates a different table with `country` names; it is not a migration into this planned canonical shape.

## MASE monthly: defined mapping

[Dataset README](../fuel-market/mase-monthly-prices/README.md) · [Source JSON](../fuel-market/mase-monthly-prices/raw/prezzi_carburanti_mensili_dati_completi_dal_1996_a_20261118.json) · [Normalized CSV](../fuel-market/mase-monthly-prices/processed/fuel_prices_monthly_all.csv) · [QA report](../fuel-market/mase-monthly-prices/processed/validation_report.json).

| Normalized CSV field | Target `dbo.fuel_prices` | Rule |
| --- | --- | --- |
| `source_id` | `source_id` | Constant `MASE_MONTHLY_FUEL_PRICES`; FK to `data_sources` |
| Validation report `source_sha256` | `source_snapshot_sha256` | FK to `source_snapshots`, snapshot registered before insert |
| `date` | `period_start` | First day of reference month |
| `country_code`, `frequency` | Same named columns | `IT`, `month` |
| `fuel_type`, `service_mode` | Same named columns | `petrol`/`diesel`, `self_service` |
| Dataset source convention | `fuel_grade` | `source_defined`, until an independently documented grade exists |
| `product_code` | `source_product_code` | MASE product code 1 or 2, NOT a cross-source fuel ID |
| `retail_price_eur_l`, `net_price_eur_l`, `vat_eur_l`, `excise_eur_l` | Same named columns | Already scaled from EUR/1,000 L to EUR/L in processed CSV |

The SQL schema maps the **processed** CSV (not the original JSON); its monetary fields use `DECIMAL(12,5)`. Exactly 740 monthly petrol/diesel rows are present in that export, including 168 study-window rows (2019–2025). The S06 status is unchanged until an S07 load and database verification is performed.

## Updates to this inventory

At **S04**, add/adjust the logical entity and source mapping. At **S07**, create or migrate the canonical SQL table, record the execution/migration and confirm its existence/constraints in the real DB. Keep this inventory aligned with the per-source README and source catalog; never infer deployment from an unexecuted SQL file.
