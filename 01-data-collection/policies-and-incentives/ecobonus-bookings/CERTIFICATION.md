# Ecobonus bookings — S09 Certification

**Status: S09 · Analysis Ready (2026-12-01), version `ecobonus-bookings-S09-v1`, only for the 74 rows defined below.** It is a single point-in-time snapshot, not the program's history.

Source ID `POLICIES_AND_INCENTIVES__ECOBONUS_BOOKINGS`. Source: [MIMIT portal, "Dati e numeri"](https://ecobonus.mimit.gov.it/dati-e-numeri), captured by the dataset owner. Reuse terms and their limits: [source assessment](README.md#source-assessment-s02-2026-12-01).

## Certified scope

Booking counts on 2026 funds, report update time `2026-12-01 06:19:28` as printed (zone not stated): 3 headline rows, 11 vehicle group and subcategory rows, 60 regional rows. For the last 71, date and year are inferred from matching totals (EBB-003).

```sql
SELECT * FROM wds.incentive_utilization
WHERE source_id='POLICIES_AND_INCENTIVES__ECOBONUS_BOOKINGS' AND report_scope='VEHICLES';
```

Do not sum across `dimension` or `geography_level`. For forecasting use `wds.incentive_utilization_known_at`.

## Excluded and not covered

- 5 retrofit rows: loaded and flagged; date and funding year unverified (EBB-002).
- Funding amounts, commitments, used and remaining budget (EBB-005); status definitions (EBB-004).
- History, earlier funding years, detail and toggled views (EBB-007). The full-history acquisition policy is not demonstrated: **S09 does not certify unacquired history**. Trends and associations over time (RQ1, RQ3) cannot be studied from one snapshot.
- Passenger cars (M1) do not appear in the captures; this is not evidence of zero bookings.
- Persistent database deployment.

## Executed gates

| Gate | Evidence / result |
| --- | --- |
| S01-S02 | [Requirements and source assessment](README.md); source coverage is verified only for what the captures show |
| S03 | Four unchanged screenshots, [manifest](raw/SNAPSHOT_MANIFEST.csv) |
| S04-S06 | [Profile](processed/S04_PROFILE.md), [QA](processed/S05_QA_REPORT.md), [normalization](processed/S06_NORMALIZATION_NOTES.md): 8 tests pass; no corrections |
| S07-S08 | SQL Server 2022: double load, full reconciliation, 14 of 14 checks, negative check ([report](processed/S08_INTEGRATION_VALIDATION.md)) |
| S09 | Regression rerun on the version below; open issues excluded or stated; ER, registry and catalog synchronized |

## Review limits and conditions

- Transcription and review were done by an AI agent. **No independent human review.** To add one, compare the CSV with the four screenshots.
- The evidence is screenshots supplied by the owner, not a provider export. Hashes prove the files are unchanged since receipt, not how they were made.
- **Storage (checked 2026-12-01, after certification):** commit `8901ddd` is on the project GitHub `main`. The four raw screenshots match the manifest SHA-256 and the eight fingerprinted artifacts below match in the committed bytes, which meets the [storage contract](../../README.md#large-immutable-source-archives) for them. This note changes no certified artifact; this certificate and the dataset README were edited after that commit. The S07/S08 SQL log was excluded by the root `.gitignore` rule `*.log`; since 2026-12-03 a dataset-local `.gitignore` un-ignores it with unchanged bytes, and it is published once committed (EBB-008).
- Any change to the files below, or a new capture, requires a new version and recertification.

## Version fingerprints

| Artifact | SHA-256 |
| --- | --- |
| [ecobonus_bookings_observations.csv](processed/ecobonus_bookings_observations.csv) | `b89ff82bc9e186d0cd2f683197b3e52de978332b57d3259c78100ed2d5134f3f` |
| [SNAPSHOT_MANIFEST.csv](raw/SNAPSHOT_MANIFEST.csv) | `08b39be09b3738fd348f67ee575037fe74c73c6550bd925fdb99defacf03e57f` |
| [normalize_ecobonus_bookings.py](normalize_ecobonus_bookings.py) | `75c71eba44281a0b611ae79f578585fc11b7a1d5c3c11b6d6413e94952e24f0a` |
| [test_ecobonus_bookings.py](test_ecobonus_bookings.py) | `00e64df9c6e4718623f9c6915970d2d8036166b6c26776deaa436d7c6dafc013` |
| [load_ecobonus_bookings_sqlserver.sql](load_ecobonus_bookings_sqlserver.sql) | `eea45700e138396a1c4422d1e034c8595e7bab301db08c7a785f2a47af4bbe1a` |
| [validate_ecobonus_bookings_s08.sql](validate_ecobonus_bookings_s08.sql) | `152d1712cf21b79d4a36e41cbd3013d01cb5841e1711f6a2e1f2235f1a28d11c` |
| [run_sql_validation.sh](run_sql_validation.sh) | `e4d29daf46930f412879a9722e6a7eaf999280eab02625b4244c5a5b80b4d32d` |
| [052_incentive_utilization.sql](../../database/schema/052_incentive_utilization.sql) | `56b641347bb5c2d8443d80f7e0e1b22d5b7eeed329247d44dfb702a78cc3ff3c` |
