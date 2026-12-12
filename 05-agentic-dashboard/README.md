# Phase 5 — Interactive research website

[Italian website](https://stefanogarzoni.altervista.org/WDS/index.html) · [English website](https://stefanogarzoni.altervista.org/WDS/en.html) · [Source files](site/)

The static site presents eight chapters in two languages. Start with the project overview or choose a question in [Explore the data](site/explore.html). The charts run in the browser using local data. Conversational agents, live SQL queries and model inference are outside this release.

| Feature | Evidence |
| --- | --- |
| 84 monthly prices per fuel and service mode | [Market series](../03-statistical-ai-analysis/01-market-eda/A01.1/outputs/chart_data/A01_1_01.csv) |
| Database size, aggregation and trade-offs | [Analytical schema](../02.5-database-engineering/analytical/ER.md) |
| Battery electric and plug-in hybrid shares | [Annual registration data](../03-statistical-ai-analysis/05-ev-adoption/A05.1/outputs/chart_data/A05.1_fig03_annual_shares.csv) |
| Weekly forecasts by model and fuel | [Market-input experiment](../04.5-foundation-model-forecasting/03-multivariate-ablation/) |
| Twelve matched comparisons | [Validation-selected models](../04.5-foundation-model-forecasting/04-comparative-synthesis/RESULTS.md) |

## Run locally

Open [index.html](site/index.html) or [en.html](site/en.html) in a browser. Alternatively, run `python -m http.server 8000 --directory 05-agentic-dashboard/site` from the repository root. No database or package installation is required.

For static hosting, copy the contents of [site](site/) to `/WDS/`, keeping the relative paths. Update the cache version when shared files change. Evidence links require repository access.
