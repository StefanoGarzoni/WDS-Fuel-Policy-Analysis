# S07-S08 Database and integration validation — ecobonus-bookings (2026-12-01)

Command: `./run_sql_validation.sh` in a disposable SQL Server 2022 (16.0.4325.4) container ([log](S07_S08_SQL_RUN.log)). The container was removed; no persistent database is claimed.

- **S07:** migrations 001, 048-052 and both loaders ran twice. This dataset: 79 rows inserted, then 0; full-column reconciliation in both directions both times; an altered stored count was rejected.
- **Earlier attempts:** one failed on a `PRINT` subquery in the generated loader; in the next, the 14 checks passed but the script expected 15 checks. Both were script errors, fixed before the logged full run. No data value changed.
- **S08:** 14 of 14 checks pass (totals by geography and dimension, snapshot lineage, certified row count, information-time function, program join without fan-out).
- **Cross-dataset bound:** 9,628 LPG × 400 EUR + 9 methane × 800 EUR = 3,858,400 EUR, within the 4,000,000 EUR 2026 retrofit allocation recorded by ev-incentives. This assumes the retrofit bookings use 2026 funds, which the capture does not state. It is a plausibility check only: it neither proves that year nor measures spending, and nothing derived is stored. The ev-incentives rows used (DPCM 10 June 2026) are outside that dataset's certified scope.
- **No registration join:** a booking is not a registration, and the captures show L, N1, N2 and retrofit vehicles. The registration cross-check used by ev-incentives is for passenger BEVs, so it has no compatible vehicle scope. Other registration sources were not assessed for a join.
- **Time:** `wds.incentive_utilization_known_at` exposes a row only from its retrieval time.
