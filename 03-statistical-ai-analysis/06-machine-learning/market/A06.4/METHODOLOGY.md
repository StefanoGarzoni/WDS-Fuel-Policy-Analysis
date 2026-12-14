# A06.4 — Method

- **Question:** Interpretabilità prezzi.
- **Data:** A06.3.
- **Method:** Permutation/ablation e SHAP se stabile; non causalità.
- **QA / limits:** Record actual grain, units, sample, exclusions, diagnostics and uncertainty; respect Analytical scope. No causal claim without identification.
- **Phase 2:** ST038, ST040 (estensione). [Synthesis](../../../../02-literature-review/SYNTHESIS.md).
- **Deliverables:** CSV/Parquet, reproducible code, QA, manifest, figures and their source CSV.

Record deviations in local RESULTS or run manifest; update method before accepting results.

## Implemented P3-S04

Best learned family by validation (even if naive baseline wins overall); explain held-out predictions, not causal effects. Exact interventional grouped Shapley by enumerating all 2^G coalitions (G=3 weekly or 4 monthly), empirical deterministic training background ≤32 rows. Verify local additivity and analytic linear fixture; preserve within-group feature rows but cross-group dependence broken. Refitted ablation drops one group with same hyperparameters/training/test; circular joint-group shifts on held-out row order measure permutation sensitivity (not formal inference). Save local and mean absolute/signed contributions, error differences and shifts. No additional SHAP package: exact finite-background group attribution via model evaluations, not individual-feature conditional SHAP. No feature interaction claims beyond grouped effects.
