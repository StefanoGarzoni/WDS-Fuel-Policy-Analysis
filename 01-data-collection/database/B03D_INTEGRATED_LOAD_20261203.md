# B03D — Fiscal Policies & Incentives block (2026-12-03)

**Staged; owner real SQL on the persistent instance pending. Run only after B03C R2 has passed.** [Runner](build_integrated_d.py) · [B03C](B03C_INTEGRATED_LOAD_20261203.md) · [category](../policies-and-incentives/README.md#post-s09-recovery-p01-p07-2026-12-03)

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
