# afir-charging-mandates gap recovery: additive S09 certification

**Status: additive S09 (2026-12-03), version `afir-charging-mandates-GR1`, valid only for the rows listed below.** It does not replace or modify [`afir-charging-mandates` S09 v1](../CERTIFICATION.md). [test_gap_recovery.py](test_gap_recovery.py) re-hashes the 19 v1 fingerprints and finds them unchanged, and the v1 [corrections.json](../corrections.json) stays empty. Read the [gap-recovery README](README.md) and the [open issues](../DISCREPANCIES.md) before use. **Completeness is not claimed for any period.**

## Certified additions

Source `POLICIES_AND_INCENTIVES__AFIR_CHARGING_MANDATES_GAP_RECOVERY` (slug `afir-charging-mandates-gap-recovery`; tables `wds.policy_events` 049 and `wds.charging_obligations` 055, both unchanged; no new DDL):

| Addition | Rows |
| --- | ---: |
| Legal event: Regulation (EU) 2024/1679 (TEN-T). Signed 2024-06-13, published in the OJ 2024-06-28, in force 2024-07-18; `announced_date` empty | 1 |
| Art. 38(1)(b): at least one recharging station dedicated to heavy-duty vehicles per multimodal freight terminal, inside the terminal or within 3 km, by 2030-12-31 (2 metrics; best-efforts duty) | 2 |
| Art. 41(1)(c): at least one recharging station dedicated to buses and coaches per multimodal passenger hub in each urban node, by 2030-12-31 | 1 |
| Art. 10(2): AFIR's references to the "core network" and "comprehensive network" are redefined (no numeric target) | 1 |
| Snapshot registered (`gap-recovery/raw/20261203T161704Z/011_eu_32024R1679_eng.xhtml`, SHA-256 `2ab32d2c…`) | 1 |

```sql
SELECT * FROM wds.charging_obligations WHERE source_id='POLICIES_AND_INCENTIVES__AFIR_CHARGING_MANDATES_GAP_RECOVERY';
```

What is certified: each row states what the cited provision says in the Publications Office rendition of the act **as adopted**, in original units. Also certified as evidence, without changing any v1 value:

- the [screening](processed/gr_screening.csv) of every act Cellar relates to AFIR, and of every archived Italian article that cites "2023/1804" (20 decisions);
- the [update-window check](processed/gr_update_check.csv) of the 11 v1 Italian acts on Normattiva;
- the AFIR-006 [date resolution](processed/gr_date_resolutions.csv): the repeal of Regulation 2018/674 applies from 2021-11-12.

Conditions of use:

1. **Filter by `source_id`.** The v1 S08 check `no_obligation_attached_to_another_source` fails by design once both sources are loaded (AFIR-010, measured in P06). The known-at function returns both sources.
2. **AFIR-006 is not applied in SQL.** The v1 row `OBL_2fa424a04e7ee6f39189` keeps a NULL `application_date` and the flag `NO_DATE_STATED`. The date 2021-11-12 comes from the exact-key entry in [corrections.json](corrections.json). It is a condition of use, not a stored value.
3. Art. 38(1)(b) is a best-efforts duty ("shall make all possible efforts"); its rows carry `BEST_EFFORTS_DUTY`. Its two rows are two metrics of one obligation, not two policy shocks.
4. The Art. 10(2) row changes which network AFIR's targets refer to, from 2024-07-18. It does not restate any AFIR number. The v1 AFIR rows are not re-keyed to the new network.

## Changes to statements of the v1 certificate

- AFIR-008 is resolved. The corrigendum `32023R1804R(01)` exists only in Czech and corrects Art. 12 (aircraft), which v1 excludes, so no English value changes. All 11 citing acts are dispositioned: 1 included, 8 excluded, 2 deferred.
- AFIR-006 is resolved additively (condition of use 2). AFIR-IT-003 and AFIR-IT-004 are narrowed but stay open.
- AFIR-007 is resolved locally: the dataset `.gitignore` un-ignores both SQL logs. The logs are published only once they are committed.

## Still excluded or open

- AFIR-003: consolidated texts return HTTP 404, third retry.
- AFIR-005, AFIR-IT-001 and AFIR-IT-006: open by design.
- AFIR-IT-002: PNIRE texts.
- AFIR-IT-003: absence unproven.
- AFIR-IT-004: one 30-day update window is uncovered and the Gazzetta check is blocked.
- AFIR-009: owner decisions on building and smart-charging obligations (EPBD 2024/1275, RED III 2023/2413, D.Lgs. 199/2021 art. 45-bis) and on the Gazzetta Ufficiale reuse basis.
- AFIR-010: the unfiltered v1 S08 check.

No proposal or announcement stage was acquired. Nothing before 2012-06-22 is claimed.

## Executed gates

| Gate | Evidence / result |
| --- | --- |
| P01 | [Baseline r2](P01_BASELINE_20261203_r2.json) (the first freeze has a known wrong `P01-BYTES` entry and is kept unchanged): 11 fingerprinted files, 134/134 raw blobs equal to the manifest, 0 duplicates, arithmetic checks 10/10 and 20/20, every open issue quantified |
| P02-P04 | Bounded search logged in the [README](README.md). 3 manifests, 246 requests, 135 stored files (51,051,062 bytes), every failure recorded as a row. The update window 2025-04-11..2025-05-10 is uncovered (the API limit is 7000 acts) |
| P05 | [10/10 checks](processed/S05_GAP_RECOVERY_QA_REPORT.json): v1 fingerprints unchanged, raw hashes, deterministic rebuild, mutation detected, quotes and values in the snapshot text, unique keys, event date order, exact-key correction, every related act screened, update-window coverage. Re-run 2026-12-03 for P07: 10/10 additive, 16/16 v1, `acquire_afir_charging_mandates.py verify` IDENTICAL |
| P06 | Disposable SQL Server 2022 (RTM-CU28, 16.0.4325.4), exit 0 ([log](processed/P06_SQL_RUN.log), [runner](run_sql_validation_gap_recovery.sh)): schema and the ev-incentives, environmental-regulations and v1 loaders twice; v1 S08 26/26 before the additive rows; additive loader twice (1 event, 4 obligations, zero changes on the second pass); 16/16 [additive checks](validate_gap_recovery.sql) (lineage, cross-source date order, no key collision, original units, AFIR-006 not applied, publication safety, constraints trusted); v1 loader rerun; unfiltered v1 S08 fails only on `no_obligation_attached_to_another_source` (measured); [source-filtered v1 S08](validate_afir_charging_mandates_s08_source_filtered.sql) 26/26; two negative checks (altered target rejected and rolled back, 4 rows remain; dangling setting event rejected by the foreign key) |
| P07 | Ledger updated (AFIR-007 resolved locally, AFIR-010 new); registry, ER and database README synchronized; the companion source is registered in [source_catalog.csv](../../../database/source_catalog.csv) |

## Review limits

- Transcription and review were done by an AI agent. **No independent human review was performed.** The tests prove that each value and deadline is printed in its quote, not that the assignment of the lead-in "by 31 December 2030" to points (b) and (c) is the only reading.
- Not committed or published at certification (owner gate). Byte form: every file below has `-text` in [../.gitattributes](../.gitattributes), and `git hash-object --path` equals `--no-filters`, so the SHA-256 is the same for the working file and the git blob.
- The reuse terms of the Publications Office and Normattiva were not re-verified beyond the v1 assessment. Any change to a file below, or a new vintage, requires a new version.

## Version fingerprints

| Artifact | SHA-256 |
| --- | --- |
| [build_p01_baseline.py](build_p01_baseline.py) | `4fa82fde69f1b5d5498238275bcbfcde6575551a443e2fa12fa7914d27861225` |
| [P01_BASELINE_20261203.json](P01_BASELINE_20261203.json) | `efd6a2f08b56c2712839cd1ae388ad7f9252d9f44913af4cbfd55e41b51aee73` |
| [P01_BASELINE_20261203_r2.json](P01_BASELINE_20261203_r2.json) | `46db5c88730eb0606c176fe60e18c7dc20190c2cb20a06ba183355f6b4dc89bf` |
| [acquire_gap_recovery.py](acquire_gap_recovery.py) | `76c65636c7712dabab8af5818ea891fcc11b88265d3290848c8dba06b362c1e3` |
| [build_gap_recovery.py](build_gap_recovery.py) | `12bb86a3bf655303150e4f6def3d7256fee024bcc45698bdb696719141765555` |
| [test_gap_recovery.py](test_gap_recovery.py) | `f08e855b16e05f8faf6029e118c2d02eab1fe2e0d1b0faa8304650cefe62e79d` |
| [corrections.json](corrections.json) | `7524c38dd3ba8d49d21e480925fd04100fcd6331a2f8d5d5e2b149775886fa80` |
| [load_gap_recovery_sqlserver.sql](load_gap_recovery_sqlserver.sql) | `14a23f8dd4aa9cf8bd9b1e05418f075f222953d80fc4339b1e99237ea2e7d44f` |
| [validate_gap_recovery.sql](validate_gap_recovery.sql) | `fbb1ee3396a163e1a40409179f94fb1f3b69db1dedaf036cd88431a30f243731` |
| [validate_afir_charging_mandates_s08_source_filtered.sql](validate_afir_charging_mandates_s08_source_filtered.sql) | `cdd8787660eb1ae7f7ab7161a51c2924413c2dfd67f4634096da8bb5b5b1e397` |
| [run_sql_validation_gap_recovery.sh](run_sql_validation_gap_recovery.sh) | `e981724050416fad95140944047603b4775d2c1a20e29f15f15873b5cb820dfd` |
| [gr_events.csv](processed/gr_events.csv) | `124719d76c7b9d7cf1b06596b62de9eac173cda90e29e65c20443e835781eff7` |
| [gr_obligations.csv](processed/gr_obligations.csv) | `a92521c07e54230ff4b1f06b405af18f03df1dd50322c453a255ff2d12f99877` |
| [gr_snapshots.csv](processed/gr_snapshots.csv) | `514392110948083aff7b434a80617ca1ab80c26a9f746125ecc41c85d45fe008` |
| [gr_screening.csv](processed/gr_screening.csv) | `72da594f2b52f1c6fa1d77c66d8e51bf9c005cd4eeffd92a7aecaa3a395786d8` |
| [gr_update_check.csv](processed/gr_update_check.csv) | `27d8953c5bc06a820e231379f935a2d5222a50ee31004c0a9f8c890f6be626cb` |
| [gr_date_resolutions.csv](processed/gr_date_resolutions.csv) | `69309a82fba53b94ed4681b54d46cdc2ff0d4c4d0ea3caa2b4793689a79692b0` |
| [S05_GAP_RECOVERY_QA_REPORT.json](processed/S05_GAP_RECOVERY_QA_REPORT.json) | `8d74df18798ded374ef63228ee8dbb0afd01da48ee702f1ef41247821f46b55e` |
| [P06_SQL_RUN.log](processed/P06_SQL_RUN.log) | `e3ad97af703506cb4b31693f8a16f535baf1b81306bb96ee64551ab808aa65fe` |
| [SNAPSHOT_MANIFEST_GR_20261203T161704Z.csv](raw/SNAPSHOT_MANIFEST_GR_20261203T161704Z.csv) | `6a7b567681a8d676ef02104b6845d82d71de1b333e078b8305d2b1a486dbd893` |
| [SNAPSHOT_MANIFEST_GR_20261203T162332Z.csv](raw/SNAPSHOT_MANIFEST_GR_20261203T162332Z.csv) | `9f0fecc213b4ae7c82fe81f1164d35b70aa69094061c7efe5c8eca9fde3d0d63` |
| [SNAPSHOT_MANIFEST_GR_20261203T162355Z.csv](raw/SNAPSHOT_MANIFEST_GR_20261203T162355Z.csv) | `f502a3a206e4ab3cc66b7b278a0d93401ee92f368caf16b78adfd3b2aa292ae0` |
