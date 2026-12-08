# M4 — Git tree inventory checkpoint

Status: path census PASS, byte and release binding audit pending. All five category trees nontruncated, 43 dataset folders present. This is not a proof of raw or structured availability: external release assets, shared inputs, LFS pointers, evidence vs actual data and rights-limited originals must be separately dispositioned.

| Dataset | Raw-path candidates | Structured-path candidates | Manifest candidates | Loader candidates |
| --- | ---: | ---: | ---: | ---: |
| mase-monthly-prices | 1 | 2 | 0 | 3 |
| mase-weekly-prices | 1 | 2 | 0 | 2 |
| mimit-station-prices | 1 | 1 | 3 | 1 |
| mimit-daily-prices | 3 | 2 | 0 | 1 |
| mimit-station-registry | 0 | 0 | 0 | 1 |
| eu-oil-bulletin | 1 | 2 | 0 | 2 |
| brent-crude | 1 | 1 | 0 | 2 |
| ecb-fx | 1 | 1 | 0 | 2 |
| refined-wholesale | 0 | 2 | 1 | 1 |
| retail-margins | 0 | 2 | 0 | 0 |
| refinery-capacity | 5 | 1 | 1 | 3 |
| oil-imports-stocks | 2 | 4 | 0 | 2 |
| opec-production | 1 | 2 | 0 | 2 |
| ev-incentives | 167 | 12 | 7 | 2 |
| ecobonus-bookings | 13 | 2 | 2 | 2 |
| environmental-regulations | 132 | 9 | 3 | 2 |
| local-emission-zones | 54 | 5 | 3 | 2 |
| ev-tax-benefits | 79 | 5 | 3 | 2 |
| eu-co2-standards | 88 | 7 | 7 | 2 |
| afir-charging-mandates | 276 | 10 | 7 | 2 |
| charging-grants | 140 | 13 | 5 | 2 |
| ev-registrations | 3 | 2 | 1 | 2 |
| italy-registrations | 3 | 2 | 17 | 16 |
| aci-fleet | 2 | 3 | 3 | 2 |
| charging-infrastructure | 4 | 2 | 5 | 3 |
| motus-e-charging | 1 | 6 | 4 | 1 |
| eurostat-charging | 6 | 1 | 6 | 2 |
| electricity-prices | 1 | 1 | 2 | 3 |
| public-charging-costs | 2 | 3 | 2 | 1 |
| global-ev-trends | 4 | 2 | 7 | 2 |
| vehicle-affordability | 1 | 4 | 6 | 2 |
| fuel-consumption | 0 | 0 | 2 | 2 |
| economic-controls | 0 | 0 | 1 | 0 |
| regional-income | 0 | 0 | 0 | 0 |
| inflation-hicp | 0 | 0 | 0 | 0 |
| traffic-activity | 0 | 0 | 0 | 0 |
| tourism-seasonality | 0 | 0 | 0 | 0 |
| oil-stock-import-controls | 0 | 0 | 0 | 0 |
| policy-timeline | 2436 | 9 | 13 | 1 |
| official-press | 4 | 15 | 5 | 1 |
| opec-decisions | 3 | 16 | 3 | 1 |
| eu-sanctions | 1550 | 12 | 12 | 1 |

[Exact path/blob/size census](M4_TREE_ASSET_CENSUS_20261208.json). A zero candidate count is a routing/retrieval review signal, not automatically a missing dataset. Category 4 uses shared release assets; OPEC local-only exception and MIMIT large asset routes require explicit verification. No new SQL or data mutation. Do not equate this checkpoint with M4 PASS.
