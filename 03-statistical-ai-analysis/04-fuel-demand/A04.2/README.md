Status: RUN_PASS (not REVIEWED) - associative [A]; result not distinguishable from zero

# A04.2 - Price elasticity of fuel demand (P0)

    python scripts/run_a042.py                              # main 2019-2025 (from colleague-common/outputs/demand_it_monthly.parquet)
    python extensions/2026/scripts/run_a042_2026.py         # extension to 2026-10 (preliminary consumption)

Outputs in `outputs/`: `elasticities.csv` (tidy estimates), `model_specs.csv`, `diagnostics.csv`, `unit_root_tests.csv`, `robustness.csv`, `dynamic_response.csv`, `literature_benchmarks.csv`, `chart_data/`, `qa.json`, `run_manifest.json`; figures in `figures/`.

Shared inputs (linked, not copied): `../../colleague-common/queries/demand_it_consumption.sql`; `../../colleague-common/queries/mase_prices_monthly.sql`; `../../colleague-common/queries/mimit_prices_monthly.sql`; `../../colleague-common/scripts/build_demand_panel.py`; `../../colleague-common/outputs/` (panels, QA).
