# Socioeconomic Drivers & Fuel Demand

Economic and transport variables needed to explain fuel use and limit confounding.

**Place in the hierarchy:** [Project](../../README.md) → [Data Collection](../README.md) → **Socioeconomic Drivers & Fuel Demand** → individual datasets.

## Dataset directories

Every row opens a dataset README with its **official source link, contents, field definitions, processing logic and discrepancy register**.

| Dataset directory | External source | Data / use | Grain |
| --- | --- | --- | --- |
| [`fuel-consumption/`](./fuel-consumption/README.md) | [MASE domestic petroleum consumption](https://sisen.mase.gov.it/dgsaie/consumi-petroliferi) | Motor-fuel deliveries/consumption as intermediate variable from EV adoption. | Monthly; product breakdown |
| [`economic-controls/`](./economic-controls/README.md) | [ISTAT activity and employment](https://esploradati.istat.it/) | Economic production, employment and activity as price/demand controls. | Monthly/annual by variable |
| [`regional-income/`](./regional-income/README.md) | [Eurostat disposable income by NUTS2](https://ec.europa.eu/eurostat/databrowser/product/page/nama_10r_2hhinc) | Purchasing power and affordability of new EVs by region. | Annual |
| [`inflation-hicp/`](./inflation-hicp/README.md) | [Eurostat harmonised inflation (HICP)](https://ec.europa.eu/eurostat/databrowser/view/prc_hicp_midx/default/table?lang=en) | General inflation and transport-price context. | Monthly |
| [`traffic-activity/`](./traffic-activity/README.md) | [MIT road mobility and ANAS traffic](https://www.mit.gov.it/) | Road and freight activity, particularly relevant for diesel consumption. | Monthly indicators if available |
| [`tourism-seasonality/`](./tourism-seasonality/README.md) | [ISTAT tourism and seasonal demand](https://esploradati.istat.it/) | Traffic/holiday/tourism seasonality as fuel-demand proxy. | Monthly/annual |
| [`oil-stock-import-controls/`](./oil-stock-import-controls/README.md) | [Eurostat oil product imports by partner](https://ec.europa.eu/eurostat/databrowser/product/view/nrg_ti_oilm) | Supply chain exposure, imported products and origin composition. | Monthly |

## What each child directory contains

- **`README.md`** — source, scientific role, data schema, files and transformations.
- **`DISCREPANCIES.md`** — anomaly evidence, independent checks and accepted corrections.
- **Source-specific artifacts:** `raw/` archives originals; `processed/` holds SQL-compatible exports and QA reports; scripts implement collection, validation and database loading.

## Relationship to other categories

Petrol/diesel deliveries, income, inflation, economic activity, traffic, tourism and imports.

**Analysis convention:** Respect each indicator's original frequency, units, revision history and release lag. Compare volume and mass statistics only after documented conversion.

[Collection workflow and SQL-compatible data contract](../README.md).
