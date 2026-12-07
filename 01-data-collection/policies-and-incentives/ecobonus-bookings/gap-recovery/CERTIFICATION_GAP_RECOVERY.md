# Ecobonus bookings: additive S09 certification (gap recovery)

**Status: S09 · Analysis Ready (2026-12-03), version `ecobonus-bookings-S09-gr1-r2` (revision of `gr1`, same 34 rows; see [Revision r2](#revision-r2-2026-12-03)), additive to [`ecobonus-bookings-S09-v1`](../CERTIFICATION.md), only for the 34 rows defined below.** v1 is unchanged: its eight fingerprints are re-checked by [test_gap_recovery.py](test_gap_recovery.py), and its SQL checks pass in the same run.

**Source.** Source ID `POLICIES_AND_INCENTIVES__ECOBONUS_BOOKINGS` (reused; no new registry entry). The two MIMIT releases are:
- [R1](https://www.mimit.gov.it/it/notizie-stampa/ecobonus-dopo-un-mese-utilizzate-il-61-delle-risorse-stanziate-l80-delle-prenotazioni-prevede-una-rottamazione), 2024-07-05;
- [R2](https://www.mimit.gov.it/it/notizie-stampa/automotive-urso-verso-nuovo-piano-incentivi-programma-sara-pluriennale), 2024-08-07.

**Reuse.** The texts are CC BY 3.0 with attribution, per the archived [legal notice](../raw/20261203T155510Z/04_mimit_note_legali.html). Images were not archived.

## Certified scope

25 rows from R1 and 9 from R2, national, 2024 Ecobonus plan. They are figures printed in prose: bookings, EUR or EUR million booked, exhausted allocations and shares. Each row keeps the printed unit, the source's approximation word and the verbatim fragment.

```sql
SELECT * FROM wds.incentive_utilization_reported
WHERE source_id='POLICIES_AND_INCENTIVES__ECOBONUS_BOOKINGS';
```

**Use rules:**
- Never sum across rows, scopes or segments.
- `QUASI`, `OLTRE` and `CIRCA` values are bounds stated by the source, not exact counts.
- Reference dates exist for 9 rows only. Their year is taken from the page date.
- For forecasting, use `wds.incentive_utilization_reported_known_at`, which makes a row public from the day after publication.

## Excluded and not covered

- **R2:** no reference date and no plan year (EBB-009). Certified as printed, with the flag.
- **P1 portal FAQ residual tables:** archived only. They are allocations under DPCM 20 May 2024 art. 6, which belong to ev-incentives. They are not loaded, to avoid double counting. Their differences with ev-incentives are in EBB-010.
- **Release content outside utilization:** allocations, dates and June 2024 registrations ([profile](processed/GR_S04_PROFILE.md#excluded-printed-content-with-reason)).
- **Power BI report:** none of the 7 views listed in the [S02 re-assessment](S02_SOURCE_ASSESSMENT.md#report-views-still-to-capture-owner-manual-new-snapshot-folder) was captured. These are manual owner captures, not attempted (EBB-001, EBB-002, EBB-004, EBB-005).
- **History:** 2019-2023 and 2025, plus any continuous series (EBB-007). **S09 does not certify unacquired history.**
- **Regional detail and M1 by region:** none in the releases.
- **Persistent database deployment.**

## Executed gates

| Gate | Evidence / result |
| --- | --- |
| S01-S02 / P01-P02 | [Requirements](../README.md#requirements-s01). Research and decisions in [gap-recovery/README.md](README.md): terms, robots.txt, 60 listed items, 8 searches |
| S03 | `raw/20261203T155510Z/`, 7 files, HTTP 200, [manifest](../raw/SNAPSHOT_MANIFEST_20261203T155510Z.csv). Re-hashed on build |
| S04 | [Profile and design](processed/GR_S04_PROFILE.md); DDL [068](../../../database/schema/068_incentive_utilization_reported.sql) (numbered 069 in r1); ER, database README and catalog updated |
| S05-S06 | [QA](processed/GR_S05_QA_REPORT.md): 9 tests pass, including a verbatim-fragment test of all 34 rows and cross-source checks with ev-incentives. [Normalization](processed/GR_S06_NORMALIZATION_NOTES.md); no corrections |
| S07-S08 / P06 | SQL Server 2022 16.0.4325.4 in a disposable container: double load (34 inserted, then 0); full reconciliation; 16/16 gap checks; v1 14/14; three negative checks ([report](processed/GR_S08_INTEGRATION_VALIDATION.md), [r1 log](processed/GR_S07_S08_SQL_RUN.log)). r2 re-run with 068: exit 0, output identical to r1 except the migration name ([r2 log](processed/GR_S07_S08_SQL_RUN_r2.log)) |
| S09 / P07 | Regression rerun on 2026-12-03 after all edits: gap suite 9/9, v1 suite 8/8. Open issues are excluded or stated |

## Review limits and conditions

- Transcription and review were done by an AI agent. **No independent human review.** The fragment test proves that each value is printed in the archived page, not that the scope and segment labels are the right reading of the prose.
- **Storage:** the r1 bytes were committed in `c6d132e` and pushed. The r2 changes meet the [storage contract](../../../README.md#large-immutable-source-archives) only once they are committed. The `.gitattributes` and `.gitignore` in this folder keep the bytes and un-ignore the logs.
- Migration fingerprints are those of the git blob (LF). With `core.autocrlf=true` a Windows working copy can hold CRLF bytes; `initialize_schema.py` reads the blob.
- Any change to the files below, or a new snapshot, requires a new version.

## Version fingerprints

| Artifact | SHA-256 |
| --- | --- |
| [SNAPSHOT_MANIFEST_20261203T155510Z.csv](../raw/SNAPSHOT_MANIFEST_20261203T155510Z.csv) | `f7e1e4ca5328dd9375180da71423b67bbe93c18319c1be10fb19c96d2e00e9b1` |
| [gr_utilization_reported.csv](processed/gr_utilization_reported.csv) | `45b36648420770f08d0a812d5c1de2d506103b8bb498f4f729197cea78c23115` |
| [acquire_gap_recovery.py](acquire_gap_recovery.py) | `786839b8fa5e4a7a9fe0fe9ea9e209b184aa9c3730abb6832d2067be11582dc0` |
| [build_gap_recovery.py](build_gap_recovery.py) | `ce63bfccecd459050f71688dd72dbc264a69505cc19cafb8bb1ef93f55023fd5` |
| [test_gap_recovery.py](test_gap_recovery.py) | `476be450ccad1099e0827c89a9bd450194441c9822540e4ffe0962b767a22718` |
| [load_gap_recovery_sqlserver.sql](load_gap_recovery_sqlserver.sql) | `84baedca11098e2e7355f3642b035cc1eb875b4485a2a6b3095a4d5e6e857c45` |
| [validate_gap_recovery_s08.sql](validate_gap_recovery_s08.sql) | `aa8ba8b81c2da313f09ceb85a3843d44467b29c8a985a1574df9cdc3ebbd9332` |
| [run_sql_validation_gap_recovery.sh](run_sql_validation_gap_recovery.sh) | `84c955586c5123e0c1ff534e1a14aa074b7baa9fcad0026c6003acec2d84fc2c` |
| [068_incentive_utilization_reported.sql](../../../database/schema/068_incentive_utilization_reported.sql) (git blob) | `22de49c9a4a5aad4ca844280f6f8d5775ed7f0bbd75dc6f5255b7cb90a854089` |
| [GR_S07_S08_SQL_RUN.log](processed/GR_S07_S08_SQL_RUN.log) (r1) | `8f3c9fe30221568939143a9b17095c7ce867d59a7e8992555bf312947a1c5d5a` |
| [GR_S07_S08_SQL_RUN_r2.log](processed/GR_S07_S08_SQL_RUN_r2.log) | `3d945beb3234cbde385fec8ff91954e6bfde89ac66c1aca7dba93a4bf7f23d4a` |

## Revision r2 (2026-12-03)

The migration `069_incentive_utilization_reported.sql` is renamed `068_incentive_utilization_reported.sql`, by owner decision. Reason: `database/initialize_schema.py` accepts only a contiguous sequence 001..N, and 068, reserved for afir-charging-mandates, was never used (EBB-011). The DDL bytes are unchanged (git blob `22de49c9…`).

What changed:
- the comment "Needs 001 and 068" in the generator and the generated loader;
- the file names in the SQL runner;
- the new r2 log.

The 34 rows (`gr_utilization_reported.csv`, `45b36648…`) and every other fingerprint are unchanged. Re-run results: tests 17/17 (gap suite and v1 suite); SQL gate exit 0, with a log identical to r1 except the migration name. The r1 fingerprints of the three changed files were: generator `563fb9d6…`, loader `75131d4e…`, runner `c43c16cd…`.

## What the owner must capture to extend coverage (new snapshot folder, manual)

1. The report's list of pages or tabs.
2. The ⓘ panel on each page (status definitions, EBB-004).
3. Every `VAI AL DETTAGLIO` page.
4. The category page with `Attive` and `Completate` toggled.
5. The retrofit page with its update time and funding year (EBB-002).
6. Every funding-year or programme selector value (EBB-007).
7. Any view with euro amounts, and any M1 view (EBB-005).

Take them in one session, with the report update time visible, and record the browser, filters and time zone.
