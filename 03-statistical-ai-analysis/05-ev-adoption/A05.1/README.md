Status: RUN_PASS (not REVIEWED) - descriptive [D]

# A05.1 - BEV and PHEV evolution, Italy vs DE/FR/ES (P0)

    python scripts/run_a051.py                          # main 2019-2025
    python extensions/2026/scripts/run_a051_2026.py     # Jan-Oct 2026 extension

Inputs: `colleague-common/outputs/mobility_country_monthly.parquet` (Ember main vintage 901e40e7...), `colleague-common/outputs/extracts/unrae_monthly_ev_counts.parquet`. Outputs: `outputs/{registrations_monthly,registrations_annual,country_gap,source_reconciliation}.csv`, `reconciliation_summary.json`, `chart_data/`, `figures/`, `qa.json`, `run_manifest.json`.

Shared inputs (linked, not copied): `../../colleague-common/queries/ember_registrations_monthly.sql`; `../../colleague-common/queries/ember_ev_share_view.sql`; `../../colleague-common/scripts/build_mobility_monthly.py`; `../../colleague-common/scripts/extract_policy_unrae_charging.py`; `../../colleague-common/outputs/` (panels, QA).
