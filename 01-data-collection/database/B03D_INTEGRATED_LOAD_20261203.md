# B03D — Fiscal Policies & Incentives block (2026-12-03)

**B03D R2 certified on the persistent instance (2026-12-05). Do not rerun on this state.** [Runner](build_integrated_d.py) · [B03C](B03C_INTEGRATED_LOAD_20261203.md) · [category](../policies-and-incentives/README.md#post-s09-recovery-p01-p07-2026-12-03)

## Scope

| Item | Count |
| --- | ---: |
| Source IDs: 8 v1, and 7 companion `_GAP_RECOVERY` sources (ecobonus-bookings gap recovery reuses its v1 ID) | 15 |
| Certified loaders (8 v1 + 8 gap recovery), read from pinned Git blobs | 16 |
| Physical rows added, in 71 (table, source) pairs over 17 tables | 2,008 |
| Migration applied additively: [068](schema/068_incentive_utilization_reported.sql) (1 table, 1 inline function; renumbered from 069, EBB-011) | 1 |
| Expected cumulative physical rows after B03D (B03C 6,113,542 + 2,008) | 6,115,550 |

Category 2 enters with its scoped S09 and GR1 certificates only (no completeness claim; limitations classified in the category README).

## What the runner checks

1. **Inputs:**
   - B02 evidence (pinned by runner A);
   - B03C evidence ZIP: PASS, census equal to expected, 63 tables, 6,113,542 rows;
   - same persistent instance and database;
   - no policy rows and no 068 object present.
2. **Migration 068:** B02 schema check before. 068 is applied in one transaction with the canonical batch splitter. The object delta must be exactly the two new objects; every other object, module and column is unchanged; no untrusted constraint.
3. **Loaders:** the 16 loaders run twice, v1 before gap recovery. Each loader owns its transaction, reconciles every column with a binary collation and THROWs on a mismatch. The census by (table, source) must equal the 71 measured counts. The second pass must change nothing.
4. **Validators:** each of the 19 policy validators must fail on exactly its allowed set of checks, and on nothing else. The allowed failures are unfiltered checks written for a single-dataset database:
   - EVI-020;
   - ENV-017 (three checks);
   - AFIR-010;
   - eu-co2-standards v1 `no_target_attached_to_another_source_event`;
   - the absolute totals of the environmental-regulations and afir-charging-mandates gap-recovery checks.
5. **Earlier scopes:**
   - global census = B03C + the policy additions;
   - the non-policy rows of `data_sources`, `source_snapshots` and `policy_events` keep the same SHA-256 fingerprint.
6. **Evidence:** `WDS_B03D_EVIDENCE.zip` with inputs, census, both passes, validator results and the schema before and after.

## Verified before handoff

- [Disposable full-schema proof](../policies-and-incentives/integration/processed/POLICY_BLOCK_SQL_RUN.log) ([script](../policies-and-incentives/integration/run_policy_block_sql.sh)), SQL Server 2022 RTM-CU28, exit 0:
  - all 68 canonical migrations in order;
  - the 16 loaders twice, with an identical census;
  - the 19 validators with exactly the allowed failures;
  - one negative check (an altered row is rejected);
  - 0 untrusted constraints, 64 `wds` tables.

  This is not the persistent build.
- `python build_integrated_d.py --self-test` passes (pins, order, census arithmetic, FAIL parser, rows kept before THROW, schema delta). Every loader, validator and migration pin matches the repository blobs.
- **Not tested here:** the runner against the persistent instance. This machine has no Python 3.11/pyodbc 5.5.0 and no B03 instance.

## Owner command

```powershell
python build_integrated_d.py --repo <repo> --ref <commit with these blobs> --cache <B03 cache> --b02 <B02 evidence ZIP> --b03c <B03C R2 evidence ZIP> --out <new folder>
```

`--ref` must be a pushed commit that contains every pinned blob. The B01 freeze (`6af98d2`) predates the gap-recovery files and 068, so B03D reads them from that commit, not from the B01 cache. If B03D fails after 068 is committed, the instance must be restored to its B03C state before a rerun: the runner refuses to start when the 068 objects or policy rows are present.

B04 integrated validation, B05 backup and B06 restore remain open for the whole database.

## B03D R2 guarded execution — 2026-12-05

B03C R2 is certified (6,113,542 rows). Reuse original 16 loader and 19 validator pins, the exact 068 migration, and their disposable proof; no modifications to policy data or DDL. R2 requires exact B03C evidence SHA-256 `707550aa17acefe03552f41f0c9b98125ac5730272247731457df86d63764fee` and identical persistent instance. [Preflight helper](b03d_preflight.py) pins policy subtree `f9a53044fe1c40833b131e7e2f3fa17b74667fd7`: 1,284 Git files / 619,388,384 bytes, 813 unchanged, 32 changed, 439 added, no removals versus B01. Read exact Git blobs (not Windows checkout), verify SHA-1, compute SHA-256, reconcile 268 loader snapshot references to 258 original paths before any SQL mutation; verify the same SQL references after each pass. Lazy Git blob retrieval may occur, no source-website or Release re-download. Native local COPY_ONLY/CHECKSUM/COMPRESSION backup of B03C, RESTORE VERIFYONLY WITH CHECKSUM and matching SHA-256 of server and host copies required before 068; retain checkpoint in cache and volume. This is not a tested restore (B06). Each loader/validator uses its own non-pooled SQL connection, because 16 pinned loaders have session-scoped temp tables (eight with temp table names shared between v1 and gap recovery); the disposable proof used separate sessions. Check no open transaction after each loader. Compare exact policy content SHA-256 and census across passes and after validators; preserve non-policy shared-table content. Require the exact expected THROW code/message for documented validator exceptions, store full result rows, and compare old object/column/module/key/CHECK/FK metadata and new 068 delta before/after all loads. Full normalized raw re-extraction of the 16 policy scopes remains open; this is byte lineage + certified SQL load, not a new scientific certification. Helper exact blob `b3a9c116985bf94272c5f730e9e8e7a07becae48` tested locally on real Git fixture (CRLF/NUL, identical blobs, wrong tree, altered and absent originals), and checkpoint protocol/corrupt host copy tested with mocks. Main R2 runner static patch reviewed; full R2 compile/self-test and actual SQL/checkpoint execution must run on owner machine. Do not retry on a partially applied schema without review; preserve all evidence and checkpoint. R2 runner blob `334306dd295031f7bdbab07a12b39b3b9072052e`.

## B03D R2 certified — 2026-12-05

**Persistent build checkpoint (2026-12-05):** B03D R2 PASS, 26/31 frozen primary datasets, 6,115,550 physical rows, 64 tables, migrations 001–068, 38 source IDs and 1,536 snapshots. [Independent evidence review](b03d_review_20261205.json). B03E1 IEA [candidate](B03E1_INTEGRATED_LOAD_20261205.md) is staged; E2 ACI, B03F historical MIMIT, residual replay and B04–B06 remain open. Later categories and migrations 069+ are separate from this frozen build. No published final database/restore claim.
The 1,284-file audit, 268 original references, checkpoint (281,063,424 bytes; server and host SHA match), 32 loader executions and 19 validators passed in real SQL. Eight documented legacy validator exceptions remain; actual restore not yet tested. The checkpoint is B03C, not final backup. No full policy raw extraction replay claimed.
