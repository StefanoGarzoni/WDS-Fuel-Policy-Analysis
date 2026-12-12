# A05.2 - Fuel prices and EV adoption (P0)

Status: RUN_PASS (not REVIEWED) - Italy baseline and 4-country comparative panel (Italy, Germany, France, Spain) with EU Oil Bulletin prices; 2026 extension RUN_PASS.

    python scripts/run_a052.py
    python extensions/2026/scripts/run_a052_2026.py

Inputs: `colleague-common/outputs/{mobility_country_monthly,demand_it_monthly}.parquet` (Oil Bulletin columns `ob_*`, built by `colleague-common/scripts/build_oil_bulletin_panels.py` from `colleague-common/queries/oil_bulletin_weekly.sql`; shares from `colleague-common/queries/ember_registrations_monthly.sql`; MASE/MIMIT sensitivities from `mase_prices_monthly.sql`, `mimit_prices_monthly.sql`).
Outputs: `outputs/{price_ev_panel,lag_correlations,coefficients,model_diagnostics,panel_identifying_variation,robustness}.csv`, `chart_data/`, `figures/`, `qa.json`, `run_manifest.json`.
