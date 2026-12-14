# A06.2 2026 extension - interpretability and stability

Status: RUN_PASS

Frozen A06.1 models (fitted up to 2023; no tuning or selection on test or 2026), evaluated on 2026 (BEV panel n=40 country-months; petrol and diesel n=9 months each) with group permutation importance, drop-one ablation and SHAP (HistGB).

## Findings
1. **Own lags, season and country carry the predictions.** That group ranks first for BEV share and diesel in every period, and for petrol with Ridge. The exception is petrol HistGB, where prices rank first on validation and in 2026.
2. **What the models use is stable; what helps is less so.** The HistGB feature ranking by mean |SHAP| is almost unchanged from 2024-2025 to 2026 (Spearman 0.93 for BEV, 0.94 for petrol, 1.00 for diesel). Group permutation rankings agree less (0.0 to 1.0, on only four or five groups).
3. **Fuel prices add nothing to BEV-share prediction.** Removing them changes Ridge MAE by +0.009 points in 2026 and -0.001 in 2024-2025; HistGB improves without them in 2026 (-0.18).
4. **For diesel, price features hurt HistGB in 2026.** Dropping them lowers MAE by 1.58 (6.30 vs 7.88), while in 2024-2025 it raised it by 1.99: the learned price relation did not transfer to 2026.
5. **Excise, Covid and policy flags contribute nothing detectable** in either period.

## Limits
2026 has 9-10 months (demand preliminary, charging features missing and imputed in Ridge), so differences of a few hundredths of MAE are noise. Importance is shared among correlated features and describes the model, not causes.

Outputs: `outputs/{ablation_2026,feature_importance_2026,shap_importance_2026,stability}.csv`; figure [importance stability](figures/A06.2x26_fig01_importance_stability.png). Run: `python scripts/run_a062_2026.py`.
