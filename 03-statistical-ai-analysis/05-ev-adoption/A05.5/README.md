Status: RUN_PASS (not REVIEWED) - scenarios [D], not TCO

# A05.5 - Energy cost per 100 km (P0, light)

    python scripts/run_a055.py
    python extensions/2026/scripts/run_a055_2026.py

Outputs: `outputs/{cost_scenarios,break_even,scenario_assumptions,sensitivity_grid,public_charging_monthly}.csv`, `chart_data/`, `figures/`, `qa.json`, `run_manifest.json`. Energy cost only, NOT total cost of ownership.

Shared inputs (linked, not copied): `../../colleague-common/queries/household_electricity_semester.sql`; `../../colleague-common/queries/mase_prices_monthly.sql`; `../../colleague-common/scripts/build_mobility_quarterly.py`; `../../colleague-common/outputs/` (panels, QA).
