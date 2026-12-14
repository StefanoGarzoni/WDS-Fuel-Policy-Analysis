# A05.4 - Charging infrastructure and BEV adoption (P0)

Status: RUN_PASS (main 2020Q1-2025Q4; 2026 provisional sensitivity)

    python scripts/run_a054.py

Input: `colleague-common/outputs/mobility_country_quarterly.parquet` (EAFO AFIR quarter-end stock + Ember flows summed over 3 months). Outputs: `outputs/{charging_quarterly,charging_ev_panel,charging_country_comparison,coefficients}.csv`, `chart_data/`, `figures/`, `qa.json`, `run_manifest.json`.
2026 sensitivity: `python extensions/2026/scripts/run_a054_2026.py` (see `extensions/2026/RESULTS.md`).

Shared inputs (linked, not copied): `../../colleague-common/queries/eafo_quarterly_points.sql`; `../../colleague-common/scripts/build_mobility_quarterly.py`; `../../colleague-common/outputs/` (panels, QA).
