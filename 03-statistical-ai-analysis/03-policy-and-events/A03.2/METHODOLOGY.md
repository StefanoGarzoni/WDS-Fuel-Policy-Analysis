# A03.2 — Method

- **Question:** Politiche europee.
- **Data:** Oil Bulletin, fonti fiscali.
- **Method:** Design comune settimanale e pretrend; sussidi distinti da tagli accise.
- **QA / limits:** Record actual grain, units, sample, exclusions, diagnostics and uncertainty; respect Analytical scope. No causal claim without identification.
- **Phase 2:** ST020, ST042, ST005. [Synthesis](../../../02-literature-review/SYNTHESIS.md).
- **Deliverables:** CSV/Parquet, reproducible code, QA, manifest, figures and their source CSV.

Record deviations in local RESULTS or run manifest; update method before accepting results.

## Implemented P3-S03 baseline

Oil Bulletin published gross/net weekly prices, IT/FR/ES/DE. Event dates from ST023/ST020/ST042/ST005 and restoration boundary; strictly next Monday as first post observation; baseline relative weeks −9…−2; post 0…3. Match exact weeks by country/product and retain missingness. Pairwise gap changes, pretrend slope and overlapping selected control transitions. No claim controls are untreated; no causal DiD or synthetic-control result. Spain subsidy pricing basis not certified, no mechanical 20c subtraction or pass-through ratio; German Euro95 grade not assumed E5. Italy gross reference ratios are descriptive. A03 baseline precedes any stronger identification.

## P3-S05 planned implementation

Separate robustness: compare two pre-windows on identical complete gross/net paired weeks. Tax gap derived as gross minus net. Raw gap change and residual relative to linear pretrend extrapolation; verify accounting identity. Keep overlap flags. Not causal DiD or synthetic control.
