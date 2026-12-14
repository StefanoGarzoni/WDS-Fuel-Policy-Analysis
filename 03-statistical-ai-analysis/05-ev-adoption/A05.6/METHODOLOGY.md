# A05.6 - Method

**Question.** How does electric-car adoption differ across Italian regions, and how does it relate to income and public recharging?

## Data
| Variable | Source | Coverage |
|---|---|---|
| Passenger cars by region and fuel, end of year | ACI Autoritratto, sheet "AV per regione" (CC BY 4.0), from the Phase 1 ACI source-row archive | 2019-2025, registered owner; 2025 also by user |
| Disposable income per inhabitant (B6N) | Eurostat `nama_10r_2hhinc` via `wds.v_cat4_euro_numeric_native` | 2019-2024 |
| Public recharging points, all power classes | Eurostat `road_if_rchtot` via `wds.v_eurostat_regional_charging` | 2023-2025 |

The regional-by-fuel sheets are not loaded into the analytical database (`wds.vehicle_fleet` carries electric cars nationally only), so they are read from the frozen Phase 1 release asset, identified by SHA-256. Each year reconciles exactly to the sheet's national total.

## Definitions
- `bev_share_pct`: cars with fuel `ELETTRICITA` over all passenger cars. It is a stock share, not a share of new registrations. Plug-in hybrids are excluded (ACI classes them as hybrids).
- Bolzano and Trento are merged, because ACI publishes one region; their income is aggregated with the population implied by total and per-inhabitant income.
- Cars with no region are excluded from regional shares (size in `qa.json`).

## Estimation
Cross-sections of 20 regions: Pearson and Spearman correlations for each year; OLS of the share on log income and recharging points per 1,000 cars (HC3); OLS of the 2019-2025 change on log 2019 income; pooled shares for the ten higher-income and ten lower-income regions, ranked once by 2019 disposable income per person. Group shares divide total electric cars by total passenger cars. The time series uses owner region throughout. The 2025 user-region cross-section is a separate sensitivity check. F2 plots the restricted 18-region sample, while the website uses all 20 from income_gap.csv.

Every estimate is repeated without Trentino-Alto Adige and Aosta Valley, where the owner-region share is inflated by company and rental registrations; the 2025 owner/user comparison measures this.

## Limits
Ecological, descriptive associations; regional averages say nothing about individual households. Income is correlated with urbanisation, commuting, fleet composition, home charging and local incentives (ST044), none of which is controlled. Recharging points may follow demand, so their coefficient has no causal reading. The 2025 income is not yet published: 2024 is used.
