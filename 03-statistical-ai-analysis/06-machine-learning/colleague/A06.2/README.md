Status: RUN_PASS (not REVIEWED) - ablation, permutation importance, Ridge coefficients, partial dependence and SHAP (selected HGB, descriptive on test rows) run with Oil Bulletin price features; no 2026 extension

# A06.2 - Ablation and interpretation (P0 minimum)

    python scripts/run_a062.py     # needs A06.1/outputs/model_configs.csv (selected configurations)

Outputs: `outputs/{ablation,feature_importance,interpretation}.csv`, `chart_data/`, `figures/`, `qa.json`, `run_manifest.json`. SHAP: `outputs/shap_importance.csv` (PermutationExplainer, shap 0.51.0, selected HGB; mean |SHAP| per feature on the 2024-2025 test rows, 100 training rows as background; descriptive, not causal). 2026: no separate A06.2 extension (the 2026 evaluation of the frozen models is in A06.1/extensions/2026; no interpretation step is re-run on 2026).

Shared inputs (linked, not copied): `../../../colleague-common/scripts/build_oil_bulletin_panels.py`; `../../../colleague-common/outputs/` (panels, QA).
