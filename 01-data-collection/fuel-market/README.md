# Fuel Market & Petroleum Prices

Direct determinants of Italian petrol and diesel prices: pump prices, upstream crude and refined markets, foreign exchange, refining, taxes and station-level competition.

## Dataset catalog

Status is the **repository acquisition state**, not a blanket claim that a full historical CSV has been downloaded. Sources marked *Source found* have a published provider page, but still require a coverage and licensing audit.

| Dataset / local documentation | Official source (direct link) | Status | Native frequency | What we need it for |
| --- | --- | --- | --- | --- |
| [MASE national monthly pump prices](./mase-monthly-prices/README.md) | [Official dataset / provider](https://sisen.mase.gov.it/dgsaie/prezzi-mensili-carburanti) | Tracked raw | Monthly; 1996–2026 | Price, VAT, excise and ex-tax components; primary Italy price target. |
| [MASE national weekly pump prices](./mase-weekly-prices/README.md) | [Official dataset / provider](https://sisen.mase.gov.it/dgsaie/open-data) | Source found | Weekly; historical | Weekly Italy fuel-price forecasting and validation of monthly averages. |
| [MIMIT historical station prices](./mimit-station-prices/README.md) | [Official dataset / provider](https://www.mimit.gov.it/it/open-data/elenco-dataset/carburanti-archivio-prezzi) | Source found | Daily snapshots; since 2015 | Historical pump-price distribution across stations, provinces, brands and service types. |
| [MIMIT current daily prices](./mimit-daily-prices/README.md) | [Official dataset / provider](https://www.mimit.gov.it/it/open-data/elenco-dataset/carburanti-prezzi-praticati-e-anagrafica-degli-impianti) | Source found | Daily; current feed | Daily acquisition, newest prices, station reporting times and price anomalies. |
| [MIMIT station registry](./mimit-station-registry/README.md) | [Official dataset / provider](https://www.mimit.gov.it/it/open-data/elenco-dataset/carburanti-prezzi-praticati-e-anagrafica-degli-impianti) | Source found | Daily historical snapshots | Station coordinates, brands, motorway locations and stable identifiers for price joins. |
| [EU Weekly Oil Bulletin](./eu-oil-bulletin/README.md) | [Official dataset / provider](https://energy.ec.europa.eu/data-and-analysis/weekly-oil-bulletin_en) | Source found | Weekly; since 2005 | Comparable EU prices with/without tax, limited DE/FR/ES benchmark. |
| [FRED/EIA Brent spot](./brent-crude/README.md) | [Official dataset / provider](https://fred.stlouisfed.org/series/DCOILBRENTEU) | Source found | Trading days | Crude oil cost benchmark in USD/barrel; test lead/lag effects. |
| [ECB EUR/USD reference rates](./ecb-fx/README.md) | [Official dataset / provider](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html) | Source found | Business days | Convert oil quotes from USD/barrel to EUR/barrel. |
| [CIF MED refined-product quotations](./refined-wholesale/README.md) | [Official dataset / provider](https://osservaprezzi.mise.gov.it/garante-per-la-sorveglianza-dei-prezzi/monitoraggi-2/carburanti/relazione-trimestrale-carburanti) | Historical series unresolved | Quarterly reports / referenced quotes | Wholesale Mediterranean gasoline and diesel inputs beyond crude Brent. |
| [MIMIT theoretical gross distribution margin](./retail-margins/README.md) | [Official dataset / provider](https://osservaprezzi.mise.gov.it/garante-per-la-sorveglianza-dei-prezzi/monitoraggi-2/carburanti/relazione-trimestrale-carburanti) | Historical series unresolved | Quarterly reports | Assess retail margin proxy relative to CIF MED and ex-tax pump price. |
| [EU refinery capacity / biorefineries](./refinery-capacity/README.md) | [Official dataset / provider](https://ec.europa.eu/eurostat/web/energy/database) | Tracked extracted text | Annual; 2009–2025 | Number and technical capacity of refineries as structural supply controls. |
| [Eurostat crude/product imports and stocks](./oil-imports-stocks/README.md) | [Official dataset / provider](https://ec.europa.eu/eurostat/databrowser/product/view/nrg_stk_oilm) | Source found | Monthly | Inventory dynamics as potential oil-market supply controls; imports by origin via nrg_ti_oilm. |
| [OPEC oil output and supply reports](./opec-production/README.md) | [Official dataset / provider](https://www.opec.org/) | Reports available | Monthly reports | Global supply and production policy context for Brent movements. |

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
