Status: PARTIAL (not REVIEWED) - descriptive event study; Ecobonus opening/exhaustion dates missing in the DB (left missing, not imputed)

# A05.3 - Ecobonus: timing and registrations (P0)

    python scripts/run_a053.py
    python extensions/2026/scripts/run_a053_2026.py

Inputs: `colleague-common/outputs/ecobonus_event_calendar.csv` (built by `colleague-common/scripts/build_common_outputs.py` from `wds.policy_events` / `v_incentive_terms`), `mobility_country_monthly.parquet`, `extracts/incentive_terms.parquet`. Outputs: `outputs/{ecobonus_event_calendar,grant_scenarios,event_panel,event_estimates,event_windows}.csv`.

Shared inputs (linked, not copied): `../../colleague-common/queries/ember_registrations_monthly.sql`; `../../colleague-common/scripts/extract_policy_unrae_charging.py`; `../../colleague-common/scripts/build_common_outputs.py`; `../../colleague-common/outputs/` (panels, QA).
