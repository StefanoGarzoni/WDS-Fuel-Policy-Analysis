# S06 Normalization — ev-incentives (2026-12-01)

`python normalize_ev_incentives.py` verifies the raw hashes, then writes four CSVs and `load_ev_incentives_sqlserver.sql`. A test compares the events, terms, funding and loader files byte for byte with a rebuild.

- Amounts are plain EUR numbers; dates ISO 8601; unpublished or unverified values are empty (SQL NULL).
- `announced_date` is empty for all acts. `enacted_date` is filled only for the two budget laws and the DPCMs of April 2022, August 2022 and May 2024. `effective_date` is filled only where another official document states it.
- The April 2022 DPCM and the 2022-2023 acts have no proven `effective_date`; 2022 terms have empty `valid_from`, so use `public_known_date` and `applies_to` with that limit.
- 2022 terms carry `superseded_on = 2024-05-25`: the 2024 decree re-sets incentives for purchases from its entry into force.
- No source value was corrected; `corrections.json` is empty. Raw files were not modified.
- The earlier CSV of six acts plus the notices page is replaced by 28 legal events.
- Amending acts add dated rows; earlier wordings keep their stated `valid_to` and get `superseded_on`.
- Quality flags mark by-reference values, unconfirmed periods, a date conflict, an EU authorisation condition and ambiguous wording.
- The c. 652 price cap exists only by reference to c. 1031: `price_cap_eur` stays empty and the reference is in `vehicle_condition`.
- 2021 `additional` amounts add to the 2019 law; do not read them as totals.
