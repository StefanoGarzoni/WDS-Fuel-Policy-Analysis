# S07-S08 - Database integration and validation (2026-12-01)

`./run_sql_validation.sh` in a disposable SQL Server 2022 container (16.0.4325.4, random password never written, no published port, removed on exit) - [log](S07_S08_SQL_RUN.log). The existing local `mssql` container was not used or touched.

## S07

- **Stage A:** migrations 001, 049 and 055 and the generated loader ran twice on a database holding only this source. **Stage B:** the other policy sources that share `wds.policy_events` were added (048, 050, 051, 053 and the ev-incentives and environmental-regulations loaders), and all were run twice more together with this loader.
- The loader inserts missing rows, compares every loaded column of events and obligations (binary collation, numeric comparison for `target_value`) and asserts the counts: **17 events, 87 obligations** for this source, identical on all four runs. `wds.source_snapshots` rows are inserted for the snapshots the facts reference and are not compared column by column.
- Four negative checks passed: an altered stored value made the loader fail and left 87 rows; a non-positive target, a value on a row without metric and an obligation with an unknown setting event were each rejected by a constraint.

## S08

26 of 26 checks pass in both stages ([queries](../validate_afir_charging_mandates_s08.sql)):

- every obligation joins its setting event and its act; no wording is known before its setting act was published; foreign keys and checks trusted; no deadline precedes its act's enactment;
- **arithmetic across metrics:** for the 10 provisions with pool power, individual power and point count, pool power is at least individual power times point count;
- **leakage:** the known-at function returns 0 rows on 2012-08-10, 2 on 2012-08-11 (first Italian publication), 8 on 2014-10-28 (Directive), 15 on 2020-06-18 and 2020-06-19, 18 on 2021-11-29, 19 on 2021-11-30, 21 on 2023-09-21, 85 on 2026-12-01; AFIR wording is unknown on 2023-09-21 and 60 rows are known on 2023-09-22; the 2018/732 application date is null on 2020-06-18 and 2020-12-07 from 2020-06-19; the ARERA deadline wording changes on 2021-11-30; no returned row is published after the query date;
- one row per obligation key in the latest view; Italian wording intervals do not overlap; every Italian row is flagged non-authentic;
- **shared table:** 35 environmental-regulations events, 28 ev-incentives events and 17 events from this source coexist in `wds.policy_events` (80), separated by `source_id`, and no obligation points at another source's event.

## Not tested

- Joins to monthly or annual series (charging points, registrations). The dataset is event-driven: a consumer must choose between publication, application and deadline dates, and must not use `wording_valid_to`-like knowledge (for example the repeal of an Italian wording) before the repealing act was published. The known-at function hides it.
- Co-loading with migrations 052 and 054 or any source not named above; the full unified database build.
- A persistent database: nothing was deployed outside the disposable container.
