# environmental-regulations gap recovery - additive S09 certification

**Status: additive S09 (2026-12-03), version `environmental-regulations-GR1`, valid only for the rows listed below.** It does not replace or modify [`environmental-regulations` S09 v1](../CERTIFICATION.md): the 17 files fingerprinted there are re-hashed by [test_gap_recovery.py](test_gap_recovery.py) and are unchanged, and the v1 [corrections.json](../corrections.json) stays empty. Read the [gap-recovery README](README.md) and the [open issues](../DISCREPANCIES.md) before use. **Completeness is not claimed for any period.**

## Certified additions

Source `POLICIES_AND_INCENTIVES__ENVIRONMENTAL_REGULATIONS_GAP_RECOVERY` (tables `wds.policy_events` 049 and `wds.vehicle_regulation_obligations` 053, unchanged):

| Addition | Rows |
| --- | ---: |
| Legal events: 13 EU amending acts (Directives 74/290, 77/102, 78/665, 83/351, 88/76, 88/436, 93/59, 96/44, 96/69, 98/77, 2001/27, 2002/80; Regulation 692/2008) and D.Lgs. 187/2021 from the authentic Gazzetta | 14 |
| Binding refusals of the EEC type-approval document, 1975-10-01 to 1994-10-01 | 11 |
| Type-approval refusals and registration/first-registration bans, 1993-10-01 to 2007-01-01 | 14 |
| Regulation 715/2007 art. 10(6) as inserted by Regulation 692/2008: PM 4.5 mg/km from 2011-09-01 (new types) and 2013-01-01 (new vehicles) | 2 |
| D.Lgs. 187/2021 Tabella 3 procurement shares (light 38.5/38.5, trucks 10/15, buses 45/65 %), periods to 2025-12-31 and 2026-2030 | 6 |
| Snapshots registered | 17 |

```sql
SELECT * FROM wds.vehicle_regulation_obligations WHERE source_id='POLICIES_AND_INCENTIVES__ENVIRONMENTAL_REGULATIONS_GAP_RECOVERY';
```

What is certified: each row states what the cited provision says in the acquired text **as adopted** (EU: Publications Office rendition; Italy: authentic Gazzetta Ufficiale). Also certified as evidence, without changing any v1 value: the [scan](processed/gr_amendment_scan.csv) of all 50 v1 `NOT_EXTRACTED` acts and the [authenticity checks](processed/gr_authenticity_checks.csv) of 5 v1 Italian rows.

Conditions of use:

1. Filter by `source_id`. The v1 S08 script has three unfiltered checks that fail once both sources are loaded (ENV-017); the known-at function partitions by source.
2. Do not count rows as policy shocks: one paragraph yields several rows (88/76, 96/69, 2002/80), and 2002/80 and 2001/27 repeat earlier dates. The D.Lgs. 187/2021 shares transpose the Directive 2019/1161 values (equal, tested).
3. The EEC-document rows bind only the EEC type-approval route; national approval and first entry into service were optional in those directives and are not encoded.
4. Directive 88/436 dates are read from the glyph "1g" (ENV-014). Directive 89/458 has no operative text in the rendition (ENV-015).
5. Later amendments are not applied to the new rows; repeal dates only where the repealing text names the act.

## Changes to statements of the v1 certificate

- "The earliest extracted obligation applies from 1992": with this addition the earliest obligation applies from **1975-10-01** (ENV-009). Before 1975, and for Italian national acts before 2014, nothing is claimed; the bounded search is logged in the README.
- ENV-002 is resolved additively (6 shares from the authentic text); the two v1 rows keep NULL shares and stay excluded.
- ENV-007: all 47 related CELEX documents are now acquired and dispositioned; only Regulation 692/2008 changes an extracted article.

## Still excluded or open

ENV-001 (9 v1 Italian rows not checked against the Gazzetta), ENV-004, ENV-007 (OBD, implementing, two/three-wheel acts deferred; Euro 6 sub-steps of the implementing acts deferred, P03), ENV-008, ENV-009, ENV-012 (logs un-ignored locally; published only when committed), ENV-013, ENV-015. Fuel-quality rules (Directive 98/70/EC) await an owner scope decision.

## Executed gates

| Gate | Evidence / result |
| --- | --- |
| P01 | [Baseline](P01_BASELINE_20261203.json): 17/17 v1 fingerprints, 74/74 raw blobs equal manifest, 0 duplicates, arithmetic checks pass, 2 ordering findings explained (ENV-011), every open issue quantified |
| P02-P04 | Bounded search logged in the [README](README.md); snapshot `raw/20261203T161352Z/`, 54 files, 0 re-hash mismatches; 75 requests logged; relations query and Normattiva versions unchanged since v1 |
| P05 | [14/14 checks](processed/S05_GAP_RECOVERY_QA_REPORT.json), including v1 fingerprints unchanged, v1 rebuild byte-identical, deterministic rebuild, quotes, dates and shares in the cited text, cross-source equality, mutation checks. The 22 v1 tests still pass |
| P06 | Disposable SQL Server 2022 (RTM-CU28, 16.0.4325.4), exit 0 ([log](processed/P06_SQL_RUN.log)): v1 S08 21/21 before, additive loader twice, 16/16 additive checks, v1 loader rerun, source-filtered v1 S08 21/21 after, two negative checks |
| P07 | Ledger updated (ENV-001/002/007/009 notes, ENV-011 to ENV-017); registry, ER and database README synchronized; no new DDL |

## Review limits

- Transcription and review by an AI agent; **no independent human review**. The tests prove that each date and share is printed in its quote, not that the reading of a multi-date paragraph by vehicle class is right.
- Not committed or published at certification (owner gate). Byte form: every file below has `-text` (shell script `eol=lf`) and `git hash-object --path` equals `--no-filters`, so the SHA-256 is the same for the working file and the git blob.
- Gazzetta and Publications Office reuse terms not re-verified beyond the v1 assessment. Any change to a file below, or a new vintage, requires a new version.

## Version fingerprints

| Artifact | SHA-256 |
| --- | --- |
| [build_p01_baseline.py](build_p01_baseline.py) | `cd87feba9f045d16cb8e0f3405ffc762acba8de1cd112543cc4e490712d60587` |
| [P01_BASELINE_20261203.json](P01_BASELINE_20261203.json) | `27e0e6e9d671be26efe92e8f86781ea48e28fa704297d8de9d322a94c5811f80` |
| [acquire_gap_recovery.py](acquire_gap_recovery.py) | `48c4ad2fa561c1c767ab4c9d04471292b13a496a7ae43ba9556844c7b0431a16` |
| [build_gap_recovery.py](build_gap_recovery.py) | `2873881933533c6b7bf626137cc1d33288bdbe9c864db4b824840542558463a9` |
| [test_gap_recovery.py](test_gap_recovery.py) | `9a5da8e3cb512893d27ba35112fe7e2bf6a53fb3683858f5827e7fb4d6aa8288` |
| [load_gap_recovery_sqlserver.sql](load_gap_recovery_sqlserver.sql) | `801cbbd2ef690ecdbc500d5c33c1771e5d4768a4d2dc1917977dd240848f6e23` |
| [validate_gap_recovery.sql](validate_gap_recovery.sql) | `699c2f9921ee760c8bb813da59f40a59f923f6dc251ecf1fdf1547505208804d` |
| [validate_environmental_regulations_s08_source_filtered.sql](validate_environmental_regulations_s08_source_filtered.sql) | `bca04c51f62e55c4d0031fe853c2b9cfdfcbfd2fcd2af519e78d467896818e90` |
| [run_sql_validation_gap_recovery.sh](run_sql_validation_gap_recovery.sh) | `0222b83642e2d7dab9d60ca610bd9eaea3ff96801aad64ba82572c5264937f32` |
| [gr_events.csv](processed/gr_events.csv) | `cef11eca58ac34ae53e01a2946eef7da840754fbe2a2e7dee3ea406884aa11ab` |
| [gr_obligations.csv](processed/gr_obligations.csv) | `e2704ee5e863454a6d3f64b255bedf988a3bbb55691eba24f49299aa665f56ca` |
| [gr_snapshots.csv](processed/gr_snapshots.csv) | `045c88597bb56d76098db0909de7efe933da3cfc074cf863cffed5d5b5108933` |
| [gr_amendment_scan.csv](processed/gr_amendment_scan.csv) | `b477ffd798c785ed829ca1ec16210ccfb4b0fc93c5bb510dd9423a95b60f9784` |
| [gr_authenticity_checks.csv](processed/gr_authenticity_checks.csv) | `e54a5d508e05b385f93007b61a2bb032bdfec5d1038c268a81440263b0136369` |
| [S05_GAP_RECOVERY_QA_REPORT.json](processed/S05_GAP_RECOVERY_QA_REPORT.json) | `6cf58b337530ba3da765c66ebe05c235473c80f9b0883c4eb75fbf09b52d4e28` |
| [P06_SQL_RUN.log](processed/P06_SQL_RUN.log) | `69353cbb9463d5f3c6e4233993c3ef05c6612db06c6d6b717a8f66075843320f` |
| [SNAPSHOT_MANIFEST_20261203T161352Z.csv](../raw/SNAPSHOT_MANIFEST_20261203T161352Z.csv) | `0cf5784a56fb01c41cd0838bad19a413f6e5f9d351a5a07bfb53dd7af0f94527` |
| [ACQUISITION_ATTEMPTS_20261203T161352Z.csv](../raw/ACQUISITION_ATTEMPTS_20261203T161352Z.csv) | `bf22f8b31aa454aa44f84a89eab66e84459a59432fe45dd602ad8f8a3fc64e95` |
