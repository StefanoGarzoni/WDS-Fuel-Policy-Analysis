# A06.1 RESULTS - baseline vs Ridge vs HistGradientBoosting ([A], out-of-sample)

Status: RUN_PASS (not REVIEWED)

## 1. Question
Do non-linear models represent the relation between economic variables, consumption and BEV adoption better than simple baselines out of sample?

## 2. Data and coverage
BEV panel: 336 rows (236 train/validation rows, 96 test); demand: 84 months per fuel (59 train/validation, 24 test). Features from QA-passed panels; EAFO-dependent features missing before 2020; fuel prices are EU Oil Bulletin series for all four countries (with tax, monthly mean of weekly, lagged); only the policy group is Italy-only (NaN for DE/FR/ES).

## 3. Method
METHODOLOGY.md. Selected by validation: BEV Ridge alpha 1000, HGB depth 4, lr 0.05, 150 iterations, leaf 20; petrol Ridge alpha 100, HGB depth 3, lr 0.05, 150 it., leaf 20; diesel Ridge alpha 1000, HGB depth 3, lr 0.05, 150 it., leaf 10.

## 4. Results (frozen test 2024-2025, `outputs/metrics.csv`)
| target | naive MAE | seasonal naive MAE | Ridge MAE (skill) | HistGB MAE (skill) | Ridge R2 / HGB R2 |
|---|---|---|---|---|---|
| BEV share change, pp (n=96) | 1.491 | 2.164 | 1.330 (+0.11) | 1.735 (-0.16) | 0.20 / -0.15 |
| petrol consumption change, % (n=24) | 7.360 | 5.323 (+0.28) | 6.777 (+0.08) | 8.323 (-0.13) | 0.12 / -0.20 |
| diesel consumption change, % (n=24) | 7.950 | 5.899 (+0.26) | 7.914 (+0.00) | 6.900 (+0.13) | 0.02 / 0.13 |
- [A] BEV panel: Ridge improves MAE by 11% over the naive baseline (1.33 vs 1.49 pp, RMSE 2.01 vs 2.25); the gain is small and rests on mean-reversion and seasonality of the share (standardized coefficients: dy_{t-12} +0.20, dy_{t-1} -0.24; strong shrinkage, alpha 1000). HistGB is worse than naive (-16%). Re-run after adding Oil Bulletin price features for all four countries (previous Italy-only MASE features: Ridge 1.39, HistGB 1.81): the selection changed (validation only) and the conclusion is unchanged.
- [A] Uncertainty (`outputs/skill_intervals.csv`, block bootstrap over months): on the BEV panel Ridge lowers MAE against zero change by 0.16 pp [0.07, 0.27] on 2024-2025 and 0.08 [0.03, 0.14] in 2026, and against the seasonal naive by 0.84 [0.33, 1.44] on 2024-2025 but not in 2026. No model beats either baseline by a margin distinguishable from zero on petrol or diesel.
- [A] Demand: the seasonal-naive baseline beats every model for both fuels (petrol MAE 5.32 vs best model 6.78; diesel 5.90 vs 6.90). No model beats the seasonal naive; HistGB improves on zero change only for diesel (+13%) and degrades for petrol.
- Overfitting: HistGB train MAE vs test MAE: BEV 0.74 vs 1.74, petrol 9.40 vs 8.32 (not meaningful: pandemic in train), diesel 2.79 vs 6.90.
- Verdict: no robust gain from non-linear models; differences are small relative to month-to-month noise (test: 24 months per fuel).

## 5. Economic meaning
Month-to-month changes of BEV share and fuel consumption are dominated by noise, seasonality and shocks that the available lagged economic variables do not capture; non-linear flexibility does not help with so few observations.

## 6. Robustness and limits
Few observations (59 train rows per fuel); two validation folds; panel rows within a month are correlated (effective sample smaller); the policy group is Italy-only (NaN elsewhere); fuel prices are common-source but strongly common across countries; test period includes the 2024 Ecobonus change; observed-lag protocol is not a real-time forecast. Electricity and charging features are dated by reference period, not by publication date, a small look-ahead; both groups carry almost no importance (A06.2), so the comparison is unaffected. 2026: see extension.

## 7. Literature
No study record is an ML benchmark for this design (ST011 uses PCA and k-means descriptively on Italian regions; ST026/ST048/ST030 are econometric). A06 is our own interpretive benchmark, not a replication; the simple linear structure with seasonality it supports is consistent with the econometric specifications of A04/A05.

## 8. Links
`outputs/*.csv`, `figures/A06.1_fig01..04`, `scripts/`, `outputs/run_manifest.json`. 2026: `extensions/2026/RESULTS.md`.
