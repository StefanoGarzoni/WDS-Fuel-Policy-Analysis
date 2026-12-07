# ev-tax-benefits gap recovery — additive S09 certification

**Status: additive S09 (2026-12-03), version `ev-tax-benefits-GR1`, valid only for the rows listed below.** It does not replace or modify [`ev-tax-benefits-S09-v2`](../CERTIFICATION.md). The three files fingerprinted in S06 are re-hashed (LF form) by [test_gap_recovery.py](test_gap_recovery.py) and are unchanged. `../raw/` still holds only its two snapshot folders, and the v2 [corrections.json](../corrections.json) stays empty. Read the [gap-recovery README](README.md) and the [open issues](../DISCREPANCIES.md) before use. Completeness is not claimed.

## Certified additions

| Addition (source `POLICIES_AND_INCENTIVES__EV_TAX_BENEFITS_GAP_RECOVERY`) | Rows |
| --- | ---: |
| IT-72 Campania, l.r. 36/2020 art. 5 c. 1 (testo storico): exemption for 7 years for exclusively electric cars replacing a scrapped Euro 0-4 car; 2020-08-18 → 2023-12-31 | 1 |
| IT-72 Campania, l.r. 24/2023 art. 1 (new art. 5 c. 1 and c. 3): exemption for 8 years (96 months), electric or hydrogen, M1, Euro 6, ≤ 100 kW, natural persons, replacing a scrapped Euro 0-4 car; 2024-01-01 → | 1 |
| Legal events `IT72_LR_36_2020` (BURC n. 157, 2020-08-03; effective 2020-08-18) and `IT72_LR_24_2023` (effective 2024-01-01; gazette date not printed) | 2 |
| Snapshots registered in `wds.source_snapshots` | 4 |

```sql
SELECT * FROM wds.policy_benefits WHERE source_id='POLICIES_AND_INCENTIVES__EV_TAX_BENEFITS_GAP_RECOVERY';
SELECT * FROM wds.policy_events   WHERE source_id='POLICIES_AND_INCENTIVES__EV_TAX_BENEFITS_GAP_RECOVERY';
```

Conditions of use:

1. The Campania exemption is **conditional** (scrapping of a Euro 0-4 car, flag `CONDITIONAL_ON_SCRAPPING_EURO0_4`). It is additional to the national DPR 39/1953 art. 20 rows, which apply to every Campania electric vehicle. It is not a general regional exemption.
2. The 2024 row's open end means "no change to c. 1 or c. 3 found up to l.r. 25/2024" in the official consolidation. Later laws were not checked (DISC-EVT-011).
3. Art. 5 c. 2 (after the exemption, one quarter of the tax of a petrol car of equal displacement) stays in `text_original` only. Its base is not the vehicle's ordinary tax, so it is not typed.
4. The 9 date fills for the v2 Piemonte events in [corrections.json](corrections.json) / [gr_date_resolutions.csv](processed/gr_date_resolutions.csv) are **not applied in SQL**; the v2 rows keep their stored NULLs. With the fills, v2 events without a public-known date fall from 4 to 1 of 12 (DISC-EVT-010).
5. When the two sources are combined, filter or union by `source_id`. `policy_benefits_in_force_on` and `policy_benefits_known_at` are not source-filtered; the v2 S08 checks filter by source and pass unchanged.

## Still excluded or open

DISC-EVT-001 (Piemonte duration; the official tax page reads "permanent", but it is not the act), DISC-EVT-002 (German history, BGBl blocked), DISC-EVT-005 (Lombardia blocked), DISC-EVT-007 (logs un-ignored locally; published only when committed), DISC-EVT-008 (v2 byte form, documented), DISC-EVT-010 (German event), DISC-EVT-011, DISC-EVT-012 (owner scope decision on the 2026 national decree-law). Not covered: France (403), Bolzano (robots.txt), 14 regions not assessed, Marche without its own electric rule on its official pages (not a proven absence), municipal parking, registration tax, hybrid/gas/hydrogen-only benefits.

## Executed gates

| Gate | Evidence / result |
| --- | --- |
| P01 | [Baseline](P01_BASELINE_20261203.json) and [r2](P01_BASELINE_20261203_r2.json): 22/12 rows, 64/64 raw files equal to the manifest, 0 duplicates, all chains gap-free, every open issue quantified |
| P02-P04 | Bounded search logged in the [README](README.md); snapshot `raw/20261203T161641Z/`, 12 files saved, 3 blocks recorded and not bypassed, every file equal to its manifest SHA-256 and size |
| P05 | [10/10 checks](processed/S05_GAP_RECOVERY_QA_REPORT.json) (v2 fingerprints, deterministic rebuild, mutation check, keys, lineage, quotes, typed values, Campania chain, exact-key fills); v2 suite 17/17 |
| P06 | Disposable SQL Server 2022 (RTM-CU28, 16.0.4325.4), exit 0 ([log](processed/P06_SQL_RUN.log)). The additive loader runs alone on 001/049/058/060. Schema plus the ev-incentives, v2 and additive loaders run twice; the second pass inserts 0. 22/22 additive checks pass: v2 22/12 unchanged; Campania contiguous with nothing before 2020-08-18; 4 regions in force on 2026-12-01 with no cross-source overlap; nothing visible before retrieval. The v2 S08 checks pass 26/26 with the additive rows present, the v2 loader rerun reconciles, and an altered duration is rejected |
| P07 | Ledger updated (DISC-EVT-007 to 012, DISC-EVT-010 partly resolved); registry, ER and database README synchronized; no new DDL (072 not used) |

## Review limits

- Transcription and review by an AI agent; **no independent human review**. The tests prove that every quote and typed value occurs in the cited snapshot, not that a later, unacquired law did not change it.
- The Campania texts are non-authentic consolidations; the BURC prevails. Reuse: official acts are not covered by copyright (L. 633/1941 art. 5); the portal is "Copyfree" with source citation (`terms_campania`).
- Not committed or published at certification (owner gate). Byte form: every file below is LF in the working tree and pinned by [.gitattributes](.gitattributes) (`-text`, the shell script `eol=lf`), so its SHA-256 equals its git blob. Raw files are `-text` by the root `.gitattributes`.

## Version fingerprints

| Artifact | SHA-256 |
| --- | --- |
| [acquire_gap_recovery.py](acquire_gap_recovery.py) | `69ecc1e5403d4f65a7499e49d4678f781f51b7439536898e9dab1dedd3620054` |
| [build_p01_baseline.py](build_p01_baseline.py) | `61b17d40eb053e3a9fbdae3d14cda8cb94467fc0adabcd3be6f013f6ca970431` |
| [build_gap_recovery.py](build_gap_recovery.py) | `61efdede44849ee5c0eb09ef70273ee2ed6c122f83d7b1d44563bfcbdf6ebe8c` |
| [test_gap_recovery.py](test_gap_recovery.py) | `71704236a908b4d38add185e00db20b24ce7f3a5c998e81e68b691f922c64525` |
| [load_gap_recovery_sqlserver.sql](load_gap_recovery_sqlserver.sql) | `1fde4efee059b5014c21a1c33307af934177167565c161fd8c9f806df0f4c1d7` |
| [validate_gap_recovery.sql](validate_gap_recovery.sql) | `6810d314a90536686df9c28e0197925b26dfd4c24c6adcdb0813b2a33f1868c0` |
| [run_sql_validation_gap_recovery.sh](run_sql_validation_gap_recovery.sh) | `9977d93bccd896ab73b731c526ccd821b13378a0fa644ded1458a738f2b17b8c` |
| [corrections.json](corrections.json) | `8b5c5e7d92846a6bde88238ab09c89e21d6286d20c19eb4c0b75df816ed8b8e8` |
| [gr_policy_benefits.csv](processed/gr_policy_benefits.csv) | `e47a9a4a0a917207b47ca69c0bb6d867baab2d575a73ca6246f20b23afc10f45` |
| [gr_policy_events.csv](processed/gr_policy_events.csv) | `1b190d5bc42d4303031509d9a06ab0bc8488c1f8f0dc51f9288a31b436862b8a` |
| [gr_date_resolutions.csv](processed/gr_date_resolutions.csv) | `14217508159820d3098894b4c069fb5b605d723e1f887ba75a07d1bc391cc0a3` |
| [S05_GAP_RECOVERY_QA_REPORT.json](processed/S05_GAP_RECOVERY_QA_REPORT.json) | `8da75889274ce1179698e58ac201e38e6a141e77d41ce8d31f2ace4c98824653` |
| [P06_SQL_RUN.log](processed/P06_SQL_RUN.log) | `c8531d213826aca71a47d1192a67a63b2dcb497138e5994185d0f6b4513c0ecc` |
| [SNAPSHOT_MANIFEST_20261203T161641Z.csv](raw/SNAPSHOT_MANIFEST_20261203T161641Z.csv) | `804a0c44cd4135b2501f311def2c7bed992c3d9cfe5fa244f491abef7467482c` |
| [P01_BASELINE_20261203.json](P01_BASELINE_20261203.json) | `2afbd42521d6b555caeab14a756458faab4d8b6619fbc83e7cec5809073f71db` |
| [P01_BASELINE_20261203_r2.json](P01_BASELINE_20261203_r2.json) | `60ebff0157ca04019309deee6b7be4fb42cbd961dc67607d97ffe6d138b3a2ee` |
