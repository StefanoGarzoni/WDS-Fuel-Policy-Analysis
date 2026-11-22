# Fuel Market & Petroleum Prices

Pump prices and their market determinants: crude, refined products, exchange rates, distribution, refineries and supply.

**Place in the hierarchy:** [Project](../../README.md) → [Data Collection](../README.md) → **Fuel Market & Petroleum Prices** → individual datasets.


## Full available-history requirement

The 2019–2025 Italian study window is **not a collection cut-off**. All 13 category datasets must collect and process the entire verified source-available historical period using the same quality, normalization, SQL provenance and S09 gates. Source-specific coverage gaps and frequency changes must remain visible, rather than being filled or silently dropped. Published status in the table is the existing certified scope; it does not assert that every past or future release has been acquired.

For historical MIMIT feeds, **47 price/registry quarter pairs (2015-Q1 to 2026-Q3)** have immutable SHA-256 verified Release assets. The **28 pairs from 2019–2025** were S04 profiled first. The **19 additional pairs** remain to be audited; the new `.github/workflows/mimit-full-archive-s04-s05.yml` performs a Release-backed source profile and conservative triage for those 19 pairs and uploads evidence artifacts without auto-correcting source rows or advancing S09.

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

## Historical MIMIT source profiling — full 2019–2025 study period

**Both historical MIMIT datasets are S04.** All **94 immutable source archives** (47 price + 47 registry) from 2015-Q1 to 2026-Q3 are retained via [GitHub Releases](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/releases) with the [versioned original SHA-256 inventory](mimit-station-prices/manifest/github_release_assets.json). All **28 quarter-pairs** of the core 2019–2025 research period have undergone original-source profiling ([global research-window QA](mimit-station-registry/processed/2019_2025_research_window_source_QA.json)), while the 19 extra quarters outside the study period are stored but not yet profiled.

| Year | Parseable price observations | Parseable station-day registry rows | Same-day joined prices | Missing-match price rows | Days with usable prices |
| --- | ---: | ---: | ---: | ---: | ---: |
| [2019](mimit-station-registry/processed/2019_source_year_summary.json) | 34,787,377 | 8,316,189 | 34,758,291 | 29,086 | 363/365 |
| [2020](mimit-station-registry/processed/2020_source_year_summary.json) | 36,175,861 | 8,608,524 | 36,044,707 | 131,154 | 364/366 |
| [2021](mimit-station-registry/processed/2021_source_year_summary.json) | 33,630,533 | 8,022,446 | 33,518,820 | 111,713 | 363/365 |
| [2022](mimit-station-registry/processed/2022_source_year_summary.json) | 33,670,099 | 7,952,814 | 33,519,530 | 150,569 | 363/365 |
| [2023](mimit-station-registry/processed/2023_source_year_summary.json) | 33,947,543 | 8,208,065 | 33,797,587 | 149,956 | 365/365 |
| [2024](mimit-station-registry/processed/2024_source_year_summary.json) | 33,980,867 | 8,505,345 | 33,902,049 | 78,818 | 366/366 |
| [2025](mimit-station-registry/processed/2025_source_year_summary.json) | 33,701,401 | 8,814,850 | 33,646,143 | 55,258 | 364/365 |
| **Total** | **239,893,681** | **58,428,233** | **239,187,127** | **706,554** | **2,548/2,557** |

**Important quality distinctions:** The raw originals contain six further unparseable price CSV lines and **12,928 malformed anagrafica lines**; these are **not included** among parseable observations. Nine dates have no usable price observations, including original metadata-only CSVs and entirely missing daily members; see the [day-by-day ledger](mimit-station-registry/processed/2019_2025_research_window_source_QA.json). Corrupted lines, unescaped semicolons in addresses and original TAR duplicates remain traceable in the corresponding dataset `DISCREPANCIES.md` files.

**No real MIMIT observations have been inserted into SQL yet**. `wds.station_fuel_prices`, `wds.station_registry_snapshots` and the same-day LEFT JOIN view are defined and synthetic CI-tested; S05 cleaning/quality decisions and S06–S09 execution remain to complete.

## Shared SQL destinations

The **SQL target** column groups compatible source observations into reusable tables; it does not mean that a database table has been deployed. Every row retains its stable `source_id` and raw snapshot fingerprint when loaded. **DDL** = schema written, **logical** = entity/key designed, **candidate** = preliminary destination. See the [ER diagram and table inventory](../database/ER.md) and [source registry](../database/source_catalog.csv).

## Relationship to other categories

Fuel prices, oil and product quotations, exchange rates, margins, refinery capacity and inventories.

**Analysis convention:** Keep price levels distinct from returns, self-service distinct from served prices, and crude distinct from refined products. Normalize quote units and currencies before computing transmission lags.

[Collection workflow and SQL-compatible data contract](../README.md).
