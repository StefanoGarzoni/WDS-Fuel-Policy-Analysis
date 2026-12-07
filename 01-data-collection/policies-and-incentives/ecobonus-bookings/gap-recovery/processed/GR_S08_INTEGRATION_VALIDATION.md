# Gap recovery S07-S08 database and integration validation (2026-12-03)

Command: `./run_sql_validation_gap_recovery.sh` in a disposable SQL Server 2022 (16.0.4325.4) container ([log](GR_S07_S08_SQL_RUN.log), exit 0). The container was removed (`docker ps -a` shows none). **No persistent database is claimed.**

## S07

Migrations 001, 048-052 and 069 ran, then the ev-incentives, v1 and gap-recovery loaders. The whole sequence ran twice.

| Pass | Gap-recovery loader |
| --- | --- |
| 1 | 34 rows inserted, 34 reconciled |
| 2 | 0 rows inserted, 34 reconciled |

Reconciliation is full-column and in both directions. v1 reconciled 79 rows in each pass.

Negative checks:
- An altered stored value makes the gap loader fail.
- An `ABOUT` qualifier is rejected.
- A reference date with basis `NOT_STATED` is rejected.

For the last two the log shows only that the update failed. The constraint is the only rule those updates touch.

**Earlier attempt.** One run failed only because the script expected 17 checks when it defines 16. The script was fixed and the logged run is complete. No data value changed.

## S08: 16 of 16 checks pass

The unchanged v1 S08 script also still passes 14 of 14.

- **Row counts and lineage:** 34 rows (R1 25, R2 9), 34 with a snapshot row, 9 with a reference date.
- **v1 scope untouched:** still 79 rows in `wds.incentive_utilization`.
- **No double counting:** the P1 snapshot is not registered, and there are 0 `wds.incentive_funding` rows from this source.
- **Retrofit:** parts equal totals in SQL. Value = bookings x grant, joined to ev-incentives `wds.incentive_grant_terms` (2 of 2).
- **Program join:** joins by program label without fan-out (34).
- **Information time:**
  - 0 rows known at 2024-07-05 23:59:59;
  - 25 rows known at 2024-07-06 00:00;
  - 34 rows known at 2024-08-08 00:00;
  - no reference date after its publication date.

**No registration join.** A booking is not a registration. The 2024 figures are national, and they could be compared with monthly M1 registrations by drivetrain. That comparison is left to the analysis, because no compatible exact key exists (bookings have no month or registration status).
