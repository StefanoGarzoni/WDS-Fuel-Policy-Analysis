# opec-decisions post-S09 certificate (P07, 2026-12-05)

[Dataset](../README.md) · [S09 certificate](../CERTIFICATION.md) · [Workspace](README.md) · [Discrepancies](../DISCREPANCIES.md) · [Category recovery](../../gap-recovery/README.md)

**Version `opec-decisions-S09-v1`, post-S09 reviewed (r1): no additions.** The certified scope is unchanged (its 53 fingerprints re-hashed equal on 2026-12-05; `register_opec_snapshot.py verify` PASS on 5,970 manifest rows). Owner decisions: [POST_S09_DECISIONS_20261205.md](../../gap-recovery/POST_S09_DECISIONS_20261205.md), D24 item 1: the manual opec.org save was declined ("rifiuta i nuovi comunicati, penso che ne abbiamo abbastanza").

## Scope

| Gap | Post-S09 result | Certified post-S09 |
| --- | --- | ---: |
| OD-G1 decisions before 2002-03-15; OD-G2 33 meeting numbers; OD-G3 releases after 2026-11-29 | owner handoff prepared ([OWNER_SEARCH_TASKS_20261205.csv](OWNER_SEARCH_TASKS_20261205.csv)), **declined (D24)** | 0 |
| OD-G4 371 releases known by title | keyword screen: 13 candidate, 12 review, 346 excluded ([od_g4_title_screen.csv](od_g4_title_screen.csv)); save of the 25 hits **declined (D24)** | 0 |

No script contacted opec.org (D2, D19). No companion source ID, no additive row, no migration.

## Evidence

| Gate | Evidence | Result |
| --- | --- | --- |
| P01 | [post_s09_audit.json](post_s09_audit.json), [post_s09_targets.json](post_s09_targets.json) | baseline equal to commit `4c08645a` |
| P03-P05 | [README.md](README.md); `od_g4_title_screen.py selftest` PASS; download list [../DOWNLOAD_LIST_20261205_POST_S09.csv](../DOWNLOAD_LIST_20261205_POST_S09.csv) | handoff declined |
| P06 | [P06_SQL_RUN.log](P06_SQL_RUN.log): bounded final regression of the certified scope with the v1 runner `run_sql_validation.sh s08` (full S07 proof + S08) on all 76 migrations then present, SQL Server 2022 RTM-CU28 16.0.4325.4, disposable container | **ALL CHECKS PASSED** (round trip 3,224 rows, 14 negative checks, repeat load 0 inserts, 074/075 views equal to the CSV recount) |

Migration 077 (added after this run) redefines only the policy-timeline 069 view; no opec-decisions object reads it. The category-close rehearsal ([CATEGORY_CLOSE_20261205.md](../../gap-recovery/CATEGORY_CLOSE_20261205.md)) runs the opec-decisions S07/S08 validators again on all 77 migrations.

## Remaining limits

| Limit | Class | Reference |
| --- | --- | --- |
| OD-G1, OD-G2, OD-G3, OD-G4 hits not acquired | documented limits, owner decision D24 | OD-005, OD-008 |
| 72 transcribed cells without independent check; Iran 2016 row; 590 cells without stated period | known limits (D22, OD-013, D20/D23) | OD-G5 to OD-G7 |
| Original bytes local only: blocks GitHub-first retrieval (B01) for this source | source limit (D19) | OD-G8 |
| Post-S09 work not yet committed or pushed | process | [CATEGORY_CLOSE_20261205.md](../../gap-recovery/CATEGORY_CLOSE_20261205.md) |

## Regression commands

1. `python -I register_opec_snapshot.py verify`; `python -I certify_opec_decisions.py selftest`; `python -I gap-recovery/od_g4_title_screen.py selftest` (from the dataset folder).
2. `python -I ../gap-recovery/certify_post_s09.py verify opec-decisions`.
3. `MSSQL_SA_PASSWORD=<generated per run> ./run_sql_validation.sh s08`.

## Version fingerprints

| File | SHA-256 |
| --- | --- |
| `od_g4_title_screen.csv` | `c2611376d602607dc89f2d689239efdd5f5453eff3456232907d344f2ebb78dd` |
| `od_g4_title_screen.py` | `bf741fa13ec22e791deb904c03950cd85101869af937faed42ae1c787af489ed` |
| `OWNER_SEARCH_TASKS_20261205.csv` | `cccee964158f8ae43bcee7d0a22d80f99852ed86c012da527d3cf168da49fec9` |
| `make_post_s09_download_list.py` | `980510aff6b7bbaea8cd149abea112518691a0742221cfa0dee338f36a88e0ce` |
| `../DOWNLOAD_LIST_20261205_POST_S09.csv` | `f03b1e3822ebdec76b63fd1d86e3d7f7a5da59becf4cf83517efedf7b6feae3c` |
| `post_s09_audit.json` | `7a5e760447a335c25123f26e64f646a706619639bf5d1bc71574209dc2a4be8a` |
| `post_s09_targets.json` | `0a61a7fdc0a6c09bbef82dbe5737f6970d3b329b48166f90d20aec9aec5d7b45` |
| `P06_SQL_RUN.log` | `b53ccc3d57ea2ad4f04af29fecd7456aada7d22b634a8c9b5f3194f5ceac2566` |
| `../CERTIFICATION.md` | `7acc262f0878fa2ba0f35d7c69a55609bf9f38f6d686e1ec1caedebda15fc4bc` |
| `../../gap-recovery/certify_post_s09.py` | `6d5410a78ce4b9a7a579de9f8c4580bef14d8256cf30ee484578a23b7b03a6d7` |
