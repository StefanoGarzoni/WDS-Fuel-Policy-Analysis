# AFIR charging infrastructure obligations - S09 Certification

**Status: S09 - Analysis Ready (2026-12-01), version `afir-charging-mandates-S09-v1`, only for the certified scope below.**

Source ID `POLICIES_AND_INCENTIVES__AFIR_CHARGING_MANDATES`. Sources: EU Publications Office renditions and metadata (Official Journal text as adopted; two later consolidated texts used only for comparison) and Normattiva article versions (non-authentic). Reuse terms: [source assessment](README.md#source-assessment-s02-2026-12-01).

The requirements were drafted by an AI agent under the owner's blanket authorization to proceed through all stages. **The owner did not individually review or confirm them, and approved no individual stage.**

## Certified scope

| Table | Certified | Loaded |
| --- | ---: | ---: |
| `wds.charging_obligations` | 87 (76 EU, 11 IT) | 87 |
| `wds.policy_events` | 17 (11 EU, 6 IT) | 17 |

IDs: [certified rows](processed/afir_certified_rows.csv). In SQL:

```sql
SELECT * FROM wds.charging_obligations
WHERE source_id='POLICIES_AND_INCENTIVES__AFIR_CHARGING_MANDATES';
```

**What is certified:** each row states what the cited provision says, as printed: **EU rows, the act as adopted in the Official Journal**; **Italian rows, the acquired Normattiva article version** that introduced the wording. Values keep the original unit and spelling; deadline, application, entry-into-force and publication dates are separate; relative deadlines are stored as metrics, not dates. For events: act identity, signature date, publication date and entry into force (computed from the act's own rule and matched to provider dates for 11 of 11 EU acts; Italian dates from the Normattiva act pages).

**What is not certified:** that a rule applies today or applied unchanged throughout its life (later amendments were checked only by comparing quotes with two consolidated EU texts); Italian wording authenticity (AFIR-IT-001); the Gazzetta Ufficiale text (access blocked); derogations and conditions beyond the quoted text.

## Excluded

No loaded row is excluded. Rows with no date or no numeric target carry flags (`NO_DATE_STATED`, `NO_NUMERIC_TARGET`, `RELATIVE_DEADLINE_NOT_COMPUTED`) and are certified only as statements of what the text says. 26 provision groups were deliberately not extracted; each has a reason in [act_inventory.csv](processed/act_inventory.csv).

## Not covered

- **Completeness is not claimed.** Acts were chosen by the curator; no systematic legal search was made. The earliest event is 2012-06-22 (Italian) and 2014-10-22 (EU). Absence of a row never means no obligation existed.
- Italian plan targets (PNIRE text unavailable, AFIR-IT-002), Italian measures for Regulation (EU) 2023/1804 (AFIR-IT-003, absence unproven), regional and municipal measures, proposal and announcement stages, the two unavailable consolidated EU versions (AFIR-003).
- Joins with charging-point, fleet or registration series; causal effects.
- Persistent database deployment, migrations 052 and 054 co-load, and the full unified database build.

## Executed gates

| Gate | Evidence / result |
| --- | --- |
| S01-S03 | [Requirements, source assessment, acquisition](README.md); 134 immutable files re-hashed by the tests; 5 documented failed requests |
| S04-S06 | [Profile](processed/S04_PROFILE.md), [QA](processed/S05_QA_REPORT.md), [normalization](processed/S06_NORMALIZATION_NOTES.md); 16 tests pass; deterministic rebuild; no source corrections |
| S07 | Disposable SQL Server 2022 (16.0.4325.4): migrations and loaders twice per stage, full loaded-column reconciliation, altered value rejected ([log](processed/S07_S08_SQL_RUN.log)) |
| S08 | 26 checks pass in two stages, including publication-date leakage, cross-metric arithmetic and shared-table isolation ([report](processed/S08_INTEGRATION_VALIDATION.md)) |
| S09 | Tests and normalization rerun on 2026-12-01 after the SQL run; loader hash unchanged from the run; discrepancy decisions reviewed; exclusions as above |

## Review limits and conditions

- Extraction and this review were done by the same AI agent. **No independent human review was performed.** In particular, the assignment of lead-in sentences (deadline, distance) to sub-points of AFIR Art. 3 and 4 should be spot-checked, as should the choice of Italian provisions.
- Open discrepancies: AFIR-003, AFIR-005, AFIR-006, AFIR-IT-001 to AFIR-IT-004, AFIR-IT-006 ([register](DISCREPANCIES.md)).
- The SQL run used the loaders of the other policy sources as present in the working tree on 2026-12-01; their counts were not asserted.
- Artifacts were not committed at certification. They were committed later in `bcd0573` (2026-12-02), which is on `origin/main`. `raw/` and `processed/` are unchanged since that commit, and on 2026-12-03 all 134 raw files matched their manifest SHA-256 and every fingerprint below matched, so the [storage contract](../../README.md#large-immutable-source-archives) is met for this version.
- Any change to the files below, a new source vintage, or a change in the law requires a new version and recertification.

## Version fingerprints

| Artifact | SHA-256 |
| --- | --- |
| [afir_events.csv](processed/afir_events.csv) | `56b72306d6c7b2e6713517884211c9eea905ae5fd87de8b99565b6e423f143e0` |
| [afir_obligations.csv](processed/afir_obligations.csv) | `852393cb5a2b28e65183f4cd459666b23246657ef8f82e13d4dc207e17f71667` |
| [act_inventory.csv](processed/act_inventory.csv) | `a5fcd89b4a0a60c27819b17991118ea0bbc929ab81e7d00db0ffffe74ff098fc` |
| [afir_certified_rows.csv](processed/afir_certified_rows.csv) | `f6c7f1c1b94ac50c8b2e995f1715d4aca804e555280d322ec1a153705f24d405` |
| [corrections.json](corrections.json) | `91cbec004ce1f24e5651face3bf5fe15e48d715098aeefbb0d22191b145bb800` |
| [acquire_afir_charging_mandates.py](acquire_afir_charging_mandates.py) | `c7591387c237912ecda23dd5c403a0f433dc2e2e49f74e85d332f324b854e72b` |
| [normalize_afir_charging_mandates.py](normalize_afir_charging_mandates.py) | `f615a554cf1d45646892f2922dc341c6d747ff777a4d7707eccef779358bd0ea` |
| [test_afir_charging_mandates.py](test_afir_charging_mandates.py) | `6baa3a52e26570ec00f3bf1c72c7b1a95444d79ee07e511998129383d4b1b2ef` |
| [load_afir_charging_mandates_sqlserver.sql](load_afir_charging_mandates_sqlserver.sql) | `c6886df1397bbe3a2c7f6346b5b4d3006345d6e360ec46defbe687384220441c` |
| [validate_afir_charging_mandates_s08.sql](validate_afir_charging_mandates_s08.sql) | `256994e80a767e0896a1a9827d76bb1b0ee57bf7b6e755a8c89618c9fa476d8d` |
| [run_sql_validation.sh](run_sql_validation.sh) | `230a16824d3fac3f0900444db2676d25d828754488c5c57aaa829965763ec249` |
| [S07_S08_SQL_RUN.log](processed/S07_S08_SQL_RUN.log) | `1ea7e00256412f10cb9791777622969cae5b785e863bea95e502556a70cc587a` |
| [raw\SNAPSHOT_MANIFEST_EU_20261201T224430Z.csv](raw\SNAPSHOT_MANIFEST_EU_20261201T224430Z.csv) | `9a0a6fbc225def1afa76f9d41cd1e03696b1718d916ef8a6848e88656978a24a` |
| [raw\SNAPSHOT_MANIFEST_EU_20261201T225100Z.csv](raw\SNAPSHOT_MANIFEST_EU_20261201T225100Z.csv) | `c88ed02bec7600ac11316afc1a15942553353daecf717ba5dfc656bcf1420e73` |
| [raw\SNAPSHOT_MANIFEST_IT_20261201T224350Z.csv](raw\SNAPSHOT_MANIFEST_IT_20261201T224350Z.csv) | `c1a3444b57bf44be816045f3a4ff84a79eb8e2ae5932283d942c86a9b35dcf53` |
| [raw\SNAPSHOT_MANIFEST_IT_20261201T224622Z.csv](raw\SNAPSHOT_MANIFEST_IT_20261201T224622Z.csv) | `4f84db1b29df72b6909e7c31a658ce0422af936e0e03783f17f6f1efe0024392` |
| [001_provenance.sql](../../database/schema/001_provenance.sql) | `813b567d603522cff52f2f52541477967e4123a6364009dae49749070f2e4a73` |
| [049_policy_events.sql](../../database/schema/049_policy_events.sql) | `e7cef859c4ab6f8c447afe3b161c57af76c6364e78f29ed8ae029a89b92000df` |
| [055_charging_obligations.sql](../../database/schema/055_charging_obligations.sql) | `22fa130ff4c67f468e71a48f575eb3571aabb78896147f1d56b2d2930239942f` |
