# local-emission-zones gap recovery: additive S09 certification

**Status: additive S09 (2026-12-03), version `local-emission-zones-GR1`, valid only for the rows listed below.** It does not replace or modify [`local-emission-zones-S09-v1`](../CERTIFICATION.md): the 15 files fingerprinted there are re-hashed by [test_gap_recovery.py](test_gap_recovery.py) and are unchanged, the 15 v1 tests pass, the v1 loader and S08 checks pass with the additive rows present, and the v1 [corrections.json](../corrections.json) stays empty. Scope stays "Lombardy regional acts only". Read the [workspace README](README.md) and the [open issues](../DISCREPANCIES.md) before use. Completeness is not claimed.

## Certified additions

Source `POLICIES_AND_INCENTIVES__LOCAL_EMISSION_ZONES_GAP_RECOVERY` (companion; slug `local-emission-zones-gap-recovery`), tables of [054](../../../database/schema/054_access_restrictions.sql).

| Addition | Certified | Loaded |
| --- | ---: | ---: |
| DGR 4843/2025 Annex 1, Euro 5 diesel calendar: M1 from 2026-10-01, M2/N1/N2 from 2027-10-01, N3/M3 from 2028-10-01; Monday-Friday excluding mid-week holidays, 07:30-19:30, all year; urban areas of Milano, Brescia, Monza and Bergamo (`ANNEX_SCHEDULED_RULE`) | 3 | 3 |
| DGR 4843/2025 Annex 1, other 16 rules (start = BURL publication, not acquired) | 0 | 16 |
| DGR 4843/2025 Annex 1, 6 verbatim condition sections (same start) | 0 | 6 |

```sql
SELECT * FROM wds.access_restrictions
WHERE source_id='POLICIES_AND_INCENTIVES__LOCAL_EMISSION_ZONES_GAP_RECOVERY' AND record_type='ANNEX_SCHEDULED_RULE';
```

Conditions of use:

1. The three rows are **plans as written in July 2025**, flagged `MUNICIPAL_COPY_PLANNED_DATE_LATER_CHANGED`: DGR 6846/2026 postponed "diesel Euro 5" limitations to 2027-10-01 (v1 postponement row, LEZ-004). They are not applied or enforced restrictions.
2. **Provenance limit (LEZ-017).** The annex is no longer on the regional host (its URL redirects to the 404 page). It was taken from the copy that Regione Lombardia sent to the municipalities ("in Allegato", cover letter G02), republished by Comune di Baranzate. The official act text in v1 raw is the exact start of that copy (tested). The annex has no official-host copy to compare. For the three certified rows, the calendar dates and the area (Milano, Brescia, Monza and Bergamo) are also printed in official-host documents: the recitals of DGR 6846 (v1 restated rows) and the official FAQ of July 2025. The hours and season (Monday-Friday, 07:30-19:30, all year) are printed only in the municipal copy; they equal those of the 2634 Euro 5 rules, which is consistency, not independent confirmation.
3. Rows of different acts restate each other: never count or sum across acts or sources. Filter by `source_id`.
4. For forecasting, rows are known only from retrieval on 2026-12-03 (`wds.access_restrictions_known_at`).

## Findings that change the v1 reading

- **LEZ-006 resolved (attribution):** both substantive exclusion changes (gas/LPG non-exclusive systems limited to petrol combinations; four-stroke moped exclusion removed) first appear in **DGR 6846/2026**; the 2634 to 4843 change is typographic only.
- **LEZ-002 partly resolved:** annex text acquired; its start date still depends on the BURL (LEZ-003).

## Still excluded or open

LEZ-003 and LEZ-016 (BURL publication dates of all five acts: owner handoff, the BURL search needs its own credential API); LEZ-015 (regional acts before DGR 3606/2020: identified by name only, official texts in the BURL, same handoff); LEZ-004, LEZ-005, LEZ-007 to LEZ-013 unchanged; LEZ-001 excluded by the owner's scope; LEZ-014 fixed locally (logs un-ignored, bytes kept) and published only once committed; LEZ-017 provenance limit.

## Executed gates

| Gate | Evidence / result |
| --- | --- |
| P01 | [Baseline r2](P01_BASELINE_20261203_r2.json): 13/13 certified fingerprints, 47/47 raw files, 0 duplicates, 5/5 arithmetic checks, 43 restated rows, 4 documented regime changes, every open issue quantified |
| P02-P03 | Bounded search logged in the [README](README.md): 7 web searches, 5 direct reads; inclusions, exclusions and owner deferrals with reasons |
| P04 | `gap-recovery/raw/20261203T161508Z/`: 4 files stored, 1 URL recorded as failed (official annex, 404); each file equal to its manifest SHA-256 and size |
| P05 | [15/15 checks](processed/GR_S05_QA_REPORT.json); v1 suite 15/15; deterministic rebuild; mutation detected; no corrections |
| P06 | Disposable SQL Server 2022 (RTM-CU28, 16.0.4325.4), exit 0 ([log](processed/P06_SQL_RUN.log)): v1 and additive loaders twice (second pass 0 inserted), 22/22 additive checks twice, v1 S08 25/25 with the additive rows present, altered row rejected |
| P07 | Discrepancy log, dataset README, ER, database README and source catalog updated; no new DDL (073 unused); logs un-ignored |

## Review limits

- Transcription and review by an AI agent; **no independent human review**. The tests prove that labels, areas and dates occur in the cited text and agree with the v1 sources, not that the municipal copy is complete beyond the act text it shares with the official file.
- **Reuse (LEZ-013):** regional acts; the regional legal notice reserves all rights unless a licence is stated. Owner review before redistribution.
- **Not committed or published at certification** (owner gate). Every file below is LF with `-text` (the shell script `eol=lf`), except the P06 log, which keeps the CRLF bytes written by `sqlcmd` (`-text`). Once committed, the git blob equals the fingerprint.
- Any change to a file below, a new vintage or the BURL dates requires a new version.

## Version fingerprints

| Artifact | SHA-256 |
| --- | --- |
| [SNAPSHOT_MANIFEST_20261203T161508Z.csv](raw/SNAPSHOT_MANIFEST_20261203T161508Z.csv) | `6c9a861538d2f2def6e8dc54bb5f433906ad532ff0f196f481ce0b71cdad6684` |
| [gr_access_restrictions.csv](processed/gr_access_restrictions.csv) | `133182b27f1911c50a67d753866fd39a36638c70d6dc5d0495a5a6ea61ed220f` |
| [gr_access_restriction_conditions.csv](processed/gr_access_restriction_conditions.csv) | `2f9a8a12e13aaaf4fddd86eb68bfe22637b6475b070c2564143975871419b790` |
| [GR_S05_QA_REPORT.json](processed/GR_S05_QA_REPORT.json) | `e091d665e6f4b3cd3dd65cfcdd36d6793c4974d7422f13eb4b268ef5765cc3c0` |
| [P06_SQL_RUN.log](processed/P06_SQL_RUN.log) | `fcfb50b3633a61ae5df04399db2835fb052f25cac66ce770f578f2157d8d8259` |
| [P01_BASELINE_20261203_r2.json](P01_BASELINE_20261203_r2.json) | `9d8042f0e6a358454d06ab4114aa14b1bd0b4e9bbd54ef6ccd3c6c6dec46444f` |
| [build_p01_baseline.py](build_p01_baseline.py) | `9a68ce8e070bf54b3356efcbb34f7205150c1fb153aa2e686058b230bc11eece` |
| [acquire_gap_recovery.py](acquire_gap_recovery.py) | `81ec711b504be4b57e580a6ea572f55f51e814945b1268e87cc5fc05ab0b56be` |
| [build_gap_recovery.py](build_gap_recovery.py) | `f269ba0396ee6f940496af43f30ba9b4a13ad264907228da1a2b198cc14a08e6` |
| [test_gap_recovery.py](test_gap_recovery.py) | `2526e9bd1233ae79de5fb80797b6278f4a74c3ec01fbb0ef391da770653bd611` |
| [load_gap_recovery_sqlserver.sql](load_gap_recovery_sqlserver.sql) | `edf7c35e9b9ac448130327642a7e75349abb919870e1f5c1f4219269232cb9ef` |
| [validate_gap_recovery.sql](validate_gap_recovery.sql) | `580c6f6759b760f6efb3f9dd1826a6b91129ddd8382fcd0b87264de4717d0f50` |
| [run_sql_validation_gap_recovery.sh](run_sql_validation_gap_recovery.sh) | `4d85d9ba5fa1abd25d5395d92cf7f32ab10cfc0ec08db6fcc1846af3f53d1e93` |
| [054_access_restrictions.sql](../../../database/schema/054_access_restrictions.sql) | `d9db9fed043313a487bdf9761547f84f588c7b9f33cb3f2ed171b8ba70591e5b` |
