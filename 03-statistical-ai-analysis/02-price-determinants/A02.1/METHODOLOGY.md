# A02.1 — Method

- **Question:** Correlazioni e ritardi.
- **Data:** MASE, Brent, ECB, Oil Bulletin.
- **Method:** Differenze/log-differenze, lag calendario; correlazione non causale.
- **QA / limits:** Record actual grain, units, sample, exclusions, diagnostics and uncertainty; respect Analytical scope. No causal claim without identification.
- **Phase 2:** ST001, ST033, ST004, ST038. [Synthesis](../../../02-literature-review/SYNTHESIS.md).
- **Deliverables:** CSV/Parquet, reproducible code, QA, manifest, figures and their source CSV.

Record deviations in local RESULTS or run manifest; update method before accepting results.

## Implemented baseline P3-S02

Pre-tax MASE monthly Italy and Oil Bulletin weekly IT/DE/FR/ES. Paired Brent/ECB daily observations aggregated by calendar month or preceding completed week; minimum 10 monthly or 2 weekly paired quote days. Log first differences on full calendar, no imputation. Pearson correlations at lags 0–6 months/0–8 weeks, core 2019–2025 and historical 2005–2018; report pairwise n. Not causal.

2026 extension: Core vs extended calendar log-change correlations; pair counts and last pair date. See separate extension folder; no full-year or automatic causal/long-run claim.
