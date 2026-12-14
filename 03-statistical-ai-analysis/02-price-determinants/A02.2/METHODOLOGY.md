# A02.2 — Method

- **Question:** Regressioni e pass-through.
- **Data:** MASE, Brent, ECB.
- **Method:** DL/ARDL, HAC; ECM solo con diagnostica di cointegrazione.
- **QA / limits:** Record actual grain, units, sample, exclusions, diagnostics and uncertainty; respect Analytical scope. No causal claim without identification.
- **Phase 2:** ST001, ST033, ST032. [Synthesis](../../../02-literature-review/SYNTHESIS.md).
- **Deliverables:** CSV/Parquet, reproducible code, QA, manifest, figures and their source CSV.

Record deviations in local RESULTS or run manifest; update method before accepting results.

## Implemented baseline P3-S02

OLS distributed lags in log changes (0–3 months, 0–4 weeks), separate USD crude and EUR-per-USD shocks, alternative EUR crude alone. HAC with lag bandwidth matching model, finite sums and 95% CIs. Compare 2019–2025 with 2005–2018 and countries; record rank/sample/diagnostics. Residual Ljung–Box uses sample order; gaps retained in input calendar. No long-run ECM claim; cointegration/ARDL extension remains pending.

2026 extension: Same-sample DL/ADL(1), calendar HAC and row-order comparison; ADF/EG diagnostic only. See separate extension folder; no full-year or automatic causal/long-run claim.

Extension retains separate USD crude and EUR-per-USD shocks in addition to the EUR crude specification. Static/dynamic comparisons share complete cases within each specification; cross-specification sample counts are explicit.
