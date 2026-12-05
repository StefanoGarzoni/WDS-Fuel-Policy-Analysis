# official-press post-S09 certificate (P07, 2026-12-05)

[Dataset](../README.md) · [S09 certificate](../CERTIFICATION.md) · [Workspace](README.md) · [Discrepancies](../DISCREPANCIES.md) · [Category recovery](../../gap-recovery/README.md)

**Version `official-press-S09-v1`, post-S09 reviewed (r1): no additions.** The certified scope is unchanged (its 45 local fingerprints re-hashed equal on 2026-12-05; the 4 raw tarballs are GitHub Release assets, not local). Owner decisions: [POST_S09_DECISIONS_20261205.md](../../gap-recovery/POST_S09_DECISIONS_20261205.md) (D24 item 2: upload of the post-S09 raw archive declined).

## Scope

| Object | Post-S09 result | Certified post-S09 |
| --- | --- | ---: |
| New item after the v1 listing read (OP-G2) | 1 item, published 2026-12-04, relevance v2 `not_relevant`, no act link ([gr_news_events.csv](gr_news_events.csv)) | 0 — **not loaded** (P06 decision): it carries no fuel/energy signal, its raw snapshot stays local because the Release upload was declined (D24), so it could not meet the raw-retrieval rule of the certified rows |
| Act citations re-matched (OP-G4) | 222 citations, 0 candidates ([gr_act_link_rematch.csv](gr_act_link_rematch.csv)) | 0 — no link created |
| Attachments of certified fuel/energy items (OP-G5) | 13 links reviewed, none needed | 0 — exclusion |

No companion source ID is loaded: `EVENTS_AND_NEWS__OFFICIAL_PRESS_GAP_RECOVERY` stays a catalog entry with status not loaded.

## Evidence

| Gate | Evidence | Result |
| --- | --- | --- |
| P01 | [post_s09_audit.json](post_s09_audit.json), [post_s09_targets.json](post_s09_targets.json) | baseline equal to commit `4c08645a` |
| P02-P05 | [README.md](README.md); `acquire_post_s09.py verify` PASS; `build_post_s09.py selftest` PASS; `package_post_s09.py verify` PASS (archive `f35b24d0…a064`, status declined) | 1 item, not relevant |
| P06 | [P06_SQL_RUN.log](P06_SQL_RUN.log): bounded final regression of the certified scope with the v1 runner `run_sql_validation.sh s08` (full S07 proof + S08) on all 76 migrations then present, SQL Server 2022 RTM-CU28 16.0.4325.4, disposable container | **ALL CHECKS PASSED** (round trip 1,806 rows, 11 negative checks, repeat load 0 inserts, 740 MASE rows of 072 equal to the CSVs) |

Migration 077 (added after this run) redefines only the policy-timeline 069 view; no official-press object reads it. The category-close rehearsal ([CATEGORY_CLOSE_20261205.md](../../gap-recovery/CATEGORY_CLOSE_20261205.md)) runs the official-press S07/S08 validators again on all 77 migrations.

## Remaining limits

Unchanged from the S09 certificate: OP-015 (30 updated items excluded), OP-014 (`DD_20240612` link excluded), OP-G1 (before 2022-10-22, D3), OP-G3 (first text versions not served), OP-G7 / OP-005. New: the post-S09 item is outside the certified scope (above, D24). Post-S09 work not yet committed or pushed.

## Regression commands

1. `python -I gap-recovery/acquire_post_s09.py verify`; `python -I gap-recovery/build_post_s09.py selftest`; `python -I gap-recovery/package_post_s09.py verify` (from the dataset folder).
2. `python -I certify_official_press.py selftest` and the S09 regression of [../CERTIFICATION.md](../CERTIFICATION.md).
3. `python -I ../gap-recovery/certify_post_s09.py verify official-press`.
4. `MSSQL_SA_PASSWORD=<generated per run> ./run_sql_validation.sh s08`.

## Version fingerprints

| File | SHA-256 |
| --- | --- |
| `gr_news_events.csv` | `1c3fce97f4c4f13ca9627d2d5ac88188d25181262ce52fce5776ebcab47ef494` |
| `gr_news_event_relevance.csv` | `020f1158f6b3ff65513b995b3dd4c897837d473ce9bec78f00792ac199eceb82` |
| `gr_source_snapshots.csv` | `6aabd4063fafe85cfd5e25bf6a1c19a2faa41194a90151d60f3e81ef1f64676b` |
| `gr_act_link_rematch.csv` | `d7fde68eca09d6b7096959470f1e2f95fea519c2b0b6aa2571844c2749f24671` |
| `github_release_assets.json` | `e689bf64484e0706a46a9a8dba0254873d130ca886bd16fd8b64093c5500262e` |
| `build_post_s09.py` | `48000f10a74729c54c35f5185d9d2b39d525b2df7b617dfba32cbe187881dc9b` |
| `acquire_post_s09.py` | `7019eb600700926fa9a606ed32473eb0cf8adf500065e8843967185a48fe9ef4` |
| `package_post_s09.py` | `0aa1f6d40893c75deb2a7212002dc6e6ef32ef50494736581e2799a296ada4ef` |
| `post_s09_audit.json` | `d182ef9124e9d33b7ee2efd015754363035d2054f6a9548b6f58fc31108dd334` |
| `post_s09_targets.json` | `b422d942de36ededd4e96d7686ea5b203455c2bc5854b176deb5cbd2ce931ae3` |
| `raw/SNAPSHOT_MANIFEST_20261205T120526Z.csv` | `867e712460c91871f9fd6b92b80946aa9e71572e2fc322c522913225ea0de8b5` |
| `P06_SQL_RUN.log` | `b85d5fedb0af1083c026ce436d3fa26ed9e889c87848c0bbc4397353c1ba1b4b` |
| `../CERTIFICATION.md` | `564d0c958904b98955248461cf9d7732d68b3ff9d53c62e7c1f9446f1d69f46c` |
| `../../gap-recovery/certify_post_s09.py` | `6d5410a78ce4b9a7a579de9f8c4580bef14d8256cf30ee484578a23b7b03a6d7` |
