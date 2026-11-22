# Fuel Market & Petroleum Prices

Pump prices and their market determinants: crude, refined products, exchange rates, distribution, refineries and supply.

**Place in the hierarchy:** [Project](../../README.md) → [Data Collection](../README.md) → **Fuel Market & Petroleum Prices** → individual datasets.

## Dataset directories

Every row opens a dataset README with its **official source link, contents, field definitions, processing logic and discrepancy register**.

| Dataset directory | External source | Data / use | Grain | Status | SQL target |
| --- | --- | --- | --- | --- | --- |
| [`mase-monthly-prices/`](./mase-monthly-prices/README.md) | [MASE national monthly pump prices](https://sisen.mase.gov.it/dgsaie/prezzi-mensili-carburanti) | Price, VAT, excise and ex-tax components; primary Italy price target. | Monthly; 1996–2026 | S09 · Analysis Ready | `wds.fuel_prices` (DDL) |
| [`mase-weekly-prices/`](./mase-weekly-prices/README.md) | [MASE national weekly pump prices](https://sisen.mase.gov.it/dgsaie/open-data) | Weekly Italy fuel-price forecasting and validation of monthly averages. | Weekly; historical | S09 · Analysis Ready | `wds.fuel_prices` (DDL) |
| [`mimit-station-prices/`](./mimit-station-prices/README.md) | [MIMIT historical station prices](https://www.mimit.gov.it/it/open-data/elenco-dataset/carburanti-archivio-prezzi) | Historical pump-price distribution across stations, provinces, brands and service types. | Daily snapshots; since 2015 | S04 · Profiling | `wds.station_fuel_prices` (DDL CI-tested) |
| [`mimit-daily-prices/`](./mimit-daily-prices/README.md) | [MIMIT current daily prices](https://www.mimit.gov.it/it/open-data/elenco-dataset/carburanti-prezzi-praticati-e-anagrafica-degli-impianti) | Daily acquisition, newest prices, station reporting times and price anomalies. | Daily; current feed | S02 · Catalogued | `wds.station_fuel_prices` (candidate) |
| [`mimit-station-registry/`](./mimit-station-registry/README.md) | [MIMIT station registry](https://www.mimit.gov.it/it/open-data/elenco-dataset/carburanti-prezzi-praticati-e-anagrafica-degli-impianti) | Station coordinates, brands, motorway locations and stable identifiers for price joins. | Daily historical snapshots | S04 · Profiling | `wds.stations` + `wds.station_registry_snapshots` (DDL) |
| [`eu-oil-bulletin/`](./eu-oil-bulletin/README.md) | [EU Weekly Oil Bulletin](https://energy.ec.europa.eu/data-and-analysis/weekly-oil-bulletin_en) | Comparable EU prices with/without tax, limited DE/FR/ES benchmark. | Weekly; since 2005 | S02 · Catalogued | `wds.fuel_prices` (candidate) |
| [`brent-crude/`](./brent-crude/README.md) | [FRED/EIA Brent spot](https://fred.stlouisfed.org/series/DCOILBRENTEU) | Crude oil cost benchmark in USD/barrel; test lead/lag effects. | Trading days | S02 · Catalogued | `wds.oil_market_prices` (candidate) |
| [`ecb-fx/`](./ecb-fx/README.md) | [ECB EUR/USD reference rates](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html) | Convert oil quotes from USD/barrel to EUR/barrel. | Business days | S02 · Catalogued | `wds.exchange_rates` (candidate) |
| [`refined-wholesale/`](./refined-wholesale/README.md) | [CIF MED refined-product quotations](https://osservaprezzi.mise.gov.it/garante-per-la-sorveglianza-dei-prezzi/monitoraggi-2/carburanti/relazione-trimestrale-carburanti) | Wholesale Mediterranean gasoline and diesel inputs beyond crude Brent. | Quarterly reports / referenced quotes | S02 · Catalogued | `wds.oil_market_prices` (candidate) |
| [`retail-margins/`](./retail-margins/README.md) | [MIMIT theoretical gross distribution margin](https://osservaprezzi.mise.gov.it/garante-per-la-sorveglianza-dei-prezzi/monitoraggi-2/carburanti/relazione-trimestrale-carburanti) | Assess retail margin proxy relative to CIF MED and ex-tax pump price. | Quarterly reports | S02 · Catalogued | `wds.fuel_margins` (candidate) |
| [`refinery-capacity/`](./refinery-capacity/README.md) | [EU refinery capacity / biorefineries](https://ec.europa.eu/eurostat/web/energy/database) | Number and technical capacity of refineries as structural supply controls. | Annual; 2009–2025 | S04 · Parsing | `wds.refinery_capacity` (logical) |
| [`oil-imports-stocks/`](./oil-imports-stocks/README.md) | [Eurostat crude/product imports and stocks](https://ec.europa.eu/eurostat/databrowser/product/view/nrg_stk_oilm) | Inventory dynamics as potential oil-market supply controls; imports by origin via nrg_ti_oilm. | Monthly | S02 · Catalogued | `wds.oil_supply` (candidate) |
| [`opec-production/`](./opec-production/README.md) | [OPEC oil output and supply reports](https://www.opec.org/) | Global supply and production policy context for Brent movements. | Monthly reports | S02 · Catalogued | `wds.oil_production` (candidate) |

Statuses follow the [nine-stage data lifecycle](../README.md#standard-dataset-lifecycle) and describe evidenced repository progress. A source link means **catalogued**, not downloaded; SQL import scripts do not establish that a database import ran.

## What each child directory contains

- **`README.md`** — source, scientific role, data schema, files and transformations.
- **`DISCREPANCIES.md`** — anomaly evidence, independent checks and accepted corrections.
- **Source-specific artifacts:** `raw/` archives originals; `processed/` holds SQL-compatible exports and QA reports; scripts implement collection, validation and database loading.

## Historical MIMIT source retention

The station-price and historical station-registry folders share the official 2015–2026 Q3 archive index. The [92-asset dual-source acquisition plan](mimit-station-prices/manifest/archives_2015_2026_planned.csv) preserves both original columns (prices and anagrafica); **2019–2025 remains the research window**. Large verified original archives will reside in year-grouped GitHub Releases with an on-Git manifest of SHA-256 hashes, not in the Git history. Neither MIMIT dataset is promoted beyond S02 merely because the plan exists.

### 2019 original-source S04 milestone

The [verified 2019 summary](mimit-station-registry/processed/2019_source_year_summary.json) consolidates the **four quarterly original price/anagrafica pairs**: 365 daily price files, **363 days with usable price observations**, **34,787,377** observed price facts, **8,316,189** registry station-day rows, **34,758,291 (99.91639%)** same-day matched price facts and **29,086** unmatched facts. The two original price files for 2019-10-03 and 2019-10-04 contain extraction metadata only and **no price records**. Missing historical values have not been manufactured. The other 43 quarter-pairs are retained but still await S04 source profiling.
## Shared SQL destinations

The **SQL target** column groups compatible source observations into reusable tables; it does not mean that a database table has been deployed. Every row retains its stable `source_id` and raw snapshot fingerprint when loaded. **DDL** = schema written, **logical** = entity/key designed, **candidate** = preliminary destination. See the [ER diagram and table inventory](../database/ER.md) and [source registry](../database/source_catalog.csv).

## Relationship to other categories

Fuel prices, oil and product quotations, exchange rates, margins, refinery capacity and inventories.

**Analysis convention:** Keep price levels distinct from returns, self-service distinct from served prices, and crude distinct from refined products. Normalize quote units and currencies before computing transmission lags.

[Collection workflow and SQL-compatible data contract](../README.md).
