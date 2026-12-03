# charging-grants gap recovery - additive S09 certification

**Status: additive S09 (2026-12-03), version `charging-grants-GR1`, valid only for the rows listed below.** It does not replace or modify [`charging-grants` S09 v2](../CERTIFICATION.md): the seven files fingerprinted there are re-hashed by [test_gap_recovery.py](test_gap_recovery.py) and are unchanged, and the v2 [corrections.json](../corrections.json) stays empty. Read the [gap-recovery README](README.md) and the [open issues](../DISCREPANCIES.md) before use. Completeness is not claimed.

## Certified additions

| Addition (source `POLICIES_AND_INCENTIVES__CHARGING_GRANTS_GAP_RECOVERY`) | Rows |
| --- | ---: |
| Program `MATTM_MOBILITA_SOSTENIBILE_COMUNI_2000` (DM Ambiente 22 dicembre 2000, GU SG n. 80 of 5 April 2001) | 1 |
| Legal events: `DM_AMB_20001222` and `DPCM_20180201` (regional table, Allegato A, Allegato 1) | 2 |
| Grant term: art. 4(4), up to 30% of purchase and grid connection of EV charging columns (`upper_bound_percent`) | 1 |
| Application window: rule only, 90 days from GU publication (no timestamps) | 1 |
| Funding: PNIRE 2018, 19 regions/autonomous provinces × programme total, Fondi MIT, other sources (EUR, as printed) | 57 |
| Snapshots | 2 |

```sql
SELECT * FROM wds.v_incentive_terms WHERE source_id='POLICIES_AND_INCENTIVES__CHARGING_GRANTS_GAP_RECOVERY';
SELECT * FROM wds.incentive_funding WHERE source_id='POLICIES_AND_INCENTIVES__CHARGING_GRANTS_GAP_RECOVERY';
```

Conditions of use:

1. The 16 NULL fills in [gr_date_resolutions.csv](processed/gr_date_resolutions.csv) and the 39 exact-key entries in [corrections.json](corrections.json) are **not applied in SQL**; the v2 rows keep their stored values. With them, events without a public-known date fall from 55 to 43 of 63 (CG-008); the MASE call site dates (CG-004), W016 opening 2024-07-08 12:00 (CG-005) and three entry-into-force dates (CG-020) are proven.
2. PNIRE amounts are printed values: the Campania (+45.00) and Sicilia (-0.92) row totals do not equal their parts (CG-021). The three funding kinds are not additive.
3. DM 2000 funding is in lire and is not loaded (CG-022). The 30% is a ceiling.
4. In a database that also holds other incentive sources, filter by `source_id`: the views of 051 are not source-filtered (CG-024).

## Correction of the S09 v2 certificate

The v2 statement that no national charging grant was identified before DL 83/2012 is **falsified** (CG-019): DM Ambiente 22 dicembre 2000 art. 4(4) co-finances charging columns from 2001. The first available year of the national series is now 2000 (act) / 2001 (publication). The 1970-2000 search was bounded (logged in the README), not exhaustive. ARERA tariff incentives await an owner scope decision (CG-023).

## Still excluded or open

CG-004 (MASE calls 332/333 site date; window timestamps not computed), CG-005 (W016 closing date), CG-008 (43 events), CG-009, CG-011, CG-014 (DD 503/2015 not online), CG-017 (logs un-ignored locally; published only when committed), CG-018 (v2 byte form unchanged; repository-wide), CG-020 (DM 10/11 2023 and others without effective date), CG-022, CG-023.

## Executed gates

| Gate | Evidence / result |
| --- | --- |
| P01 | [Baseline r2](P01_BASELINE_20261203_r2.json): no duplicates or zeros, 7/7 arithmetic checks, every open issue quantified |
| P02-P04 | Bounded search logged in the [README](README.md); snapshot `raw/20261203T155143Z/`, 9 files, 0 failed, every file equal to its manifest SHA-256 and size (re-checked by the build and the tests) |
| P05 | [16/16 checks](processed/S05_GAP_RECOVERY_QA_REPORT.json): v2 fingerprints unchanged, v2 corrections empty, deterministic rebuild, every quote in its raw text, exact-key corrections with original values, natural key, lineage, PNIRE arithmetic, date range 1970-01-01..2026-12-03. Mutation check: one edited amount fails the rebuild check. The 29 v2 tests still pass |
| P06 | Disposable SQL Server 2022 (RTM-CU28, 16.0.4325.4), exit 0 ([log](processed/P06_SQL_RUN.log)): v2 schema and loader twice, additive loader twice with two-way reconciliation (1 / 2 / 1 / 57 / 1 rows), [validate_gap_recovery.sql](validate_gap_recovery.sql) (v2 counts 68/4/63/19/49/16 unchanged, DPCM 2018 dates equal across sources, term invisible on 2001-04-04 and visible on 2001-04-05), v2 loader rerun, v2 S08 and ev-incentives source-filtered S08 (19/19) with the additive rows present, altered amount rejected |
| P07 | Discrepancy log updated (CG-004/005/008/015/016/019/020 statuses, CG-021 to CG-024); registry, ER and database README synchronized; no new DDL |

## Review limits

- Transcription and review by an AI agent; **no independent human review**. The tests prove that each value and quote occurs in the cited text, not that a regional amount is attached to the right row beyond the printed order.
- Not committed or published at certification (owner gate). Byte form: every file below is LF in the working tree and has `-text` (the shell script `eol=lf`) in [.gitattributes](.gitattributes), so the SHA-256 is the same for the working file and the git blob (CG-018 does not apply to these files).
- Gazette and MIMIT reuse terms not re-verified beyond the v2 assessment. Any change to a file below, or a new vintage, requires a new version.

## Version fingerprints

| Artifact | SHA-256 |
| --- | --- |
| [build_gap_recovery.py](build_gap_recovery.py) | `57341c75ad367f8a114a5a3faab41249627827f0bbdbc8df8bf42df5344b3b70` |
| [test_gap_recovery.py](test_gap_recovery.py) | `08dc3bf688f6260cb14647bf6b594869515ce03562fbcd104ecc0fca9ac549d3` |
| [load_gap_recovery_sqlserver.sql](load_gap_recovery_sqlserver.sql) | `c7cdc5ef1e2dbaa291052cd039bb66ed8f111ace3ff6e1b36fbd385d0468e35b` |
| [validate_gap_recovery.sql](validate_gap_recovery.sql) | `f9f724a28c9a4fad6c5bb81c3c1b4860e738fca440e441474a30c9e1d76cfad6` |
| [run_sql_validation_gap_recovery.sh](run_sql_validation_gap_recovery.sh) | `d379f94a10348dfef5e16e1f6341f1c2b575eeb590d16dce1562dd5d8f085625` |
| [corrections.json](corrections.json) | `bb94bebb5281d133d60c907a2adb9018bdd45cfb31a7fb2ad3548aca7ce4a27c` |
| [gr_programs.csv](processed/gr_programs.csv) | `2c45beafa82d47011ebfcd998f88a8775222c238d43d643b1990e126653413aa` |
| [gr_events.csv](processed/gr_events.csv) | `ac22b08c36ecab886a234043e9c03ef93d9f9bb0d4d80a9d40fe1f656d90cd30` |
| [gr_terms.csv](processed/gr_terms.csv) | `035a9380f14904de53dd4b6764cbabebf4672494e439f96923963c061c2fb5e1` |
| [gr_windows.csv](processed/gr_windows.csv) | `c809773cae0b01da1b211f9e8964ed2fc1538ca9ab285ae428ef2a0c8ba2cd2c` |
| [gr_funding.csv](processed/gr_funding.csv) | `7e621b1affbf1acd5e43d5cb53cb90cd453c69f3f70a2c382f0f255b6d905eba` |
| [gr_snapshots.csv](processed/gr_snapshots.csv) | `6d9a4e392e19ce619c74d5b45308927e6497608ed1dfaa176f6ad57d1498b03a` |
| [gr_date_resolutions.csv](processed/gr_date_resolutions.csv) | `433ffec40ae9a760f086ca47f729ff07168af9d5112b384489f96751813b3b5c` |
| [S05_GAP_RECOVERY_QA_REPORT.json](processed/S05_GAP_RECOVERY_QA_REPORT.json) | `64964b6a4f806e1eda84ff49db57f14aea369a69e9204c06c06afcd325775ed5` |
| [P06_SQL_RUN.log](processed/P06_SQL_RUN.log) | `4f5d783311682840a1e4e7e9fcf577ec84a77f049ff4c4f1c4198e095651ebfb` |
| [SNAPSHOT_MANIFEST_20261203T155143Z.csv](../raw/SNAPSHOT_MANIFEST_20261203T155143Z.csv) | `4cebb68ead93b38a2eadb4b75cf64151b071c278fca9213d8713ff6f81460dba` |
