# Discrepancy register — charging-infrastructure

**S02 discovery; no data-level QA yet.**

| ID | Known risk / evidence | Decision |
| --- | --- | --- |
| EAFO-001 | Legacy estimated point counts through 2019 versus AFIR series from 2020 | Preserve methodology; do not splice without a documented bridge. |
| EAFO-002 | Point, connector, station and pool are different units; AC/DC power classes differ | Retain source units and exact bounds; do not infer power totals from nominal classes. |
| EAFO-003 | Historical graphs, current comparisons, EU aggregates and overlapping breakdowns may repeat observations | Preserve chart/vintage identity; resolve duplicates only after source reconciliation. |
| EAFO-004 | HDV subset has location eligibility criterion (at least one point with theoretical output >=350 kW), shared LDV/HDV categories; historical HDV series not initially envisaged | Separate scope; no additive or historical assumption. |
| EAFO-005 | Reference dates vary by page, country and dataset; webpage update label is not an observation period | Capture exact titles, reference text, source retrieval timestamp and revision; no automatic latest-month assumption. |
| EAFO-006 | Eco-Movement and other third-party inputs; reuse rights unverified | Capture legal metadata and attribution; no blanket CC BY assertion for chart data. |
| EAFO-007 | Browser-rendered charts; reviewer DNS failure and alternate binary fetch failure | Owner capture helper; live parser and chart availability pending. |
| EAFO-008 | AFIR tracker mixes fleet and infrastructure reference periods and target values | Preserve actual/target and separate time basis. |

| EAFO-009 | First owner capture stopped before navigation: Playwright 1.65.2 AttributeError on builtin response callback | R1 normal Python callback with stable identity for registration/removal; original failure reproduced and synthetic event lifecycle tested with local Chromium/Playwright 1.57.0. Live owner rerun pending; no original capture claimed. |

[Infrastructure](https://alternative-fuels-observatory.ec.europa.eu/transport-mode/road/italy/infrastructure) · [FAQ](https://alternative-fuels-observatory.ec.europa.eu/general-information/frequently-asked-questions) · [HDV announcement](https://alternative-fuels-observatory.ec.europa.eu/general-information/news/new-public-hdv-recharging-infrastructure-data-now-live-eafo).
