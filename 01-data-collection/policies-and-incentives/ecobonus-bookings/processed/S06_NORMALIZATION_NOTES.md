# S06 Normalization — ecobonus-bookings (2026-12-01)

Output: [ecobonus_bookings_observations.csv](ecobonus_bookings_observations.csv), 79 rows (74 vehicles, 5 retrofit), built by `python normalize_ecobonus_bookings.py`.

- Counts are the printed integers (Italian thousands separator removed). Unit `vehicles`. No value is derived, estimated or imputed.
- Status labels are mapped to `all`, `active`, `completed`; entity and region labels keep the source wording. The regional column `Totale` is `all`.
- Percentages are kept only where printed.
- Rows overlap across dimensions: never sum across `dimension` or `geography_level`.
- No correction was applied: [corrections.json](../corrections.json) is empty.
