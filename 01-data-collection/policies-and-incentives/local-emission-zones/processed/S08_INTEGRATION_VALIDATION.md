# S07/S08 — SQL integration and validation (2026-12-01)

Command: `./run_sql_validation.sh` (Git Bash, Docker). Disposable SQL Server 2022 (16.0.4325.4, Developer, Linux) container, removed on exit; no persistent deployment. Full output: [run log](S07_S08_SQL_RUN.log). Result: **ALL CHECKS PASSED**.

## S07

| Check | Result |
| --- | --- |
| Migration 054 with only 001 present, then load | 67 / 23 / 560 rows inserted and reconciled |
| Schema and loaders applied twice | Second pass inserted 0 rows; all loaded columns reconciled in both directions |
| Altered stored hour; extra stored municipality | Loader rejected both with a reconciliation error |

The loader is insert-only and aborts on any difference. A new source vintage needs a reviewed loader change: reconciliation compares all rows of the source ID.

## S08 and S09 (25 checks, 0 failed)

The S09 rerun added three checks on the [certified filters](../CERTIFICATION.md).

- Same source: row counts by table and act, trusted constraints, 16 rules with unknown effective date, no announced date, replacement order, 7 Euro 5 schedule rows, disjoint zones, four invalid updates rejected by constraints (error 547). Snapshot lineage is enforced by the trusted foreign keys.
- Leakage: `wds.access_restrictions_known_at` returns no row before retrieval, including at dates after old acts were adopted. It is deliberately conservative because publication dates were not acquired, so it cannot support backtests before 2026-12-01.
- Cross-dataset: the 3 `ecobonus-bookings` rows for Lombardy join to one row per region without fan-out; a direct join to rules multiplies them by 67; no rule is visible at the booking snapshot's earlier retrieval time. The mapping from region name to `IT-25` is written in the query: no shared geography dimension exists.
- Analysis view: `wds.v_access_restriction_euro5_schedule` shows how planned dates changed between acts. It is not an in-force calendar.

Not tested: municipality-level joins (no ISTAT codes in the source), joins with fuel demand or registrations, and any "in force on date X" query (LEZ-008). The "Null value is eliminated" warning in the log comes from counting the always-null `announced_date`.
