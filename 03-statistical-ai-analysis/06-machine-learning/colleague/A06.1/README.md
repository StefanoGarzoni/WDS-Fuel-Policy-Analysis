Status: RUN_PASS (not REVIEWED) - interpretive ML [A]; re-run with Oil Bulletin price features for all four countries

# A06.1 - Linear vs non-linear benchmark (P0)

    python scripts/run_a061.py                              # main (2019-2025), frozen test 2024-2025 scored once
    python extensions/2026/scripts/run_a061_2026.py         # separate 2026 evaluation of the frozen models

Inputs: Parquet panels in `colleague-common/outputs/` (no DB). Outputs: `outputs/{model_configs,split_manifest,metrics,predictions,fold_metrics,feature_groups}.csv`, `outputs/ml_features_*.parquet`, `chart_data/`, `figures/`, `qa.json`, `run_manifest.json`, `requirements-lock.txt`. Seed 42, 6 threads, 11 configurations per dataset.

Shared inputs (linked, not copied): `../../../colleague-common/queries/demand_it_consumption.sql`; `../../../colleague-common/queries/ember_registrations_monthly.sql`; `../../../colleague-common/queries/oil_bulletin_weekly.sql`; `../../../colleague-common/scripts/build_mobility_monthly.py`; `../../../colleague-common/scripts/build_oil_bulletin_panels.py`; `../../../colleague-common/outputs/` (panels, QA).
