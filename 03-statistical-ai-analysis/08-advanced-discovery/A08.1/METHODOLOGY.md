# A08.1 — Methodology

Join verified colleague demand/registration panels to independently extracted MASE prices and Brent/FX; 94 monthly levels, 82 year-on-year transformed rows. Demand preliminary 2026 kept labelled. Core 2020–2025 fit only, standardization, PCA two dimensions for display, K-means in full feature space, k=2–5 by core silhouette with minimum six months per cluster, fixed seed; Isolation Forest 300 trees, 10% core threshold, 2026 projection. Remove 2020 and compare adjusted Rand on shared observations; save native centroids, scores, loadings and feature z-scores (context, not attribution). Descriptive exploratory clusters, not latent causal states.

Inputs: accepted S01/S03 and pinned colleague panels (where applicable); A08.3 targeted read-only SQL. Baseline evidence unchanged.

Sensitivity also balances five feature blocks (market, retail, tax, demand, mobility) by inverse square root of block size, refits at the selected k and reports adjusted Rand against the unweighted partition. Correlated variables may still dominate; neither partition is ground truth.
