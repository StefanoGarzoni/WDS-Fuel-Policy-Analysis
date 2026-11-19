# Socioeconomic Drivers, Consumption & Transport

Control for fuel demand, economic activity, purchasing power, seasonal transport patterns and other potential confounders.

## Dataset catalog

Status is the **repository acquisition state**, not a blanket claim that a full historical CSV has been downloaded. Sources marked *Source found* have a published provider page, but still require a coverage and licensing audit.

| Dataset / local documentation | Official source (direct link) | Status | Native frequency | What we need it for |
| --- | --- | --- | --- | --- |
| [MASE domestic petroleum consumption](./fuel-consumption/README.md) | [Official dataset / provider](https://sisen.mase.gov.it/dgsaie/consumi-petroliferi) | Source found | Monthly; product breakdown | Motor-fuel deliveries/consumption as intermediate variable from EV adoption. |
| [ISTAT activity and employment](./economic-controls/README.md) | [Official dataset / provider](https://esploradati.istat.it/) | Source found | Monthly/annual by variable | Economic production, employment and activity as price/demand controls. |
| [Eurostat disposable income by NUTS2](./regional-income/README.md) | [Official dataset / provider](https://ec.europa.eu/eurostat/databrowser/product/page/nama_10r_2hhinc) | Source found | Annual | Purchasing power and affordability of new EVs by region. |
| [Eurostat harmonised inflation (HICP)](./inflation-hicp/README.md) | [Official dataset / provider](https://ec.europa.eu/eurostat/databrowser/view/prc_hicp_midx/default/table?lang=en) | Source found | Monthly | General inflation and transport-price context. |
| [MIT road mobility and ANAS traffic](./traffic-activity/README.md) | [Official dataset / provider](https://www.mit.gov.it/) | Data location to confirm | Monthly indicators if available | Road and freight activity, particularly relevant for diesel consumption. |
| [ISTAT tourism and seasonal demand](./tourism-seasonality/README.md) | [Official dataset / provider](https://esploradati.istat.it/) | Source found; series to select | Monthly/annual | Traffic/holiday/tourism seasonality as fuel-demand proxy. |
| [Eurostat oil product imports by partner](./oil-stock-import-controls/README.md) | [Official dataset / provider](https://ec.europa.eu/eurostat/databrowser/product/view/nrg_ti_oilm) | Source found | Monthly | Supply chain exposure, imported products and origin composition. |

## Collection and validation workflow

1. Inspect the **original provider page** and confirm period, fields, rights and native granularity.
2. Preserve an unmodified dated snapshot and record publisher, source URL, checksum, release and retrieval dates.
3. Normalize to shared atomic keys; use explicit units and stable country/product/fuel codes.
4. Validate duplicates, missing periods, abnormal values, historical revisions and cross-source consistency.
5. Publish source-specific facts and reproducible period-aligned views; **do not fabricate missing monthly observations**.

## Source-specific requirements

- **Fuel market:** convert EUR/1,000 L only after checking source; retain petrol/diesel and self/served differences.
- **Policies:** distinguish announcement, legal approval and effective date; coordinate excise overlap with the fuel market stream.
- **Mobility:** differentiate new registrations, vehicle stock, charging stations, charging points and connectors.
- **Demand:** retain source frequency and publication lag; beware endogenous indicators.
- **News:** distinguish primary documents from journalism and auto-tagged events; respect text licensing.

Each dataset folder contains a source card with expected fields, use case, acquisition notes and QA checks. Create a `raw/` subdirectory when a source file is actually acquired; do not commit empty directories.
