# Electric Mobility, Vehicles & Charging

Observe adoption flows, electric fleet stock, charging access, purchase prices and costs of driving electric.

## Dataset catalog

Status is the **repository acquisition state**, not a blanket claim that a full historical CSV has been downloaded. Sources marked *Source found* have a published provider page, but still require a coverage and licensing audit.

| Dataset / local documentation | Official source (direct link) | Status | Native frequency | What we need it for |
| --- | --- | --- | --- | --- |
| [Ember monthly EV sales](./ev-registrations/README.md) | [Official dataset / provider](https://ember-energy.org/data/monthly-ev-sales-data/) | Source found | Monthly; country coverage varies | BEV/PHEV sales and sales share as market adoption indicator. |
| [UNRAE Italian registration reports](./italy-registrations/README.md) | [Official dataset / provider](https://www.unrae.it/dati-statistici/immatricolazioni) | Source found | Monthly | Italy registrations by powertrain and total market denominator. |
| [ACI Italian vehicle fleet](./aci-fleet/README.md) | [Official dataset / provider](https://aci.gov.it/attivita-e-progetti/studi-e-ricerche/open-data/) | Source found | Annual / province | EV fleet stock and vehicle emission classes by geography. |
| [EAFO charging point inventory](./charging-infrastructure/README.md) | [Official dataset / provider](https://alternative-fuels-observatory.ec.europa.eu/transport-mode/road/italy/infrastructure) | Source found | Time coverage varies | Public charging points and installed power, fast vs slow. |
| [Motus-E territorial charging reports](./motus-e-charging/README.md) | [Official dataset / provider](https://www.motus-e.org/studi_e_ricerche/le-infrastrutture-di-ricarica-a-uso-pubblico-in-italiasettima-edizione/) | Reports available | Annual/report snapshots | Regional and city-level EV charging distribution, coverage and spatial measures. |
| [Eurostat annual charging infrastructure](./eurostat-charging/README.md) | [Official dataset / provider](https://ec.europa.eu/eurostat/databrowser/product/page/road_if_rchev) | Source found | Annual; 2019–2025 | Comparable EU national public recharging points/pools and power output. |
| [Eurostat household electricity tariffs](./electricity-prices/README.md) | [Official dataset / provider](https://ec.europa.eu/eurostat/databrowser/view/nrg_pc_204/default/table?lang=en) | Source found | Half-yearly | Relative running-cost comparison for EV versus internal combustion. |
| [MIMIT public charging price reports](./public-charging-costs/README.md) | [Official dataset / provider](https://osservaprezzi.mise.gov.it/garante-per-la-sorveglianza-dei-prezzi/monitoraggi-2/carburanti/approfondimenti-mensili-ricarica-elettrica-per-autovetture) | Limited archive | Monthly reports (since 2025) | Current public charging prices and fee differences. |
| [IEA Global EV Data Explorer](./global-ev-trends/README.md) | [Official dataset / provider](https://www.iea.org/data-and-statistics/data-tools/global-ev-data-explorer) | Source found | Annual, indicators vary | EV sales/stock, charging rollout, energy and oil displacement estimates. |
| [IEA EV vehicle prices and affordability](./vehicle-affordability/README.md) | [Official dataset / provider](https://www.iea.org/reports/global-ev-outlook-2026) | Partial; coverage uncertain | Annual/selected markets | EV versus ICE purchase cost, model availability and battery-cost trends. |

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
