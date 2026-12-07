# National and EU vehicle environmental acts — S09 Certification

**Status: S09 · Analysis Ready (2026-12-01), version `environmental-regulations-S09-v1`, only for the certified scope below.** The shared registry, ER and catalog entries it depended on were synchronized on 2026-12-01.

Source ID `POLICIES_AND_INCENTIVES__ENVIRONMENTAL_REGULATIONS`. Sources: EU Publications Office renditions and metadata, and Normattiva consolidated article versions (non-authentic). Reuse terms: [source assessment](README.md#source-assessment-s02-2026-12-01).

The requirements were drafted by an AI agent under the owner's blanket authorization to proceed through all stages. **The owner did not individually review or confirm them, and approved no individual stage.**

## Certified scope

| Table | Certified | Loaded |
| --- | ---: | ---: |
| `wds.vehicle_regulation_obligations` | 63 | 65 |
| `wds.policy_events` | 35 | 35 |

IDs: [certified rows](processed/environmental_regulation_certified_rows.csv). In SQL:

```sql
SELECT * FROM wds.vehicle_regulation_obligations
WHERE source_id='POLICIES_AND_INCENTIVES__ENVIRONMENTAL_REGULATIONS' AND act_code<>'IT_DLGS_187_2021';
```

**What is certified:**

- an obligation row states what the cited provision says: **EU rows, the act as adopted**; **Italian rows, the acquired Normattiva article version** that introduced the values;
- for events: act identity, adoption date and publication date; for effective dates, only what the evidence note below supports.

**What is not certified:** that a rule applies today or applied unchanged throughout its life; later EU amendments (ENV-007); derogations, exemptions and conditions beyond the quoted text; authenticity of Italian wording (ENV-001).

Effective dates: for 7 EU acts (2005/55/EC onwards) they match the rule in the act's own text; for the 8 earlier directives they rest on Cellar metadata alone (ENV-004).

## Excluded

| Excluded rows | Reason |
| --- | --- |
| Both D.Lgs. 187/2021 procurement rows (loaded, flagged) | Shares exist only as images (ENV-002) |

## Not covered

- **Completeness is not claimed for any period or topic** (ENV-009). The acts were chosen by the curator; no systematic legal search was made. The earliest event is from 1970; the earliest extracted obligation applies from 1992. Absence of a row never means that no obligation existed.
- 50 acts that Cellar records as amending or repealing the base acts.
- Two- and three-wheel timetables, permissive and technical provisions, ministerial exemption decrees, regional and municipal measures, grants, fleet CO2 targets, charging, taxes.
- Joins with registration, fleet or demand series; causal effects.
- Persistent database deployment and the full unified database build.

## Executed gates

| Gate | Evidence / result |
| --- | --- |
| S01-S03 | [Requirements, source assessment, acquisition](README.md); 74 immutable snapshots re-hashed by the tests |
| S04-S06 | [Profile](processed/S04_PROFILE.md), [QA](processed/S05_QA_REPORT.md), [normalization](processed/S06_NORMALIZATION_NOTES.md); 22 tests pass; byte-identical rebuild; no source corrections |
| S07 | Disposable SQL Server 2022 (16.0.4325.4): migrations and loaders twice, full loaded-column reconciliation of events and obligations, altered date rejected ([log](processed/S07_S08_SQL_RUN.log)) |
| S08 | 21 checks pass, including publication-date leakage and shared-table isolation ([report](processed/S08_INTEGRATION_VALIDATION.md)) |
| S09 | Regression rerun on the fingerprints below; discrepancy decisions reviewed; exclusions as above |

## Review limits and conditions

- Extraction and this review were done by the same AI agent. **No independent human review was performed.** In particular, the assignment of dates to vehicle scopes inside multi-date paragraphs should be spot-checked.
- **Database sync (2026-12-01):** the coordinating session applied the reserved edits to `database/ER.md`, `database/README.md`, `database/source_catalog.csv`, `database/schema/.gitattributes` and the category catalog, after rerunning the tests, the SQL validation and the fingerprint comparison. No fingerprinted artifact changed.
- At certification the artifacts were not yet committed; they are now committed in 3b5ba97 (SQL re-run 2026-12-01 passed, see S09 re-verification note). The [storage contract](../../README.md#large-immutable-source-archives) is met only while the pushed bytes stay unchanged; the pushed state has not been verified.
- Any change to the files below, a new source vintage, or a change in the law requires a new version and recertification. Italian Euro 5 dates have changed twice since 2023.
- **Note (2026-12-03):** post-S09 recovery certified additively as [environmental-regulations-GR1](gap-recovery/CERTIFICATION_GAP_RECOVERY.md) (earliest obligation now 1975-10-01; ENV-002 shares from the Gazzetta); this certificate and its fingerprints are unchanged.

## Version fingerprints

| Artifact | SHA-256 |
| --- | --- |
| [environmental_regulation_events.csv](processed/environmental_regulation_events.csv) | `f616cad753de383a0d04bbaa6088e8f99415031aa48929120f495c75cd3f2026` |
| [environmental_regulation_obligations.csv](processed/environmental_regulation_obligations.csv) | `8943968eb083e30d2f649389485a2ba272e7027cc68ed4208a5a2669cb8567c1` |
| [act_inventory.csv](processed/act_inventory.csv) | `0f5885c35ca16f168940125013e08af0c01ecbc9640c63e580ea84d0d6052e61` |
| [environmental_regulation_certified_rows.csv](processed/environmental_regulation_certified_rows.csv) | `83a1e92f5784c4c375aef6856ede6d9b997f3d8f215880fffa37aea942587b80` |
| [corrections.json](corrections.json) | `91cbec004ce1f24e5651face3bf5fe15e48d715098aeefbb0d22191b145bb800` |
| [acquire_environmental_regulations.py](acquire_environmental_regulations.py) | `e94654207795d31165c823244bebc7a03ba3609e71fac6f73f6cbc5ffd2b183f` |
| [normalize_environmental_regulations.py](normalize_environmental_regulations.py) | `d2007acebe6fb05c2bae1ac30ae7df572ee2efa2336a88c8bb2c3f834b1cbc72` |
| [test_environmental_regulations.py](test_environmental_regulations.py) | `ce67f53992890a1d086fc7b4d210f0bcaf99d165d209a10a433efada74cc951c` |
| [load_environmental_regulations_sqlserver.sql](load_environmental_regulations_sqlserver.sql) | `c8045dac3d2a3f682a93e4568e8ca8696eb725547aac5c3a5d54bfa931740ccd` |
| [validate_environmental_regulations_s08.sql](validate_environmental_regulations_s08.sql) | `59b1b18fafd7313e81aebdebb583c84b6829a028e6f97b7a49889ef34482c114` |
| [run_sql_validation.sh](run_sql_validation.sh) | `9f1c1fa01e9de1e4f5ed860ce87d60ec93b753f060173c8a5ba24f10c38cdca6` |
| [S07_S08_SQL_RUN.log](processed/S07_S08_SQL_RUN.log) | `a823be38db23d35b9038a8e5936cf5c572af9a88653493fa17f3337c70b387b2` |
| [SNAPSHOT_MANIFEST_20261201T171649Z.csv](raw/SNAPSHOT_MANIFEST_20261201T171649Z.csv) | `87ae8bcf55a0e6ade501736e9ccab30d9a13e1710dda5a2cb3d4a6e554c28a1f` |
| [SNAPSHOT_MANIFEST_20261201T171929Z.csv](raw/SNAPSHOT_MANIFEST_20261201T171929Z.csv) | `949743b813b72850df333c0a1fec09eb800c9d32ee2ed87e0f284ae27e4a6ded` |
| [001_provenance.sql](../../database/schema/001_provenance.sql) | `813b567d603522cff52f2f52541477967e4123a6364009dae49749070f2e4a73` |
| [049_policy_events.sql](../../database/schema/049_policy_events.sql) | `e7cef859c4ab6f8c447afe3b161c57af76c6364e78f29ed8ae029a89b92000df` |
| [053_vehicle_regulation_obligations.sql](../../database/schema/053_vehicle_regulation_obligations.sql) | `09b3ba0d0a3dc99f624665a18618a60ca440d3512be770d2b029f5af68c8cb6a` |
