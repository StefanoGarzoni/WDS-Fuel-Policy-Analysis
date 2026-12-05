# Category 5 close check (events-and-news, 2026-12-05)

[Category recovery](README.md) · [Protocol: Category close](../../POST_S09_RECOVERY.md#category-close) · [Database build/restore contract](../../database/BUILD_RESTORE.md)

**Result: NOT CLOSED.** The documentation gates pass and a local integrated build / backup / restore rehearsal passes, but the release gates B01, B05 and B06 need GitHub, which is not possible yet: the post-S09 work is not committed or pushed (`origin/cat5-events-news` = `4c08645a`, 26 changed or untracked paths in the working tree), and opec-decisions original bytes are local only by D19. The category must not be treated as closed and the next category must not start on this basis (POST_S09_RECOVERY: "No move to next category before these gates").

## Documentation gates

| Gate | Evidence | Result |
| --- | --- | --- |
| Every dataset has P01-P07 dispositions | status table in [README.md](README.md); [post_s09_dispositions.json](post_s09_dispositions.json), `python -I certify_post_s09.py dispositions` → **DISPOSITIONS PASS** (31 P01 targets, one disposition each); `gdelt-news` closed by D13 | PASS |
| Outstanding limits explicitly classified | "Remaining limits" of each `CERTIFICATION_POST_S09.md` (source limit, owner decision D24, by design, process) | PASS |
| Post-S09 certificates verify | `python -I certify_post_s09.py verify all`: policy-timeline 25, eu-sanctions 17, official-press 14, opec-decisions 10 fingerprints, **VERIFY PASS** | PASS |
| v1 certificates unchanged | every fingerprint row of the four S09 certificates re-hashed equal (174 local files; the 4 official-press raw tarballs are Release assets); `git status` shows no change under any tracked `raw/` or `processed/` and none in Category 2 | PASS |
| Parent/child docs, ER and catalog consistent | dataset READMEs and category catalog marked "post-S09 reviewed"; `01-data-collection/README.md` Category 5 lines; `database/ER.md` (076 table, companion rows loaded), `database/README.md` (076/077 section, P06 table), `source_catalog.csv` (eu-sanctions SQL target) | PASS |

## Release gates (BUILD_RESTORE B01-B06)

| Gate | Status | Evidence / blocker |
| --- | --- | --- |
| B01 Artifact availability (GitHub-first) | **BLOCKED** | (1) post-S09 files, migrations 076/077 and logs exist only in the working tree until the main session commits and pushes; (2) the policy-timeline `gap-recovery/raw/` snapshots (~33 MB) are untracked; (3) opec-decisions: 5,970 original files local only (D19, OD-G8), a source-rights blocker that stays explicit; (4) official-press post-S09 raw archive not uploaded (D24), outside the certified scope |
| B02 Schema bootstrap | rehearsal PASS (local) | [CATEGORY_CLOSE_SQL_RUN.log](CATEGORY_CLOSE_SQL_RUN.log): 77 migrations on a fresh database, SQL Server 2022 RTM-CU28 16.0.4325.4, local image `sha256:4525e3ef…`; per-migration commit/blob not recordable before commit |
| B03 Unified loading | rehearsal PASS (local) | 16 Category 2 loaders as prerequisite; Category 5 v1 loaders (policy-timeline, eu-sanctions, Brent/MASE partner, MASE monthly, official-press, opec-decisions, EIA production) and both post-S09 loaders, each twice: every second pass inserted 0 |
| B04 Integrated validation | rehearsal PASS (local) | 141 check rows from all 10 validator files of the Category 5 scopes: 140 PASS, 1 documented FAIL (`validate_policy_timeline_s07` `no_act_urn_shared_with_another_source`, sees the companion by design; source-filtered replacement PASS); untrusted or disabled constraints 0. Cross-source joins proven in the P06 runs (MASE × policy-timeline 740 rows, EUS-G6 1,228 rows) |
| B05 Backup | **partial** | native full backup WITH CHECKSUM, COPY_ONLY, RESTORE VERIFYONLY valid: 135,397,376 bytes, SHA-256 `9410bd9a00b85993d96951a9902fd3ffb2bfab941b8fd5fe8bc3390e253381d3` (ephemeral, from an uncommitted tree: not stored, not uploaded; no Release asset; frozen commit not possible yet) |
| B06 Independent restore | **partial** | restore into a second, separate container: copy hash equal, VERIFYONLY valid, RESTORE, DBCC CHECKDB no errors, census of every table (rows + content checksum), object counts and constraint trust equal to the build, every validator result equal. Not from GitHub alone (B01) |

Runner: [run_category_close_sql.sh](run_category_close_sql.sh) (two throwaway containers, no published port, removed afterwards; password only from `MSSQL_SA_PASSWORD`, not written anywhere).

## What closes the category

1. Main session: commit and push the post-S09 work (list in the final report of this step), including `policy-timeline/gap-recovery/raw/` and migrations 076/077.
2. Rerun B01 from a fresh clone of the pushed commit: retrieve every input from GitHub, rebuild the loaders (pins must match), then the integrated build, backup WITH CHECKSUM to a private Release asset with verified retrieval (B05), and an independent restore from the downloaded asset alone (B06).
3. opec-decisions stays an explicit B01 source-rights blocker (D19) unless the owner decides otherwise; the integrated release must document it.
