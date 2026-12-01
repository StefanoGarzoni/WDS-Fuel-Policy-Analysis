# MIMIT Ecobonus programs — S09 Certification

**Status: S09 · Analysis Ready (2026-12-01), version `ev-incentives-S09-v1`, only for the certified rows defined below.** This is not a certification of the program's complete history, nor of every loaded row.

Source ID `POLICIES_AND_INCENTIVES__EV_INCENTIVES`. Sources: MIMIT, the Ecobonus portal and Gazzetta Ufficiale (reuse terms in the [source assessment](README.md#source-assessment-s02-2026-12-01); Gazette terms not verified). Normattiva pages (non-authentic) support in-force dates only.

## Certified scope

| Table | Certified | Loaded |
| --- | ---: | ---: |
| Grant terms | 105 | 171 |
| Funding lines | 87 | 110 |
| Legal events | 20 | 28 |

The exact IDs are in [certified rows](processed/ev_incentives_certified_rows.csv). Acts span December 2018 to July 2026. In SQL:

```sql
-- certified grant terms
SELECT * FROM wds.v_incentive_terms
WHERE source_id='POLICIES_AND_INCENTIVES__EV_INCENTIVES'
  AND ISNULL(quality_flag,'') IN ('','VALUES_BY_REFERENCE')
  AND measure_code NOT IN ('DPCM_20260610','DD_20240923')
  AND ISNULL(superseded_on,'19000101') NOT IN ('20200101','20200815');
-- certified funding lines
SELECT * FROM wds.incentive_funding
WHERE source_id='POLICIES_AND_INCENTIVES__EV_INCENTIVES' AND measure_code NOT IN ('DPCM_20260610','DD_20240923');
```

For event dates, certified rows are those with a proven publication (`PUBLICATION_STATED`), excluding the two acts above.

## Excluded from certification (loaded and flagged)

| Excluded rows | Reason |
| --- | --- |
| All DPCM 10 June 2026 rows | Entry into force precedes gazette publication (EVI-003) |
| 3 September 2024 retrofit funding lines and circulars | Publication date not proven (the directorial decree is dated 23 September; EVI-017) |
| January 2020 band change and the wording it replaces | Start date conflicts with publication (EVI-013) |
| August 2020 M1 tables, both wordings | Table applying on 1-14 August not established (EVI-014) |
| c. 654 and c. 657 extensions of July 2021 | 1-24 July not established (EVI-015) |
| c. 77 grant, both wordings | European Commission authorisation not checked |
| Car-rental clause of August 2022 | Ambiguous wording (EVI-011) |

**Consequence:** the certified subset has gaps in exactly these places. A missing certified term never means that no incentive existed.

## Not covered

- **Completeness of grants is not claimed for any period** (EVI-005). A comma-range search missed c. 77 until it was found by chance; no systematic search for other grants or decree amendments was done.
- History before December 2018; M1 grants from 2025 outside the acquired decrees (EVI-010).
- Utilization joins with `ecobonus-bookings`; causal effects.
- Persistent database deployment. The earlier `DB_WTS1` run used a superseded schema and was not repeated.

## Executed gates

| Gate | Evidence / result |
| --- | --- |
| S01-S03 | [Requirements and source assessment](README.md); immutable snapshots, 116 files of the four 2026-12-01 manifests re-hashed by the tests, plus the 29 November landing page |
| S04-S06 | [Profile](processed/S04_PROFILE.md), [QA](processed/S05_QA_REPORT.md), [test result](processed/S05_QA_REPORT.json): 23 tests pass; deterministic rebuild; no source corrections |
| S07 | Disposable SQL Server 2025 (17.0.5065.9): schema and loader twice, full loaded-column reconciliation, altered amount rejected ([log](processed/S07_S08_SQL_RUN.log)) |
| S08 | 19 same-source and 4 cross-dataset checks pass ([report](processed/S08_INTEGRATION_VALIDATION.md)) |
| S09 | Regression rerun on the version below; discrepancy decisions reviewed and open issues excluded as above; ER, registry and category catalog synchronized |

## Review limits and conditions

- Transcription and this review were done by an AI agent. **No independent human review was performed.** Three commercial-vehicle tables are compared cell by cell; for other values the tests prove presence in the cited text, not the link to beneficiary and condition.
- SQL was verified on SQL Server 2025, not the 2022 version named in the Phase 01 contract.
- At certification the artifacts were not yet committed; they are now committed (4fce355). The [storage contract](../../README.md#large-immutable-source-archives) is met only while the pushed bytes stay unchanged. Documentation fix-up 2026-12-01 (no fingerprinted file changed): storage sentence updated, retrofit exclusion traced to EVI-017.
- Any change to the files below, or a new source vintage, requires a new version and recertification.

## Version fingerprints

| Artifact | SHA-256 |
| --- | --- |
| [ev_incentives_program_snapshot.csv](processed/ev_incentives_program_snapshot.csv) | `3e4aca770b19f2ebf9cf44d1bedf2e36906f7d72b0be1a424b77262d9ab2e294` |
| [ev_incentives_normative_events.csv](processed/ev_incentives_normative_events.csv) | `44d1453bf4eafe6f8f5698d45c3598dca32c7fa2664eb424582f6b94562b6f0d` |
| [ev_incentives_grant_terms.csv](processed/ev_incentives_grant_terms.csv) | `816e9a59f070a34d78e1db753739d0a9a4a36a1bd8d0edd498e457484802e9fe` |
| [ev_incentives_funding.csv](processed/ev_incentives_funding.csv) | `2adce9beae7d8ccb61149190f8333c17ba3978ddff7288a5611a53b7b3c75f98` |
| [ev_incentives_certified_rows.csv](processed/ev_incentives_certified_rows.csv) | `ed28e9f1ed32891f551f03dbc9ae44c13f5b2a06db15f0e108d815f62dbfc9bd` |
| [load_ev_incentives_sqlserver.sql](load_ev_incentives_sqlserver.sql) | `418951adafed63e4e2af1cbcda81d907f78c359addb5c2ae38c6892bfab3ccbc` |
| [validate_ev_incentives_s08.sql](validate_ev_incentives_s08.sql) | `64e4062766f22c1167e9e4c44258b470d2dedafef49fc99b42d194ee5eb8fa9b` |
| [normalize_ev_incentives.py](normalize_ev_incentives.py) | `23c8103d35d66d4eff95bfd5ac1009e300b7cf28475b7798d49c2b902039596c` |
| [amendments_ev_incentives.py](amendments_ev_incentives.py) | `76daf0fef17a2128b906bae9db7bc6d104844d3d94a31afcb81d57ccf1433d91` |
| [test_ev_incentives.py](test_ev_incentives.py) | `f07fa4a805c7fce06a096c6bd0b2a7f75c69c013c7958f907875c3100bea5f08` |
| [SNAPSHOT_MANIFEST.csv](raw/SNAPSHOT_MANIFEST.csv) | `c2b3430f6248513da803d1008228acdf399fe26f8427396fce9207d3b3ccbebc` |
| [SNAPSHOT_MANIFEST_20261201T145812Z.csv](raw/SNAPSHOT_MANIFEST_20261201T145812Z.csv) | `8b3f79a4b27a3649e4e851967e84da798c7bc9212e303553e1537d7c5f9ba45a` |
| [SNAPSHOT_MANIFEST_20261201T151023Z.csv](raw/SNAPSHOT_MANIFEST_20261201T151023Z.csv) | `e01d635d4eff1f3948d454f97e207b2fa811adb320d7b33f6266e432aecb5430` |
| [SNAPSHOT_MANIFEST_20261201T152746Z.csv](raw/SNAPSHOT_MANIFEST_20261201T152746Z.csv) | `b9345ac01dbbc44626559fbb6ce3397576f3225718a51157f03f7b9143b06fc0` |
| [SNAPSHOT_MANIFEST_20261201T153545Z.csv](raw/SNAPSHOT_MANIFEST_20261201T153545Z.csv) | `7679b22ecc7e94f368312882ddf24a95d8222220f90346087b7e7e3fc38fc1f6` |
| [048_incentive_programs.sql](../../database/schema/048_incentive_programs.sql) | `a21be0c02adc709aedc0706d2f8b9f068018d8c28edf1c2d92cd976e8b113598` |
| [049_policy_events.sql](../../database/schema/049_policy_events.sql) | `e7cef859c4ab6f8c447afe3b161c57af76c6364e78f29ed8ae029a89b92000df` |
| [050_incentive_grant_terms.sql](../../database/schema/050_incentive_grant_terms.sql) | `4ef8d38ee569ac3b129e523d0a786fcb19ed67dc5719b7ceac5b78f3193d8c43` |
| [051_incentive_views.sql](../../database/schema/051_incentive_views.sql) | `17b8f2958d19e5d47ddb3e3723cd29420eacff43c0da62deda31740cefa1b232` |
