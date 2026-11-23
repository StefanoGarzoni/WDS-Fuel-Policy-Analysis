# Fuel Market & Petroleum Prices

Pump prices and their market determinants: crude, refined products, exchange rates, distribution, refineries and supply.

**Place in the hierarchy:** [Project](../../README.md) → [Data Collection](../README.md) → **Fuel Market & Petroleum Prices** → individual datasets.

## Collection horizon (project-wide)

**Collect and process every period available from each primary source from 1 January 1970 through the most recent official published observation as of acquisition**; 2019–2025 remains only the main scientific comparison. If a dataset begins after 1970 (e.g., the ECB EUR reference rate starts in 1999 or historical MIMIT station archives begin in 2015), document that original-source boundary and do not invent older values. If a provider publishes additional dates, acquire a new immutable snapshot and re-run the relevant S03–S09 gates. Historical source rows earlier than 1970 need not be artificially discarded. An S09 claim applies only to the separately documented certified original-source vintage and scope.

**Verified current category progress (2026-11-23): 9 of 13 datasets at S09.** MASE monthly, MASE weekly, ECB EUR/USD, [Brent EIA](brent-crude/CERTIFICATION.md), [EU Weekly Oil Bulletin](eu-oil-bulletin/CERTIFICATION.md), [Eurostat Oil Imports & Stocks](oil-imports-stocks/CERTIFICATION.md), [EIA OPEC/global production](opec-production/CERTIFICATION.md), [UNSD national refinery capacity](refinery-capacity/CERTIFICATION.md) and [MIMIT current daily source, 2026-11-22 only](mimit-daily-prices/CERTIFICATION.md) are certified for their specific original-source snapshots and provider-available periods; the remaining four datasets retain their evidenced stages. Brent S09 is supported by [real SQL run #45061330178](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45061330178).

The European Commission price workbook's [real-data SQL certification #45064897959](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45064897959) verified 288,711 original prices (including flagged anomalies), 30,754 FX-reference cells, 63,530 road-fuel analytical groups and 2,122 joined Italian MASE weekly facts. The additional fiscal/consumption workbook sheets are retained original and are **not claimed S09** by the weekly-price source certification.

Eurostat monthly [oil stocks/imports S09 certification](oil-imports-stocks/CERTIFICATION.md) covers the complete two-source original `nrg_stk_oilm` and `nrg_ti_oilm` history with **32,320,255** numerical observations (including **29,381,646** true numeric zeros, not missing); **448** aligned original MASE Italian import-month facts and **328** stock-month facts were validated in [real SQL Server 2022 CI #45068798448](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45068798448). The 25,355,795 original missing cells were not imputed and 1,840 negative / 193,469 provisional values were preserved; repeated SQL load added zero facts. All actual original dates were processed, with provider-limited start years 2008/2013 under the 1970 acquisition rule.

The [MIMIT current daily S09 certification](mimit-daily-prices/CERTIFICATION.md) verifies **92,833** unmodified-source price rows and **23,977** matching same-day active station records from the owner-uploaded original files internally dated 2026-11-22, **all 115 unescaped-pipe registry records recovered with exact reversible rules**, **0** unmatched prices, second SQL import **0** added facts, and rollback success in [real-data SQL CI #45141029110](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45141029110). Automated MIMIT HTTPS re-download was blocked; original-source provenance is owner-supplied and explicitly qualified. This S09 includes **only one daily source vintage**; the 2015–2026 Q3 quarterly price and registry datasets remain S04 and are not silently advanced.

The [EIA OPEC/global crude+condensate production certification](opec-production/CERTIFICATION.md) covers the primary government archive's full original production history (1973–2026 July monthly; 1973–2025 annual), **522** original series and **117,527** source observations, including **35,718 genuine numeric zeros** and **8,461 retained original `--` missing markers**. [Real SQL Server CI #45144469223](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45144469223) compared every source fact, verified **696** original same-period OPEC-vs-World aggregates, zero duplicate reimports and source mutation rollback. **This is EIA-estimated crude *including lease condensate*; it is not an original OPEC crude-only report or production quota dataset.** The OPEC portal's original tabular reports were not bulk-acquired.

The [UNSD first-party national refinery capacity source S09 certificate](refinery-capacity/CERTIFICATION.md) covers **4,045 authentic 1990–2024 annual country/area source facts** (146 original area names; **685** original `Estimate` flags, **10** genuine source zeros). The **latest year 2024 is incomplete (27 areas)**. The original UNdata ZIP and CSV member SHA hashes were pinned; [real SQL Server 2022 run #45148800831](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45148800831) compared all 4,045 exact values/footnotes, verified **3,898** genuine consecutive-year derived changes, zero duplicate reinserts and transaction rollback. **This S09 does not certify Concawe's individual refinery sites, map, biorefinery counts or unrelated EV charging workbook.**

## Dataset directories

Every row opens a dataset README with its **official source link, contents, field definitions, processing logic and discrepancy register**.

| Dataset directory | External source | Data / use | Grain | Status | SQL target |
| --- | --- | --- | --- | --- | --- |
| [`mase-monthly-prices/`](./mase-monthly-prices/README.md) | [MASE national monthly pump prices](https://sisen.mase.gov.it/dgsaie/prezzi-mensili-carburanti) | Price, VAT, excise and ex-tax components; primary Italy price target. | Monthly; 1996–2026 | S09 · Analysis Ready | `wds.fuel_prices` (DDL) |
| [`mase-weekly-prices/`](./mase-weekly-prices/README.md) | [MASE national weekly pump prices](https://sisen.mase.gov.it/dgsaie/open-data) | Weekly Italy fuel-price forecasting and validation of monthly averages. | Weekly; historical | S09 · Analysis Ready | `wds.fuel_prices` (DDL) |
| [`mimit-station-prices/`](./mimit-station-prices/README.md) | [MIMIT historical station prices](https://www.mimit.gov.it/it/open-data/elenco-dataset/carburanti-archivio-prezzi) | Historical pump-price distribution across stations, provinces, brands and service types. | Daily snapshots; since 2015 | S04 · Profiling | `wds.station_fuel_prices` (DDL CI-tested) |
| [`mimit-daily-prices/`](./mimit-daily-prices/README.md) | [MIMIT current daily fuel prices and active stations](https://www.mimit.gov.it/it/open-data/elenco-dataset/carburanti-prezzi-praticati-e-anagrafica-degli-impianti) | 2026-11-22 manually obtained original pair; 92,833 prices, 23,977 stations, all 115 original delimiter defects reversibly recovered; 0 same-day unmatched prices, 59 unchanged product labels. **Single-day certification only**, historical datasets stay S04. | Current daily vintage **2026-11-22** (not historical coverage) | S09 · Analysis Ready **for this snapshot** | `wds.station_fuel_prices` + `wds.station_registry_snapshots` (real SQL CI) |
| [`mimit-station-registry/`](./mimit-station-registry/README.md) | [MIMIT station registry](https://www.mimit.gov.it/it/open-data/elenco-dataset/carburanti-prezzi-praticati-e-anagrafica-degli-impianti) | Station coordinates, brands, motorway locations and stable identifiers for price joins. | Daily historical snapshots | S04 · Profiling | `wds.stations` + `wds.station_registry_snapshots` (DDL) |
| [`eu-oil-bulletin/`](./eu-oil-bulletin/README.md) | [European Commission Weekly Oil Bulletin](https://energy.ec.europa.eu/data-and-analysis/weekly-oil-bulletin_en) | 288,711 original taxed/untaxed prices, 30,754 exchange references, 30 geographies, six products; all source-available 2005–2026 weeks. | Weekly Monday prices; 2005–2026 | S09 · Analysis Ready | `wds.eu_oil_bulletin_prices` + source FX (real SQL CI) |
| [`brent-crude/`](./brent-crude/README.md) | [EIA original Brent Europe spot FOB daily XLS](https://www.eia.gov/dnav/pet/hist_xls/RBRTEd.xls) | 9,132 original daily USD/barrel quotes; complete 1987–2026 available history, same-day ECB FX and MASE joins. | Observed daily; 1987–2026 | S09 · Analysis Ready | `wds.oil_market_prices` (real SQL CI verified) |
| [`ecb-fx/`](./ecb-fx/README.md) | [ECB original EUR/USD history](https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.zip) | 7,141 official daily EUR/USD quotes, 1999–2026; conversion to EUR/barrel. | Business days; 1999–2026 | S09 · Analysis Ready | `wds.exchange_rates` (SQL CI verified) |
| [`refined-wholesale/`](./refined-wholesale/README.md) | [CIF MED refined-product quotations](https://osservaprezzi.mise.gov.it/garante-per-la-sorveglianza-dei-prezzi/monitoraggi-2/carburanti/relazione-trimestrale-carburanti) | Wholesale Mediterranean gasoline and diesel inputs beyond crude Brent. | Quarterly reports / referenced quotes | S02 · Catalogued | `wds.oil_market_prices` (candidate) |
| [`retail-margins/`](./retail-margins/README.md) | [MIMIT theoretical gross distribution margin](https://osservaprezzi.mise.gov.it/garante-per-la-sorveglianza-dei-prezzi/monitoraggi-2/carburanti/relazione-trimestrale-carburanti) | Assess retail margin proxy relative to CIF MED and ex-tax pump price. | Quarterly reports | S02 · Catalogued | `wds.fuel_margins` (candidate) |
| [`refinery-capacity/`](./refinery-capacity/README.md) | [United Nations Statistics Division — UNdata crude petroleum refinery capacity](https://data.un.org/legacy/Data.aspx?d=EDATA&f=cmID%3ACR%3BtrID%3A131) | **4,045 original annual country/area capacities**, 146 named areas, **685 estimated**, 10 true zeros; 2024 coverage partial (27 areas). **Not** facility counts/Concawe individual refinery map; older unrelated EV workbook excluded. | Annual; source-provided **1990–2024**, partial latest year | S09 · Analysis Ready **for UNSD national capacities** | `wds.refinery_capacity` + year-gap-safe view (real SQL CI) |
| [`oil-imports-stocks/`](./oil-imports-stocks/README.md) | [Eurostat `nrg_stk_oilm`](https://ec.europa.eu/eurostat/databrowser/product/view/nrg_stk_oilm) + [`nrg_ti_oilm`](https://ec.europa.eu/eurostat/databrowser/product/view/nrg_ti_oilm) | 32,320,255 authentic monthly numeric observations; 29,381,646 genuine zeros losslessly encoded, all original codes/flags, actual 2008/2013–2026 periods. | Monthly; original imports 2008–2026, stocks 2013–2026 | S09 · Analysis Ready | `wds.oil_supply_nonzero` + `wds.oil_supply_zero_runs` (real SQL CI) |
| [`opec-production/`](./opec-production/README.md) | [EIA International Statistics (original OPEC & World production series)](https://www.eia.gov/opendata/bulk/INTL.zip) | **EIA crude oil including lease condensate**, not OPEC-reported crude-only or quotas; 522 monthly/annual source series, 117,527 original observed/missing cells, 261 geographies incl EIA-defined OPEC aggregate. | Monthly **1973–2026-07**; annual **1973–2025** | S09 · Analysis Ready **for EIA source definition** | `wds.oil_production` + source series (real SQL CI) |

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

**No real HISTORICAL MIMIT quarterly observations have been inserted into SQL yet**. The separate 2026-11-22 current-feed dataset *has* completed real SQL S09; its one day must not be mistaken for certifying the archived history. `wds.station_fuel_prices`, `wds.station_registry_snapshots` and the same-day LEFT JOIN view are defined and synthetic CI-tested; S05 cleaning/quality decisions and S06–S09 execution remain to complete.

## Shared SQL destinations

The **SQL target** column groups compatible source observations into reusable tables; it does not mean that a database table has been deployed. Every row retains its stable `source_id` and raw snapshot fingerprint when loaded. **DDL** = schema written, **logical** = entity/key designed, **candidate** = preliminary destination. See the [ER diagram and table inventory](../database/ER.md) and [source registry](../database/source_catalog.csv).

## Relationship to other categories

Fuel prices, oil and product quotations, exchange rates, margins, refinery capacity and inventories.

**Analysis convention:** Keep price levels distinct from returns, self-service distinct from served prices, and crude distinct from refined products. Normalize quote units and currencies before computing transmission lags.

[Collection workflow and SQL-compatible data contract](../README.md).
