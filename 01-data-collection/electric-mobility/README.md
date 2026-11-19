# Electric Mobility

Vehicle adoption and charging infrastructure, including the relative cost of driving electrically.

**Place in the hierarchy:** [Project](../../README.md) → [Data Collection](../README.md) → **Electric Mobility** → individual datasets.

## Dataset directories

Every row opens a dataset README with its **official source link, contents, field definitions, processing logic and discrepancy register**.

| Dataset directory | External source | Data / use | Grain |
| --- | --- | --- | --- |
| [`ev-registrations/`](./ev-registrations/README.md) | [Ember monthly EV sales](https://ember-energy.org/data/monthly-ev-sales-data/) | BEV/PHEV sales and sales share as market adoption indicator. | Monthly; country coverage varies |
| [`italy-registrations/`](./italy-registrations/README.md) | [UNRAE Italian registration reports](https://www.unrae.it/dati-statistici/immatricolazioni) | Italy registrations by powertrain and total market denominator. | Monthly |
| [`aci-fleet/`](./aci-fleet/README.md) | [ACI Italian vehicle fleet](https://aci.gov.it/attivita-e-progetti/studi-e-ricerche/open-data/) | EV fleet stock and vehicle emission classes by geography. | Annual / province |
| [`charging-infrastructure/`](./charging-infrastructure/README.md) | [EAFO charging point inventory](https://alternative-fuels-observatory.ec.europa.eu/transport-mode/road/italy/infrastructure) | Public charging points and installed power, fast vs slow. | Time coverage varies |
| [`motus-e-charging/`](./motus-e-charging/README.md) | [Motus-E territorial charging reports](https://www.motus-e.org/studi_e_ricerche/le-infrastrutture-di-ricarica-a-uso-pubblico-in-italiasettima-edizione/) | Regional and city-level EV charging distribution, coverage and spatial measures. | Annual/report snapshots |
| [`eurostat-charging/`](./eurostat-charging/README.md) | [Eurostat annual charging infrastructure](https://ec.europa.eu/eurostat/databrowser/product/page/road_if_rchev) | Comparable EU national public recharging points/pools and power output. | Annual; 2019–2025 |
| [`electricity-prices/`](./electricity-prices/README.md) | [Eurostat household electricity tariffs](https://ec.europa.eu/eurostat/databrowser/view/nrg_pc_204/default/table?lang=en) | Relative running-cost comparison for EV versus internal combustion. | Half-yearly |
| [`public-charging-costs/`](./public-charging-costs/README.md) | [MIMIT public charging price reports](https://osservaprezzi.mise.gov.it/garante-per-la-sorveglianza-dei-prezzi/monitoraggi-2/carburanti/approfondimenti-mensili-ricarica-elettrica-per-autovetture) | Current public charging prices and fee differences. | Monthly reports (since 2025) |
| [`global-ev-trends/`](./global-ev-trends/README.md) | [IEA Global EV Data Explorer](https://www.iea.org/data-and-statistics/data-tools/global-ev-data-explorer) | EV sales/stock, charging rollout, energy and oil displacement estimates. | Annual, indicators vary |
| [`vehicle-affordability/`](./vehicle-affordability/README.md) | [IEA EV vehicle prices and affordability](https://www.iea.org/reports/global-ev-outlook-2026) | EV versus ICE purchase cost, model availability and battery-cost trends. | Annual/selected markets |

## What each child directory contains

- **`README.md`** — source, scientific role, data schema, files and transformations.
- **`DISCREPANCIES.md`** — anomaly evidence, independent checks and accepted corrections.
- **Source-specific artifacts:** `raw/` archives originals; `processed/` holds SQL-compatible exports and QA reports; scripts implement collection, validation and database loading.

## Relationship to other categories

EV registrations, fleet stocks, charging points and capacity, electricity tariffs and vehicle costs.

**Analysis convention:** Keep registration flows distinct from stock, points distinct from stations/connectors, and household electricity distinct from public charging tariffs.

[Collection workflow and SQL-compatible data contract](../README.md).
