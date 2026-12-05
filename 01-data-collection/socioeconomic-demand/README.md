# Socioeconomic Drivers & Fuel Demand

Economic and transport variables needed to explain fuel use and limit confounding.

**Place in the hierarchy:** [Project](../../README.md) → [Data Collection](../README.md) → **Socioeconomic Drivers & Fuel Demand** → individual datasets.

**Checkpoint (2026-12-04): 1/7 S09** — [MASE consumption](fuel-consumption/CERTIFICATION.md) certified for selected scope, 983,925 candidates / 724 snapshots / 1,074,148 lineage links, actual SQL PASS. Economic-controls selected S03 acquisition complete (18/18 flows, 9/9 historical documents, 47 originals; [R4](economic-controls/S03_ACQUISITION_R4_20261205.md)) ([S02/S03](economic-controls/S02_ACQUISITION_20261204.md)); five other datasets S02. Oil stock/import controls must reuse Category 1 certified facts instead of duplicating them. P01–P07 category audit and integrated B01–B06 remain pending; frozen Category 1–3 build unchanged.

## Dataset directories

Every row opens a dataset README with its **official source link, contents, field definitions, processing logic and discrepancy register**.

| Dataset directory | External source | Data / use | Grain | Status | SQL target |
| --- | --- | --- | --- | --- | --- |
| [`fuel-consumption/`](./fuel-consumption/README.md) | [MASE domestic petroleum consumption](https://sisen.mase.gov.it/dgsaie/consumi-petroliferi) | Motor-fuel deliveries/consumption as intermediate variable from EV adoption. | Monthly/YTD; product and territory | S09 · selected scope | `wds.fuel_demand` + evidence/decision/core reference (069) |
| [`economic-controls/`](./economic-controls/README.md) | [ISTAT activity and employment](https://esploradati.istat.it/) | Economic production, employment and activity as price/demand controls. | Monthly/annual by variable | S02 verified / S03 staged | `wds.macro_controls` (candidate) |
| [`regional-income/`](./regional-income/README.md) | [Eurostat disposable income by NUTS2](https://ec.europa.eu/eurostat/databrowser/product/page/nama_10r_2hhinc) | Purchasing power and affordability of new EVs by region. | Annual | S02 · Catalogued | `wds.macro_controls` (candidate) |
| [`inflation-hicp/`](./inflation-hicp/README.md) | [Eurostat harmonised inflation (HICP)](https://ec.europa.eu/eurostat/databrowser/view/prc_hicp_midx/default/table?lang=en) | General inflation and transport-price context. | Monthly | S02 · Catalogued | `wds.macro_controls` (candidate) |
| [`traffic-activity/`](./traffic-activity/README.md) | [MIT road mobility and ANAS traffic](https://www.mit.gov.it/) | Road and freight activity, particularly relevant for diesel consumption. | Monthly indicators if available | S02 · Catalogued | `wds.transport_activity` (candidate) |
| [`tourism-seasonality/`](./tourism-seasonality/README.md) | [ISTAT tourism and seasonal demand](https://esploradati.istat.it/) | Traffic/holiday/tourism seasonality as fuel-demand proxy. | Monthly/annual | S02 · Catalogued | `wds.tourism_activity` (candidate) |
| [`oil-stock-import-controls/`](./oil-stock-import-controls/README.md) | [Eurostat oil product imports by partner](https://ec.europa.eu/eurostat/databrowser/product/view/nrg_ti_oilm) | Supply chain exposure, imported products and origin composition. | Monthly | S02 · Catalogued | `wds.oil_supply` (candidate) |

Statuses follow the [nine-stage data lifecycle](../README.md#standard-dataset-lifecycle) and describe evidenced repository progress. A source link means **catalogued**, not downloaded; SQL import scripts do not establish that a database import ran.

## What each child directory contains

- **`README.md`** — source, scientific role, data schema, files and transformations.
- **`DISCREPANCIES.md`** — anomaly evidence, independent checks and accepted corrections.
- **Source-specific artifacts:** `raw/` archives originals; `processed/` holds SQL-compatible exports and QA reports; scripts implement collection, validation and database loading.

## Shared SQL destinations

The **SQL target** column groups compatible source observations into reusable tables; it does not mean that a database table has been deployed. Every row retains its stable `source_id` and raw snapshot fingerprint when loaded. **DDL** = schema written, **logical** = entity/key designed, **candidate** = preliminary destination. See the [ER diagram and table inventory](../database/ER.md) and [source registry](../database/source_catalog.csv).

## Relationship to other categories

Petrol/diesel deliveries, income, inflation, economic activity, traffic, tourism and imports.

**Analysis convention:** Respect each indicator's original frequency, units, revision history and release lag. Compare volume and mass statistics only after documented conversion.

[Collection workflow and SQL-compatible data contract](../README.md).
