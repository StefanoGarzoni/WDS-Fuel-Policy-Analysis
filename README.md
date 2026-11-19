# WDS Fuel Policy Analysis
**Fuel Prices, Energy Policies and Electric Vehicle Adoption — The Italian Case**

Web and Data Science (WDS) university project #54. We investigate which market factors and Italian/EU energy and mobility policies are associated with Italian petrol and diesel prices, and whether these variables improve future price forecasts.

## Research scope
- **Italy: 80%** of research, with a **20%** descriptive benchmark for France, Germany and Spain.
- **Core period:** 2019–2025 (complete years); longer price history for forecasting. Treat 2026 as incomplete.
- **Targets:** Italian retail petrol and automotive diesel prices in EUR/litre.
- **Granularity:** preserve original observations (daily/weekly/monthly/annual); derive analysis-ready country-month and country-week views.
- **Scientific caution:** policy announcements, enacted rules and observed market changes are different things. Correlations do not establish causal effects, especially for EV policies operating through demand.

## Six phases

| Phase | Folder | Outcome |
| --- | --- | --- |
| 01 — Data Collection & Integration | [01-data-collection](01-data-collection/README.md) | Versioned, validated, documented atomic data |
| 02 — Exploratory & Statistical Analysis | [02-exploratory-analysis](02-exploratory-analysis/README.md) | Human-led EDA, tests and interpretations |
| 03 — AI-Assisted Analysis & Benchmarking | [03-ai-assisted-analysis](03-ai-assisted-analysis/README.md) | ML/AI versus statistical baselines |
| 04 — Time-Series Forecasting | [04-time-series-forecasting](04-time-series-forecasting/README.md) | Petrol/diesel forecasts with chronological evaluation |
| 05 — Agentic Analytics Platform | [05-agentic-dashboard](05-agentic-dashboard/README.md) | Optional dashboard and two specialized agents |
| 06 — Research Report & Presentation | [06-reporting-and-presentation](06-reporting-and-presentation/README.md) | Final report, references, slides and reproducibility |

Phases 01–04 form the scientific core. Phase 05 is an optional extension, and documentation is maintained throughout, then finalized in Phase 06.

## Questions and hypotheses
- **H1 — Market:** Brent, refined fuels and exchange rates explain fuel-price variation and transmission delays.
- **H2 — Fiscal:** Italian excise/VAT decisions produce measurable changes in pump prices.
- **H3 — Mobility:** EV incentives and restrictions associate with changing registrations, fleet composition and fuel demand.
- **H4 — Infrastructure:** Charging availability modifies EV adoption, potentially affecting fuel consumption with long lags.
- **H5 — External events:** Sanctions, OPEC decisions and geopolitics may explain additional market variation.
- **H6 — Forecasting:** Market, fiscal and mobility features improve true out-of-sample prediction relative to price-history baselines.

## Data organization
[Phase 01 catalog — 45 documented dataset/source families](01-data-collection/README.md) divides **sources** into five categories: `fuel-market`, `policies-and-incentives`, `electric-mobility`, `socioeconomic-demand`, and `events-and-news`. Each source has its own folder and README. Create `raw/` and parsing scripts only when data actually exists: no empty folders or repeated copies for every country.

**Pipeline:** official source → immutable raw snapshot → parsed records → quality-controlled atomic tables → derived weekly/monthly analysis views → analysis and forecasting. Track source, terms, time period, publication date, retrieval date, unit, geography and transformation.

**Team:** one workstream manages fuel-market prices and oil drivers; the other manages taxes, fiscal and regulatory policies and incentives. Coordinate the overlapping excise variables without counting them twice. Work through independent branches and PRs.

**Existing assets reorganized:** The previously tracked fuel-price JSON, excise PDF and refinery workbook/extraction now live beside their dataset README files in Phase 01. The generic course notebook is preserved under `01-data-collection/resources/`. SQL Server loaders now use relative paths, environment variables, preview-by-default `--apply`, and avoid `DROP TABLE`. Raw data still need full provenance and QA before becoming canonical. If the password embedded in earlier commits was real, **rotate it**: deleting it from the current tree does not remove historical exposure.

See [CONTRIBUTING.md](CONTRIBUTING.md) for source and QA standards.
