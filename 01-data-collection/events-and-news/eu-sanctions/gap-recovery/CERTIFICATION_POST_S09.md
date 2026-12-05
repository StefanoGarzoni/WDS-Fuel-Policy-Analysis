# eu-sanctions post-S09 certificate (P07, 2026-12-05)

[Dataset](../README.md) · [S09 certificate](../CERTIFICATION.md) · [Workspace](README.md) · [Discrepancies](../DISCREPANCIES.md) · [Category recovery](../../gap-recovery/README.md)

**Version `eu-sanctions-S09-v1+post-s09-r1`.** Additive to `eu-sanctions-S09-v1`, which is unchanged (its 40 fingerprints re-hashed equal on 2026-12-05; 307 events, 466 provisions, 310 regimes reload with 0 inserts). Owner approval of the post-S09 plan and of this step: 2026-12-05, decisions in [POST_S09_DECISIONS_20261205.md](../../gap-recovery/POST_S09_DECISIONS_20261205.md) (D24: EUR-Lex legal-notice save not requested).

## Scope

| Object | Added | Certified post-S09 |
| --- | ---: | ---: |
| `wds.sanction_energy_provisions_by_reference` (new, migration [076](../../../database/schema/076_sanction_provisions_by_reference.sql)) | 7 rows, one per EUS-005 crude-oil act: IR:32012R1067, IR:32015D1337, IR:32015R0229, IR:32015R1328, IR:32016D0036, IR:32016R0031, RU:32024D2026 | **7** |
| EUS-G6 join (analysis file, not a table) | [eus_g6_refined_join.csv](eus_g6_refined_join.csv), 1,228 rows (307 acts × 2 CIF Med series × petrol/diesel; 640 leakage-safe values, 588 empty: series not covering the month, nothing imputed) | **1,228** (descriptive analysis output; only `prev_month_value` is leakage-safe) |

**Why a new table, not 070:** 070 holds product terms printed in the provision itself and the certified v1 loader asserts 466 rows for the v1 source ID; adding "by reference" rows there would change a certified count. 076 has the 070 columns plus `product_terms_basis` (CK: `by_reference_v1: '<verbatim phrase>' -> <targets>`), PK on source, snapshot, act and provision, FK to the act event in 049 and its own as-of function `wds.sanction_energy_provisions_by_reference_known_at` (publication date only). The rows keep the v1 source ID and act snapshot because they describe certified v1 events; `product_terms` is copied from the v1 provision the act amends or renews (rule `by_reference_v1`), never typed. Dates follow the v1 verbatim rule: 3 transition-end dates with their phrases, no application date.

## Evidence

| Gate | Evidence | Result |
| --- | --- | --- |
| P01 | [post_s09_audit.json](post_s09_audit.json), [post_s09_targets.json](post_s09_targets.json) | baseline equal to commit `4c08645a` |
| P02-P05 | [README.md](README.md); Cellar refresh, `acquire_post_s09.py verify` PASS, 0 new acts; `build_post_s09.py` and `eus_g6_refined_join.py` `selftest` PASS, byte-identical reruns | 7 rows; 1,228 join rows |
| P06 | [P06_SQL_RUN.log](P06_SQL_RUN.log), runner [../../gap-recovery/run_p06_sql.sh](../../gap-recovery/run_p06_sql.sh) `eu-sanctions`, SQL Server 2022 RTM-CU28 16.0.4325.4, `SQL_Latin1_General_CP1_CI_AS`, disposable container from the local image, no published port | **ALL CHECKS PASSED** |

P06 detail: all 77 migrations on a fresh database; baseline = 16 Category 2 loaders, certified policy-timeline and eu-sanctions loaders (pinned SHA-256), Brent/MASE partner loader; [load_post_s09_sqlserver.sql](load_post_s09_sqlserver.sql) inserted 7, a second pass 0 (it THROWs if the v1 events or target provisions are missing); 11/11 checks of [validate_post_s09.sql](validate_post_s09.sql) (rule lineage parsed in SQL: phrase verbatim in the quoted text, every target a v1 provision with the same product terms; no key in both 070 and 076; known-at without leakage at every date; v1 counts 307/466/310 unchanged); exact readback of the 7 rows, every column; EUS-G6 join recomputed in SQL from `wds.policy_events` and the 654 certified Category 1 CIF Med quotes equals the CSV (1,228 rows); every other source's rows, checksums, views and validator results unchanged; v1 loaders reload with 0 inserts; negative tests: loader THROWs and rolls back on an altered product term; FK, CK basis, CK transition, PK rejected; no change left.

## Remaining limits

| Limit | Class | Reference |
| --- | --- | --- |
| The 10 other EUS-005 acts (not needed for crude oil) keep no provision row | documented scope decision | EUS-005 |
| Multi-date provisions with NULL dates (30 columns); 232 corrigenda without English text; acts before each regime out of scope | source limits / by design | EUS-G3, EUS-G5, EUS-G7 |
| No own snapshot of the EUR-Lex legal notice (WAF challenge, not bypassed; owner save not requested, D24) | documented limit | EUS-002 |
| `wds.sanction_energy_provisions_known_at` and the v1 views stay 070-only; a consumer wanting by-reference rows reads 076 or its function | by design | 076 |
| Post-S09 work not yet committed or pushed | process | [CATEGORY_CLOSE_20261205.md](../../gap-recovery/CATEGORY_CLOSE_20261205.md) |

## Regression commands

1. `python -I gap-recovery/acquire_post_s09.py verify` (from the dataset folder).
2. `python -I gap-recovery/build_post_s09.py selftest`, `python -I gap-recovery/eus_g6_refined_join.py selftest`, `python -I gap-recovery/build_loader_post_s09.py selftest`, then without argument (loader byte-identical).
3. `python -I ../gap-recovery/certify_post_s09.py verify eu-sanctions`.
4. `MSSQL_SA_PASSWORD=<generated per run> ../gap-recovery/run_p06_sql.sh eu-sanctions > gap-recovery/P06_SQL_RUN.log`.

## Version fingerprints

| File | SHA-256 |
| --- | --- |
| `gr_sanction_energy_provisions.csv` | `74dd9a9cd9b0491e9f72985c75bab3372f2839d0febc9f8ffd2fa90ae40081a4` |
| `eus_g6_refined_join.csv` | `55417abce5c373bc83a36bcac281d05a413fee475ac228318e290a05835573b3` |
| `load_post_s09_sqlserver.sql` | `1408fadcb279cb492b309fd4f74d7098d5c97d6a3f15f8faf1939d2320ef816b` |
| `validate_post_s09.sql` | `80cbab9d343075b56b8f10bf9d78633a4f3a4f92ea5f714a46822644a2f53f48` |
| `build_post_s09.py` | `a504d62396166ad8bcae32bba045e524b04497ceee255454173c7cf3247dbd2c` |
| `build_loader_post_s09.py` | `1e92b3bc3983901b343510d3fa6271fb1db1f5ebf7f4eb2eeca87aaa77a582c3` |
| `eus_g6_refined_join.py` | `e503a570a822cd1f7f3ffbefada0dd92a30aafad0e3346ef0f193779320bba69` |
| `acquire_post_s09.py` | `1de1c24795f8643eed5c22da348404d5890c08b6de4e5ae19c097ed2ff68f5f7` |
| `post_s09_audit.json` | `e79036005eb800136df1e79fa686b7982e19e0a227ab85665bebd9d12b1853f0` |
| `post_s09_targets.json` | `cceeb58c357ddc25a3174f167587eb33f35ec38989f89adc24444fd0d0b5fba0` |
| `raw/SNAPSHOT_MANIFEST_20261205T120509Z.csv` | `5a3b4ecb4d817bfb0c5cca057b980229e018ee798f45156c2d92fac14ff891ba` |
| `P06_SQL_RUN.log` | `63c79f11cea6d00e113672fb40d2142757e4b4cd70bf45b5286e5d00fa29bc78` |
| `../../gap-recovery/run_p06_sql.sh` | `60ce1a16150a48ac5117f81530c71ddb32c9608cb5ad21ab248129b5ad2e090e` |
| `../../gap-recovery/p06_compare.py` | `21a6d938d5fc24e4138e91423de3eb707faf6123a7f63ac984b1313fc2bf198b` |
| `../../gap-recovery/certify_post_s09.py` | `6d5410a78ce4b9a7a579de9f8c4580bef14d8256cf30ee484578a23b7b03a6d7` |
| `../../../database/schema/076_sanction_provisions_by_reference.sql` | `946be031d41972737e072e4bade4740664a51b5327dc07aae97b56d1225c7004` |
| `../CERTIFICATION.md` | `0f0e20699fbaba7ef2c77c6a13cd68da6fd5c10b68b2d31c08e43fbacf798c6f` |
