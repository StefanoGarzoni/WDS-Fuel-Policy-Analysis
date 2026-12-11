# A08.4 — Methodology

Italy 2022/2026 cut dates from accepted S03 registry. Strictly following Monday; donor DE/FR/ES all, pair and single donor sensitivities; convex nonnegative weights sum one and pre-fit offset. Train weeks −52…−13, validate −12…−3, skip −2/−1, report post 0…3. Fit gross price, same weights for net and tax with component offsets, verify gross=net+tax residual. Use pre-period anchor shifted −26 weeks as descriptive placebo. Retain all comparisons and selected donor transition flags, no donor certified untreated; no causal pass-through or inference from placebo. Source Oil Bulletin, no Spanish subsidy adjustment.

Inputs: accepted S01/S03 and pinned colleague panels (where applicable); A08.3 targeted read-only SQL. Baseline evidence unchanged.
