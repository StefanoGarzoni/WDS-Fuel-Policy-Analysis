# A02.4 — Method

- **Question:** Wholesale e margini.
- **Data:** Quotazioni, margini, supply Eurostat.
- **Method:** Serie omogenee per unità/grade; copertura e regressione incrementale.
- **QA / limits:** Record actual grain, units, sample, exclusions, diagnostics and uncertainty; respect Analytical scope. No causal claim without identification.
- **Phase 2:** ST021 (proxy), ST001. [Synthesis](../../../02-literature-review/SYNTHESIS.md).
- **Deliverables:** CSV/Parquet, reproducible code, QA, manifest, figures and their source CSV.

Record deviations in local RESULTS or run manifest; update method before accepting results.

## P3-S05 planned implementation

Native reported CIF MED and gross distribution margin EUR/L monthly groups (MIMIT and FIGISC), Jan 2019–Oct 2026. Preserve market/service/network/basis/source/report-family dimensions, conflicts become NULL; no inferred conversion or arbitrary vintage. Describe margins only, not profit or independent price predictor. Incremental same-sample OLS of MASE pre-tax log change on Brent EUR log change and lagged target, then add refined quotation log change, calendar HAC(3), n≥36 and rank gate. Report adjusted R², coefficients and coverage. No causal/forecast claim. Supply controls not in this targeted extension.
