# Phase 01 — Data Collection & Integration

**Goal:** reproducibly collect and validate observations for Italy (2019–2025 core) and a limited DE/FR/ES benchmark, while retaining longer price-market history for forecasting. Every source is documented in English with an official link, role, frequency and **actual acquisition status**.

## Full dataset catalogs

| Category | Source cards | What it covers | Explore |
| --- | ---: | --- | --- |
| Fuel Market & Petroleum Prices | 13 | MASE monthly/weekly prices, MIMIT historical/current and station registry, EU prices, Brent/FX, wholesale CIF MED, margins, refinery capacity, imports/stocks and OPEC output | [Fuel market catalog](fuel-market/README.md) |
| Fiscal Policies & Incentives | 9 | Fuel taxes, Ecobonus, booking uptake, CO2/Euro rules, LEZ, local benefits, charging grants and AFIR | [Policy catalog](policies-and-incentives/README.md) |
| Electric Mobility | 10 | Ember/UNRAE/ACI/IEA vehicles, EAFO/Motus-E/Eurostat chargers, electricity and public charging price, vehicle affordability | [Mobility catalog](electric-mobility/README.md) |
| Socioeconomic & Demand | 7 | Fuel consumption, income, inflation, traffic, tourism, industrial activity and import-related controls | [Demand catalog](socioeconomic-demand/README.md) |
| Events & News | 6 | Dated laws, GDELT, official press, OPEC, sanctions and geopolitical events | [Events catalog](events-and-news/README.md) |
| **Total** | **45** | Source families and dataset cards (not 45 already downloaded datasets) | |

### What is already in this repo?
- [MASE monthly fuel-price JSON](fuel-market/mase-monthly-prices/README.md) — historical source-shaped raw file.
- [Italian ADM rates PDF](policies-and-incentives/fuel-taxes/README.md) — document pending legal-rate extraction.
- [Refinery workbook and extracted figures](fuel-market/refinery-capacity/README.md) — upstream provenance and tabular validation pending.
- [Web data collection teaching notebook](resources/README.md) — reference only, not an active ETL pipeline.

These files were moved **without changing their binary contents** from the legacy `docs/` and `scripts/` locations. SQL loaders live next to their source and require explicit `--apply` to write to SQL Server.

## Research connections
- Direct price determinants: crude → refined gasoline/gasoil → wholesale/net price → taxes → retail price.
- Indirect mobility pathway: EV incentives/standards → vehicle purchases and charging → EV fleet → fuel deliveries/demand → possible price effects (potentially small/lagged).
- Confounders and external shocks: EUR/USD, inventory, income, driving activity, sanctions, OPEC output and expectations.
- Forecasting: strictly chronological test sets, source publication lags, no realized future Brent/EV data used as known forecast features.

## ETL and data contract
`source → immutable raw snapshot → parsing → source-specific atomic facts → validation report → canonical temporal and geographic keys → derived analysis views`.

**Important:** Keep weekly, daily, monthly, quarterly and annual observations at native frequency. Store observation period, source publication time, retrieval time, original units, country codes and the transformation applied. Do not manufacture observations by copying annual values into 12 monthly rows.

### Suggested analytical tables
`fuel_prices`, `oil_market`, `fx_rates`, `policy_events`, `ev_registrations`, `ev_fleet`, `charging_infrastructure`, `fuel_demand`, `macro_controls`, `news_events`. Source keys include location, fuel type, service mode and actual observation period as needed.

## Collection checks before analysis
1. Source ownership, license, data downloadability and exact historical coverage verified.
2. Stable keys, explicit units and no duplicates or incorrectly mixed periods.
3. Coverage/missingness report for Italy 2019–2025; EU benchmark optional but documented.
4. Numeric reconciliation: total versus tax/net components; fuel grade and self/served consistency.
5. Versioned snapshots, parser tests, reproducible joins and honest publication-lag treatment.
6. Both petrol and diesel monthly series and at least one weekly series ready before modeling.

**Division of work:** market prices/oil/currency versus policies/incentives/taxes; fiscal columns in observed prices are checked against enacted rates, never counted twice.
