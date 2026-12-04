# Socioeconomic Drivers & Fuel Demand

Economic and transport variables needed to explain fuel use and limit confounding.

**Place in the hierarchy:** [Project](../../README.md) → [Data Collection](../README.md) → **Socioeconomic Drivers & Fuel Demand** → individual datasets.

**Parallel acquisition checkpoint (2026-12-03):** first dataset, [MASE consumption](fuel-consumption/S02_SOURCE_ASSESSMENT_20261203.md), has R4 verified 715 originals and [partial S06 candidate](fuel-consumption/R4_PRIMARY_CANDIDATE_20261203.md) for 496 workbooks. R4 source and candidate release published and hash verified; [R5 legacy](fuel-consumption/R5_LEGACY_20261204.md) normalized all 192 historical HTML originals. [R6](fuel-consumption/R6_RECONCILIATION_20261204.md) reconciles revisions and normalizes selected BEN/external historical comparison positions; [R7 consolidation](fuel-consumption/R7_CONSOLIDATION_20261204.md) verified 980,970 SISEN candidates and 1,068,313 lineage links. [R8 preliminary delta](fuel-consumption/R8_PRELIMINARY_DELTA_20261204.md) adds Jan–Oct 2026 quantities (2,880 candidates). [R9 owner gate](fuel-consumption/R9_SQL_GATE_20261204.md) stages two Istat companion sources (75 values) and one cumulative publication/replay/SQL test; UNEM excluded from redistributable scope pending permission. Full assembly and actual SQL pending. The remaining six are S02. Existing Category 1 oil import/stock facts are a reuse candidate for the seventh dataset, not a second copy of the same observations. Existing integrated B01–B06 frozen scope remains unchanged.

## Dataset directories

Every row opens a dataset README with its **official source link, contents, field definitions, processing logic and discrepancy register**.

| Dataset directory | External source | Data / use | Grain | Status | SQL target |
| --- | --- | --- | --- | --- | --- |
| [`fuel-consumption/`](./fuel-consumption/README.md) | [MASE domestic petroleum consumption](https://sisen.mase.gov.it/dgsaie/consumi-petroliferi) | Motor-fuel deliveries/consumption as intermediate variable from EV adoption. | Monthly/YTD; product and territory | S05 / partial S06 candidate | `wds.fuel_demand` + evidence/decision/core reference (DDL draft) |
| [`economic-controls/`](./economic-controls/README.md) | [ISTAT activity and employment](https://esploradati.istat.it/) | Economic production, employment and activity as price/demand controls. | Monthly/annual by variable | S02 · Catalogued | `wds.macro_controls` (candidate) |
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
