# S07-S08 - Database integration and validation (2026-12-01)

`./run_sql_validation.sh` in a disposable SQL Server 2022 container (16.0.4325.4, removed on exit) - [log](S07_S08_SQL_RUN.log).

## S07

- Migrations 001, 048-051 and 053 and the ev-incentives and environmental-regulations loaders ran twice. Migration 052 and the other migrations were not part of this run; the full unified build was not tested.
- The loader inserts missing rows, compares every loaded column of events and obligations (binary collation) and asserts the counts: **35 events, 65 obligations** for this source. `wds.source_snapshots` rows are inserted for the snapshots the facts reference and are not compared column by column.
- An altered stored date made the loader fail; 65 rows remained. A share above 100 violated its constraint.

## S08

21 of 21 checks pass ([queries](../validate_environmental_regulations_s08.sql)):

- every obligation joins both its setting event and its act; no wording is known before its setting act was published; keys and constraints trusted;
- **leakage:** the known-at function gives the Euro 5 regional-plan date as 2025-10-01 until 2025-07-18, 2026-10-01 from 2025-07-19 and 2027-10-01 from 2026-09-28, and nothing before 2023-09-12; the bus Euro 2 date changes only on the three publication days; no returned row is published after the query date;
- one row per obligation in the latest view; Italian wording intervals do not overlap;
- **shared table:** 28 ev-incentives events and 35 events from this source coexist in `wds.policy_events` (63), separated by `source_id`.

## Not tested

- Joins to monthly or annual series (registrations, fleet, fuel demand). This dataset is event-driven; a consumer must choose between publication, application and repeal dates, and must not use `act_repeal_date` in a forecast before the repealing act was published.
- Co-loading with migration 054 or any other source. Another source (for example the events-and-news policy timeline) may record the same act under its own `source_id`: do not count events across sources without deduplication.
