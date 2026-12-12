# A06.3 — Method

- **Question:** Benchmark prezzi.
- **Data:** Pannelli A00–A03.
- **Method:** Baseline lineare/regularizzata e alberi, split cronologici; spiegazione non forecasting.
- **QA / limits:** Record actual grain, units, sample, exclusions, diagnostics and uncertainty; respect Analytical scope. No causal claim without identification.
- **Phase 2:** ST038, ST040 (protocollo). [Synthesis](../../../../02-literature-review/SYNTHESIS.md).
- **Deliverables:** CSV/Parquet, reproducible code, QA, manifest, figures and their source CSV.

Record deviations in local RESULTS or run manifest; update method before accepting results.

## Implemented P3-S04

Ten series: IT monthly MASE petrol/diesel and four countries × two weekly Oil Bulletin fuels. Target pre-tax price log change, not price level. Common complete cases within series; 2019–2024 training, expanding annual validation 2022/23/24 with strictly earlier training; untouched holdout 2025–Oct/16 Nov 2026. Baselines zero/persistence, OLS, ridge, random forest, gradient boosting; fixed small grid, choose configuration and overall/learned winner by equal-year validation MAE only. Inputs USD Brent and EUR-per-USD FX log changes at lags 0–3 months/0–4 weeks (weekly oil already preceding completed week), price lag one; monthly prior sanctions/OPEC counts. Monthly oil same-period explanatory, not real-time prediction; source release vintages not point-in-time certified. Report MAE/RMSE in 100× log units, R², direction accuracy, bias, test predictions, validation and split provenance. No tuning on test. Small monthly samples limit trees.
