# A02.3 — Method

- **Question:** Asimmetria.
- **Data:** MASE, Brent, ECB.
- **Method:** Shock positivi/negativi, coefficienti cumulati e Wald; frequenze e periodo.
- **QA / limits:** Record actual grain, units, sample, exclusions, diagnostics and uncertainty; respect Analytical scope. No causal claim without identification.
- **Phase 2:** ST004, ST032, ST001, ST033. [Synthesis](../../../02-literature-review/SYNTHESIS.md).
- **Deliverables:** CSV/Parquet, reproducible code, QA, manifest, figures and their source CSV.

Record deviations in local RESULTS or run manifest; update method before accepting results.

## Implemented baseline P3-S02

Split EUR Brent log changes into positive and signed-negative components, fit common distributed-lag OLS HAC. Test equality of impact and cumulative slopes by linear contrasts, report estimate/CI/p-value. Negative slope uses negative shock, not absolute decrease. Finite response, not NARDL long-run elasticity. Historical sensitivity and cross-country comparators; conditional association.

2026 extension: Same-sample asymmetric DL/ADL(1), signed negative shocks and equality contrasts. See separate extension folder; no full-year or automatic causal/long-run claim.
