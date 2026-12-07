# Phase 01 closure sequence — coordination checkpoint (2026-12-06)

Status: plan on Cat4 working branch; no new S09 or B03 claim. Main checked at c1e7e1ee0607fbae1901d8ba59e99ad0962fb431; Cat4 baseline 5b3f1da83b22efc350f274454503ca4f9270b047. No changes to main, existing source archives or certified SQL migrations.

## Baseline across branches

| Category | S09 | Further work |
| --- | --- | --- |
| 1 Fuel market | 13/13 | Historical MIMIT integrated capacity and load; global audit |
| 2 Fiscal policies | 8/8 | 8 additive GR1 certificates; global integration |
| 3 Electric mobility | 10/10 | Selected P01–P07 dispositions; global integration |
| 4 Socioeconomic demand | 1/7 | Six remaining S09, P01–P07 and integration |
| 5 Events and news | 4/4 active | GDELT excluded D13; scoped B01–B06 close, OPEC originals restricted D19/D24 |

36/42 active datasets certified across branches; one of 43 original catalog entries formally closed without S09. Category 5 scoped restore does not prove a global restore. Global B03E2 checkpoint: 29/31 frozen primary datasets, 13,748,528 physical rows, 64 tables, migrations 001–068. Not a current full phase census. Main now contains 001–077; Cat4 069 fuel demand conflicts with main 069 excise. Allocate free contiguous migration numbers only at coordinated integration; retain historical certificate pins.

## Ordered milestones

1. **Cat4 completion:** reuse pinned original archives, collect missing high-value source bundles together per provider; separate format-specific normalization with deterministic outputs, no duplicated facts. Complete outstanding historical/traffic tables, semantic review, rights-aware publication and native storage benchmark; choose layout on actual SQL evidence, design additive DDL/loaders, full roundtrip, repeat-zero, rollback and analytical checks. Certify six remaining datasets and close P01–P07 with explicit residual dispositions. No synthetic missing values.
2. **Global gap audit:** machine inventory of 43 catalog entries, certified scopes, native temporal/geographic/indicator coverage, gaps, rights and recoverability. Review 1970–latest where available, Italy 2019–2025 core, DE/FR/ES comparators. Recover material omissions first; record explicit excluded/unavailable scope, no reopening completed work without evidence. Re-certify additions.
3. **Global consistency audit:** source identities, natural keys, revisions, granularity, units, missing/zero, cross-provider overlap and time-safe joins; reconcile without destructive merges. Test existing and newly added views, regression checks and lineage.
4. **Global documentation audit:** parent/child README, discrepancy ledger, certificates, ER, catalog, manifest, dependencies, rights and clean checkout replay; align actual statuses, resolve stale claims and broken links. Record known limitations, including restricted original bytes.
5. **Global database:** coordinated main freeze and migration reconciliation, B01–B06 from GitHub-first inputs; integrate all certified scopes and measure actual physical host storage, logs and backup/restore headroom before historical MIMIT. One canonical database, source-scoped loaders, no duplicate imports, trusted constraints and exact readback. Publish native checksum backup and independent restore; compare global census, lineage and analytical queries. Completion only after explicit resolution of blockers, including documented rights exceptions.

Parallel work: laptop Cat4 isolated gate; fixed PC separate chat 11 capacity/loader work. Reuse its evidence and build components, never launch a competing persistent build or overwrite its database. No GitHub Actions for owner SQL. Batch manual interventions when technically possible.

## Immediate owner gate R2

Owner terminal reports five source pins and sample replay PASS, Docker info exit 1 before container creation, missing MASE archive. Owner said Docker was stopped. Referenced ZIP not attached in this turn, so only terminal evidence reviewed. No real SQL result.

Download the existing [MASE R4 primary archive](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/releases/download/cat4-mase-r4-primary-20261203/WDS_MASE_PRIMARY_CANDIDATE_R4.zip) to Downloads: 132426525 bytes, SHA256 ee0ff0e7a109b1c9b71f9de84146fcc0dd39478a90b85f227ca07b0ee571a996. Use exact filename. Three other source archives already used by the original benchmark remain required. Start Linux Docker Desktop and ensure existing SQL Server 2022 image, Python 3.11 pyodbc, ODBC Driver 18.

Run [run_cat4_storage_gate.py](run_cat4_storage_gate.py) with --repo and --downloads. Runner stages the five pinned files from immutable commit, verifies all archive hashes, performs preflight and independent comparison, validates real report against frozen local sample QA, and produces evidence even if prerequisites fail. Local compilation, missing-prerequisite fixture with verified ZIP and positive/four negative SQL report fixtures passed; real SQL and source replay remain owner gates. Runner SHA256 f40e4d868984a499f1726afb1ca4e5b75d845580c5638bf2729e55ab1004935e. No S09 is implied by a sample gate PASS.

**2026-12-07 active order supersedes earlier transfer instructions:** [Category 4 completion order](CAT4_COMPLETION_ORDER_20261207.md). Finish Cat4 on laptop, then global gaps → consistency → documentation → total database. Intermediate fixed-PC packaging is deferred and not a required gate. Retain all local originals and cache; do not execute the fixed-PC input consolidation now.
