Status: RUN_PASS (not REVIEWED) - descriptive [D]; 2026 extension uses preliminary demand data

# A04.1 - Fuel consumption evolution and seasonality (P0)

Reproduce (no DB needed, reads `colleague-common/outputs/demand_it_monthly.parquet`):

    python scripts/run_a041.py                                  # main 2019-2025
    python extensions/2026/scripts/run_a041_2026.py             # 2026 extension (Jan-Oct, preliminary)

Outputs: `outputs/{monthly_trends,annual_totals,seasonality,lag_correlations}.csv`, `outputs/chart_data/`, `figures/`, `qa.json`, `run_manifest.json`. See `RESULTS.md`, `METHODOLOGY.md`.

Shared inputs (linked, not copied): `../../colleague-common/queries/demand_it_consumption.sql`; `../../colleague-common/queries/mase_prices_monthly.sql`; `../../colleague-common/scripts/build_demand_panel.py`; `../../colleague-common/outputs/` (panels, QA).
