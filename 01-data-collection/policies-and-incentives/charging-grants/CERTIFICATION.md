# Certification — charging-grants v2 (2026-12-02)

**S09 · Analysis Ready for a defined subset only.** Completeness of Italian charging grants is **not** claimed. v2 supersedes v1 (same day): it adds the business/professional bonus (CG-002), PNIRE funding from 2012 (CG-003), the contents of the seven 2026 MASE archive decrees (CG-006) and the documented opening day of the first 2024 MIMIT window (CG-005, partial). Every v1 row is unchanged except the seven archive events, whose type, title and evidence file now come from the decree PDF inside each archive.

## Certified scope

| Strand | Program code | Events | Grant terms | Funding lines | Windows |
| --- | --- | ---: | ---: | ---: | ---: |
| MIMIT Bonus colonnine domestiche, editions 2022-2024 and 2026-2030 | `MIMIT_BONUS_COLONNINE_DOMESTICHE` | 18 | 10 | 12 | 6 (5 with timestamps; first 2024 window: opening day only) |
| MASE PNRR M2C2 Investimento 4.3, calls 2023-2024 and their decrees to 2 July 2026 | `MASE_PNRR_M2C2_I4_3` | 36 | 4 | 26 (incl. 6 concession totals) | 6 (rule text only, CG-004) |
| MiTE/MASE Bonus colonnine imprese e professionisti (DL 104/2020, DM 358/2021, calls 2023-2024) | `MASE_BONUS_COLONNINE_IMPRESE` | 5 | 4 | 7 | 4 (all with timestamps) |
| MIT PNIRE fund (DL 83/2012 art. 17-septies, DPCM 2014/2016/2018) | `MIT_PNIRE` | 4 | 1 | 4 | 0 |
| **Total** | | **63** | **19** | **49** | **16** |

Acts dated 2012-08-07 to 2026-10-27, from 68 raw snapshots in four immutable acquisitions (manifest SHA-256: `6383feb5…f14c9`, `2b4448b4…e039f`, `92ca5d55…11615`, `6fc12e11…3c47c3df`).

## Evidence

| Stage | Evidence |
| --- | --- |
| S01-S02 | [README](README.md) requirements and source assessment (MIMIT CC BY 3.0 IT, MASE CC-BY 4.0; Invitalia non-commercial reuse with citation; Normattiva/GU official acts) |
| S03 | [acquire_charging_grants.py](acquire_charging_grants.py); v1 112 files; v2 snapshot `20261202T151359Z`: 14 files saved, 0 failed, SHA-256 re-verified 14/14 |
| S04 | [S04_PROFILE.md](processed/S04_PROFILE.md); no new DDL in v2 (existing 048-051, 059) |
| S05-S06 | [test_charging_grants.py](test_charging_grants.py): **29/29 passed** ([report](processed/S05_QA_REPORT.json)); every value found in its act (archive members read via bsdtar outside `raw/`), totals reconcile (EUR 87.5 M business calls, DM 358 shares 100%), concession figures equal their printed value, keys unique, rebuild identical, agreement with ev-incentives; mutation test confirmed the new checks fail on altered values |
| S07 | [run_sql_validation.sh](run_sql_validation.sh) in a disposable SQL Server 2022 container: schema 001, 048-051, 059 + loader, run twice (idempotent), exact reconciliation 4/63/19/49/16 rows; altered row rejected ([v2 log](processed/S07_S08_SQL_RUN_v2.log); [v1 log](processed/S07_S08_SQL_RUN.log)) |
| S08 | [validate_charging_grants_s08.sql](validate_charging_grants_s08.sql) with ev-incentives loaded into the same shared tables: 3 shared acts with equal dates, equal DPCM 2022 terms, no window opens before its act, MIMIT month-grain join 9 rows, MASE allocations reconcile |

## Output fingerprints (SHA-256)

| File | SHA-256 |
| --- | --- |
| processed/charging_grants_events.csv | `10d984493b1d2291a6ad2f5d16dd2047808acecafb2188ab424a23fc6f4203a9` |
| processed/charging_grants_terms.csv | `31593ff30526ab3879909b3966fff31aab4de828fe81a24aa8dccb5ab85fa52d` |
| processed/charging_grants_funding.csv | `e098b663bd2e6d6ebae1895f783aefc038702d58205c8d660a678c2f14fd7cb1` |
| processed/charging_grants_windows.csv | `e87320dd22cd848d11657f0f9c94bd76a8ad4f4cad0e179bf9646d01dbd3a0d1` |
| processed/charging_grants_programs.csv | `47ef81923f543ea188a72eeff4a02f332d0fa0d3d78df0d941f3a5ad1804844a` |
| processed/charging_grants_snapshots.csv | `72b82b380d1f9876db516fb4bd35686e92a5bc634ea9330f9ef276f389bbdc0c` |
| load_charging_grants_sqlserver.sql | `170309525333df68cb3abc2b7da8b7ac07884125a5b0878fac05504bd1525f2e` |

## Limits (see [DISCREPANCIES.md](DISCREPANCIES.md))

- History starts 2012 (PNIRE); no national charging grant before DL 83/2012 was identified. **Superseded by the additive certificate [charging-grants-GR1](gap-recovery/CERTIFICATION_GAP_RECOVERY.md) (2026-12-03): DM Ambiente 22 dicembre 2000 co-financed EV charging columns from 2001 (CG-019); the PNIRE regional table is now normalized (CG-016) and the DPCM 18 aprile 2016 text acquired (CG-015).** PNIRE regional allocations (DM/DD 503/2015 and the 2018 agreement's Allegato 1 table) are not normalized (CG-014, CG-016); the DPCM 18 aprile 2016 is dated from its citation only (CG-015).
- MASE window timestamps, the first 2024 MIMIT window's time and closing date, and public-known dates for 55 of 63 events are not proven (CG-004, CG-005, CG-008). Use `document_date` for chronology.
- MASE 40% and PNIRE 50% are upper bounds (CG-009); concession totals are decree-level commitments, re-determined at final payment; beneficiaries are not normalized (CG-011). Invitalia pages and annexes: non-commercial reuse with citation (CG-013).
- Verified only in a disposable container; no persistent database deployment is claimed. Raw files are committed to the GitHub repository (storage contract); the S07/S08 SQL logs were not, because the root `.gitignore` excludes `*.log` (CG-017). Post-certification note (2026-12-03): a dataset-local `.gitignore` un-ignores them with unchanged bytes; they are published once committed. No certified artifact changed.
- Fingerprint byte form (found at post-S09 P01, not changed here): the six CSV fingerprints above are SHA-256 of the CRLF working-tree bytes, the loader fingerprint of the LF git-blob bytes. See the [P01 baseline](gap-recovery/P01_BASELINE_20261203.json).

Re-certify by re-running `python test_charging_grants.py --report` and `./run_sql_validation.sh` after any new snapshot. Reading the archive members needs a libarchive `bsdtar` (Windows `tar.exe`, or `BSDTAR=...`).

**Migration renumbering (2026-12-02):** the migrations were renumbered before the first push because `origin/main` had meanwhile taken 056/057 (electricity): 057_incentive_application_windows → 059. Only file names and number references changed; no table, column, constraint or data change. Tests and `run_sql_validation.sh` were re-run after renaming with identical results ([log](processed/S07_S08_SQL_RUN_v3.log)); earlier logs keep the old numbers.
