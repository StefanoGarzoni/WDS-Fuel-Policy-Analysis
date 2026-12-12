# A06.2 RESULTS - ablation and interpretation ([A])

Status: RUN_PASS (not REVIEWED)

## 1. Question
Which feature families improve out-of-sample performance, and which relations look non-linear?

## 2. Data and coverage
Same datasets as A06.1 (BEV panel 336 rows; petrol and diesel 84 months). Fuel prices are Oil Bulletin series for all four countries; the policy group is Italy-only (missing for DE/FR/ES); charging missing before 2020.

## 3. Method
METHODOLOGY.md.

## 4. Results (`outputs/ablation.csv`, `feature_importance.csv`, `interpretation.csv`)
- [A] BEV share change: adding electricity cost, charging, Oil Bulletin fuel prices and policy to the lag/season/country group does not improve validation MAE (Ridge 2.041 -> 2.056; HGB 1.860 -> 1.993, i.e. +0.015 and +0.133 pp worse) and leaves test MAE unchanged (Ridge 1.331 -> 1.330; HGB 1.733 -> 1.735). Fuel-price group alone (A+B+C -> +D): validation +0.014 (Ridge) / +0.076 (HGB) worse, test +0.001 (Ridge) / +0.015 (HGB); dropping it from the full model improves validation (-0.014 / -0.082). Permutation importance: the lag/season/country group is the only one clearly positive (+0.13 pp Ridge, +0.67 pp HGB); fuel prices -0.012 (Ridge) and -0.020 (HGB, SD between folds 0.024), other groups within +/-0.02 pp. Earlier Italy-only MASE price features gave the same picture.
- [A] Petrol: prices do not help Ridge (validation 5.82 -> 6.33, +0.51 %-points worse); for HGB they improve validation (7.04 -> 6.42) but worsen test (7.81 -> 8.32): inconsistent, hence no robust gain. Importance of prices in HGB 0.65 with SD 0.93 between folds.
- [A] Diesel: prices improve HGB consistently on validation (6.81 -> 5.43) and test (9.07 -> 6.90, -2.17), while Ridge is unchanged (+0.03). Even so, the improved HGB (test MAE 6.90) stays above the seasonal-naive baseline (5.90), so the price signal is only a partial substitute for seasonality; it is the only feature-group gain that holds on both validation and test.
- Fiscal (excise) and the 2020 flag have zero importance in the validation folds (no variation in 2022-2023 for the flag; small variation for excise).
- Ridge standardized coefficients (BEV panel, alpha 1000): dy_{t-12} +0.20, dy_{t-1} -0.24, dy_{t-3} +0.09, share level lag 1 -0.12; charging stock +0.02 per SD, fuel-price terms within +/-0.02 (not supported by ablation). Partial dependence (HGB) for the BEV panel: share_l1 and dy_l1 (`interpretation.csv`, `A06.2_fig04`); these are descriptive.
- SHAP (selected HGB, mean |SHAP| on the 2024-2025 test rows, summed over the features of each group, same units as the target; `outputs/shap_importance.csv`): BEV panel lags/season/country 2.44 pp, fuel prices 0.64, charging 0.55, electricity cost 0.25, policy 0.00; petrol lags/season 10.1 %-points, prices 5.0, excise 0.06, COVID flag 0.01; diesel lags/season 15.2, prices 4.1, excise 0.01, COVID flag 0.00. The own-dynamics group dominates everywhere, as in permutation importance; it is a descriptive summary on 24-96 rows, not a test.
- Diesel caveat: the HGB price gain is consistent in the ablation, but its permutation importance on validation is very uncertain (0.31, SD between folds 1.04), so it should not be over-read.
- Overall: no robust advantage of exogenous economic feature groups over lags and seasonality, except possibly diesel price changes in a tree model; reported as is.

## 5. Economic meaning
Short-run changes in BEV share are mostly explained by their own dynamics and seasonality; monthly electricity cost, charging stock, fuel prices and statutory amounts add no stable out-of-sample information in this sample.

## 6. Robustness and limits
Two validation folds; permutation importance with correlated, mostly missing features; HGB ablation differences are within the noise of small training sets (47-59 rows for demand); test numbers are descriptive and not used to choose anything; SHAP (permutation explainer) is computed on few test rows (24 per demand series, 96 for the BEV panel) and is descriptive only; its ranking was not compared formally with permutation importance.

## 7. Literature
No ML benchmark in the study records; see A06.1.

## 8. Links
`outputs/*.csv`, `figures/A06.2_fig01..04`, `scripts/run_a062.py`, `outputs/run_manifest.json`.
