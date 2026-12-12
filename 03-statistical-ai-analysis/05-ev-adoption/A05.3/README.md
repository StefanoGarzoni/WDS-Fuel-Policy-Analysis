Status: PARTIAL (not REVIEWED) - descriptive event study; booking opening dates added as external input (not in the DB); exhaustion dates for 2020 and 2022 still missing (not imputed)

# A05.3 - Ecobonus: timing and registrations (P0)

    python scripts/run_a053.py
    python extensions/2026/scripts/run_a053_2026.py

Inputs: `colleague-common/outputs/ecobonus_event_calendar.csv` (built by `colleague-common/scripts/build_common_outputs.py` from `wds.policy_events` / `v_incentive_terms`), `mobility_country_monthly.parquet`, `extracts/incentive_terms.parquet`, plus `inputs/external_booking_dates.csv` (booking opening/exhaustion dates from press and MIMIT, not in the DB; sources and access date in the file). Outputs: `outputs/{ecobonus_event_calendar,grant_scenarios,event_panel,event_estimates,event_windows}.csv`.

Shared inputs (linked, not copied): `../../colleague-common/queries/ember_registrations_monthly.sql`; `../../colleague-common/scripts/extract_policy_unrae_charging.py`; `../../colleague-common/scripts/build_common_outputs.py`; `../../colleague-common/outputs/` (panels, QA).
