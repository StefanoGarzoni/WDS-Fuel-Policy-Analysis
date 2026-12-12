# A05.4 - Charging infrastructure and BEV adoption (P0)

Status: RUN_PASS (not REVIEWED) for the main 2019-2025 analysis; 2026 extension BLOCKED (EAFO 2026 flagged partial/unverified)

    python scripts/run_a054.py

Input: `colleague-common/outputs/mobility_country_quarterly.parquet` (EAFO AFIR quarter-end stock + Ember flows summed over 3 months). Outputs: `outputs/{charging_quarterly,charging_ev_panel,charging_country_comparison,coefficients}.csv`, `chart_data/`, `figures/`, `qa.json`, `run_manifest.json`.
2026 extension: BLOCKED (see `extensions/2026/RESULTS.md`).

Shared inputs (linked, not copied): `../../colleague-common/queries/eafo_quarterly_points.sql`; `../../colleague-common/scripts/build_mobility_quarterly.py`; `../../colleague-common/outputs/` (panels, QA).
