# A04.3 2026 extension - RESULTS ([A], preliminary 2026 consumption)

Status: RUN_PASS (not REVIEWED)

1. Question: does adding Jan-Oct 2026 change the tax-vs-market picture?
2. Data: 2019-01..2026-10; N differenced = 89 (main recomputed: 81). 2026 consumption is preliminary. 2026 adds several excise changes (11 months with a change for petrol, 14 for diesel in the extended sample, against 6 in the main one), see `outputs/excise_change_months_extended.csv`.
3. Method: `METHODOLOGY.md`.
4. Results (`outputs/main_vs_extended.csv`, `coefficients_extended.csv`), cumulative lags 0-2, % per 1% of retail price from the component:

| Fuel | Spec | Market | Excise | Market - excise [95% CI] |
|---|---|---|---|---|
| Petrol | main 2019-2025 | +0.76 [-1.49, 3.00] | +1.15 [-0.99, 3.29] | -0.39 [-1.42, 0.64] |
| Petrol | extended | +0.71 [-1.51, 2.92] | +0.39 [-1.26, 2.04] | +0.32 [-0.85, 1.48] |
| Petrol | extended excl. 2020 | +0.05 [-0.41, 0.52] | -0.19 [-0.79, 0.41] | +0.24 [-0.09, 0.57] |
| Diesel | main 2019-2025 | +0.62 [-0.79, 2.03] | +1.10 [-1.04, 3.25] | -0.48 [-1.42, 0.46] |
| Diesel | extended | +0.63 [-0.80, 2.06] | +1.22 [-0.99, 3.43] | -0.59 [-1.60, 0.42] |
| Diesel | extended excl. 2020 | -0.09 [-0.57, 0.39] | -0.10 [-1.05, 0.86] | +0.01 [-0.57, 0.58] |

5. Interpretation: extra months and extra excise variation do not change the conclusion: no difference between components, none distinguishable from zero. Excluding 2020 again pulls all estimates to about zero. Limit: 2026 consumption is preliminary and the panel stays short; not causal.
