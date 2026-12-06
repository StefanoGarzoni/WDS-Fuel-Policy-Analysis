# Socioeconomic Drivers & Fuel Demand

Economic and transport variables needed to explain fuel use and limit confounding.

**Place in the hierarchy:** [Project](../../README.md) → [Data Collection](../README.md) → **Socioeconomic Drivers & Fuel Demand** → individual datasets.

**Checkpoint (2026-12-06): 1/7 S09** — [MASE consumption](fuel-consumption/CERTIFICATION.md) selected scope certified. [ISTAT Economic Controls](economic-controls/S04_NATIVE_AUDIT_20261206.md) S03 and SDMX native structural S04 PASS, 18/18 flows, 47 originals; historical workbook cells and semantic scope pending. [Eurostat macro batch](EUROSTAT_MACRO_BATCH_20261205.md) regional income/HICP selected S03 acquired, complete structural S04 audit ([R3](EUROSTAT_MACRO_R3_20261205.md)); oil controls [reuse mapped](oil-stock-import-controls/REUSE_SCOPE_20261205.md), revision originals acquired, exact old/new comparison pending. Traffic and tourism selected statistical acquisition complete, [R3 structural audit](TRAFFIC_TOURISM_R3_20261206.md) PASS; historical/document gaps and rights pending. P01–P07 and B01–B06 pending. Main's 069 collision still requires reconciliation.

## Dataset directories

Every row opens a dataset README with its **official source link, contents, field definitions, processing logic and discrepancy register**.

| Dataset directory | External source | Data / use | Grain | Status | SQL target |
| --- | --- | --- | --- | --- | --- |
| [`fuel-consumption/`](./fuel-consumption/README.md) | [MASE domestic petroleum consumption](https://sisen.mase.gov.it/dgsaie/consumi-petroliferi) | Motor-fuel deliveries/consumption as intermediate variable from EV adoption. | Monthly/YTD; product and territory | S09 · selected scope | `wds.fuel_demand` + evidence/decision/core reference (069) |
| [`economic-controls/`](./economic-controls/README.md) | [ISTAT activity and employment](https://esploradati.istat.it/) | Economic production, employment and activity as price/demand controls. | Monthly/annual by variable | S03 verified / S04 SDMX structural PASS | `wds.macro_controls` (candidate) |
| [`regional-income/`](./regional-income/README.md) | [Eurostat disposable income by NUTS2](https://ec.europa.eu/eurostat/databrowser/product/page/nama_10r_2hhinc) | Purchasing power and affordability of new EVs by region. | Annual | S03 verified / S04 structural PASS | `wds.macro_controls` (candidate) |
| [`inflation-hicp/`](./inflation-hicp/README.md) | [Eurostat harmonised inflation (HICP)](https://ec.europa.eu/eurostat/databrowser/view/prc_hicp_midx/default/table?lang=en) | General inflation and transport-price context. | Monthly | S03 verified / S04 structural PASS | `wds.macro_controls` (candidate) |
| [`traffic-activity/`](./traffic-activity/README.md) | [MIT road mobility and ANAS traffic](https://www.mit.gov.it/) | Road and freight activity, particularly relevant for diesel consumption. | Monthly/quarterly/annual by measure | S03 statistical / S04 structural PASS | `wds.transport_activity` (candidate) |
| [`tourism-seasonality/`](./tourism-seasonality/README.md) | [ISTAT tourism and seasonal demand](https://esploradati.istat.it/) | Traffic/holiday/tourism seasonality as fuel-demand proxy. | Monthly/annual | S03 statistical / S04 structural PASS | `wds.tourism_activity` (candidate) |
| [`oil-stock-import-controls/`](./oil-stock-import-controls/README.md) | [Eurostat oil product imports by partner](https://ec.europa.eu/eurostat/databrowser/product/view/nrg_ti_oilm) | Supply chain exposure, imported products and origin composition. | Monthly | Reuse mapped; SQL check pending | `wds.v_oil_supply_all_observed` (existing source) |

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

S05 partial reconciliation (2026-12-06): [checkpoint and owner gate](S05_RECONCILIATION_20261206.md); [shared model contract](MACRO_MODEL_CONTRACT_20261206.md). GDP 12,969 common exact numeric matches reviewed; historical and oil full comparison staged. Only MASE S09; no migration yet.

S05 owner gate review (2026-12-06): [verified evidence and oil sparse normalization](S05_OWNER_REVIEW_20261206.md), 151,522 revision rows, 113 historical workbooks / 526 sheets / 368,779 cells. Historical semantic selection and real SQL pending. No new S09.
