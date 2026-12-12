# A03.3 — Method

- **Question:** Sanzioni e OPEC.
- **Data:** Policy events, OPEC, Brent, MIMIT.
- **Method:** Finestre non sovrapposte, disponibilità e confondenti; associazioni.
- **QA / limits:** Record actual grain, units, sample, exclusions, diagnostics and uncertainty; respect Analytical scope. No causal claim without identification.
- **Phase 2:** ST004, ST038 (contesto). [Synthesis](../../../02-literature-review/SYNTHESIS.md).
- **Deliverables:** CSV/Parquet, reproducible code, QA, manifest, figures and their source CSV.

Record deviations in local RESULTS or run manifest; update method before accepting results.

## Implemented P3-S03 baseline

Monthly MASE pre-tax price and Brent EUR log changes, 2019–Oct 2026. Sanctions: adjacent cumulative certified energy-act count differences at month start (previous month), same-month count from next observation only; no imputed missing months. OPEC: first-publication increase/decrease counts, same/prior month. OLS with one target lag, current Brent change for fuel targets, calendar-slot HAC(3); rank/sample gate, common Brent model deduplicated. Same-month explanatory only; no causal claim, no event-level nonoverlap or effect asserted. Base view excludes some by-reference provisions; daily OPEC release windows need targeted certified event extract later.

## P3-S05 planned implementation

Separate OPEC windows: certified first-publication decision rows, availability next day; group by first observed Brent USD quote on/after availability, direction mixed if both signs; +/-5 quote sessions, reject overlap with other certified first-decision anchors within ten sessions, preserve all flags. Log returns relative to quote −1; descriptive not abnormal returns, market surprises or causal effects. No OPEC full text, attribution retained.
