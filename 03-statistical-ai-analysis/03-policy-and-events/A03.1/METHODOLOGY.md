# A03.1 — Method

- **Question:** Accise e pass-through.
- **Data:** MIMIT daily, MASE, Oil Bulletin, policy timeline.
- **Method:** 2022, ripristino 2023; 2026 estensione; finestre e controfattuale.
- **QA / limits:** Record actual grain, units, sample, exclusions, diagnostics and uncertainty; respect Analytical scope. No causal claim without identification.
- **Phase 2:** ST023, ST005, ST042. [Synthesis](../../../02-literature-review/SYNTHESIS.md).
- **Deliverables:** CSV/Parquet, reproducible code, QA, manifest, figures and their source CSV.

Record deviations in local RESULTS or run manifest; update method before accepting results.

## Implemented P3-S03 baseline

MIMIT national self-service daily: 2022-03-22 and 2026-03-19 cut dates checked against the exact legal ledger rows, 2023-01-01 restoration boundary from Phase 2 design (not independently reconstructed legal rate). Baseline days −15…−2; post days 0–2, 0–6, 7–13, 14–27; equal observed-day means of observation-weighted daily prices; coverage gates ≥12 pre days and ≥80% post days. Reference tax magnitudes −0.305 and −0.244 EUR/L incl. VAT from ST023/ST005. Ratios are raw responses, not identified pass-through. MASE monthly components separate, month-boundary context. No daily foreign controls.

## P3-S05 planned implementation

Separate policy robustness extension: 3 pre-windows (−28/−15/−8 through −2), four post-windows, equal-day mean/median, 80% coverage. Preserve original outcomes; alternative baselines not causal.
