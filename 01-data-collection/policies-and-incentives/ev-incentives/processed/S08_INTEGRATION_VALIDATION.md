# S08 Integration Validation — ev-incentives (2026-12-01)

`./run_sql_validation.sh`, SQL Server 2025 (17.0.5065.9) in a disposable container; output in [S07_S08_SQL_RUN.log](S07_S08_SQL_RUN.log). This replaces the 29 November result, which could not run a cross-dataset join.

## Same-source checks (19, all pass)
Row counts, view grain, snapshot lineage, no replaced wording applying after its replacement, no 2022 term active before its publication, no overlap between replaced and replacing decrees (cumulative 2019 and 2021 laws may coexist), and no information visible before publication through `wds.incentive_terms_known_at(date)`.

## Cross-dataset check (4, all pass)
Italian monthly battery-electric registrations (read-only export of the S09 Ember dataset, loaded only into a temporary table) joined to M1 0-20 g/km terms known at each month start: 94 months and 497,994 registrations preserved, one row per month.

| Years | Months with applicable M1 0-20 terms |
| --- | --- |
| 2019 | 10 of 12 (from March) |
| 2020-2021 | 24 of 24, dated wordings applied (check flags; EVI-013 to EVI-015) |
| 2022 | 7 of 12 (from June: the April decree was published on 16 May) |
| 2023-2024 | 24 of 24 |
| 2025-2026 | 0 of 22: no M1 term in the acquired decrees (EVI-010) |

A covered month means at least one term exists, not that the set of grants is complete (EVI-005).

A month without terms is NULL: it does not mean there was no incentive.

## Limits
- Terms are selected at the first day of the month, so a change within a month appears the next month.
- Ember has no first-release timestamps: only the policy side is protected against leakage.
- `ecobonus-bookings` has no row-level facts, so utilization joins are untested.
- This validates joins, not any effect of incentives on registrations.
