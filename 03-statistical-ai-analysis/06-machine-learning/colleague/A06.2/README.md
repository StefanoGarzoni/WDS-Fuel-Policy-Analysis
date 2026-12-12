# A06.2 - Ablation and interpretation (P0 minimum)

Status: RUN_PASS - ablation, permutation importance, Ridge coefficients, partial dependence and SHAP (selected HGB, descriptive on test rows) run with Oil Bulletin price features; 2026 extension included

    python scripts/run_a062.py     # needs A06.1/outputs/model_configs.csv (selected configurations)

Outputs: `outputs/{ablation,feature_importance,interpretation}.csv`, `chart_data/`, `figures/`, `qa.json`, `run_manifest.json`. SHAP: `outputs/shap_importance.csv` (PermutationExplainer, shap 0.51.0, selected HGB; mean |SHAP| per feature on the 2024-2025 test rows, 100 training rows as background; descriptive, not causal). 2026 interpretability and stability: `python extensions/2026/scripts/run_a062_2026.py` ([results](extensions/2026/RESULTS.md)).

Shared inputs (linked, not copied): `../../../colleague-common/scripts/build_oil_bulletin_panels.py`; `../../../colleague-common/outputs/` (panels, QA).
