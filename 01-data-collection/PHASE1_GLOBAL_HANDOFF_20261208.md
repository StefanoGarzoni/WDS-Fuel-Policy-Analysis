# Phase 1 — consolidated source handoff (accepted 2026-12-09)

**Scope:** 42 active scoped S09 datasets, one explicit D13 exclusion; five categories. This is the source collection/integration workstream, not the physical database deployment. Final source handoff acceptance PASS; [closure record](PHASE1_CLOSURE_20261209.md).

## Entry points

- [Global machine-readable index](gap-audit/PHASE1_GLOBAL_HANDOFF_INDEX_20261208.json): dataset/source routes, exact Git blob pins, 81 ordered migrations, 151 release asset identities and roles.
- [Bounded gap decisions](gap-audit/M2_BOUNDED_DISPOSITIONS_20261208.md) and [legal disposition](gap-audit/M2_LEGAL_FINAL_DISPOSITION_20261208.md): source-constrained coverage, no manufactured history or legal facts.
- [ER inventory](database/ER_CURRENT_INDEX_20261208.md), [domain relationships](database/ER_DOMAIN_RELATIONSHIPS_20261208.md), [keys/cardinalities](database/ER_KEY_CARDINALITIES_20261208.md), [dictionary](database/audit/SQL_TABLE_DICTIONARY_20261208.json), [semantic review](database/audit/SHARED_TABLE_SEMANTIC_REVIEW_20261208.json), [catalog](database/source_catalog.csv). 95 tables, 1261 columns, 95 PK, 113 FK, 35 UNIQUE constraints, 19 explicit indexes. Static reconciliation, not live metadata.
- [Retrieval checkpoint](gap-audit/M4_HANDOFF_ROUTING_CHECKPOINT_20261208.md) and [responsibility contract](PHASE1_FINAL_HANDOFF_CONTRACT_20261208.md).

## Exact load plan for the receiving DB workstream

Start from a clean authorized checkout and pinned manifest revision. Follow [Python requirements](requirements.txt) and source-specific dependencies. Use authenticated GitHub CLI for private assets. Verify bytes against manifest SHA-256, Git paths against blob identities (read Git bytes when checkout line endings differ). For CIF recovery, fetch the separately pinned archive commit and concatenate verified parts in order; see C1/C3 manifest. A cache is optional only after exact hash matching. Keep originals immutable. Apply canonical schema migrations 001–081 in order to the target database after reconciling its already-applied migrations; do not replay legacy scratch schema. Do not rerun B03 blocks that are already committed and verified without first validating target state.

| Block | Route and evidence |
| --- | --- |
| C1/C3 | [Exact routes](gap-audit/M4_C1_C3_EXACT_LOAD_ROUTES_20261208.json); B03A/B/C/E1/E2 reusable tested helpers, source-specific counts in linked reviews. [Historical MIMIT](gap-audit/M4_MIMIT_REPLAY_CONTRACT_20261208.md), 47 quarters / 94 original archives, normalize on demand, validate per-quarter pins. B03F remains receiving-team work. |
| C2 | [Exact routes](gap-audit/M4_C2_EXACT_LOAD_ROUTES_20261208.json), 16 ordered SQL loaders; [B03D contract](database/B03D_INTEGRATED_LOAD_20261203.md) specifies 19 validators, scoped expected failures and separate connections to avoid temp-table conflicts. Preserve base/additive masks. |
| C4 | [GitHub-first stage and load contract](gap-audit/CAT4_REMOTE_LOAD_CONTRACT_20261208.md), [actual remote-stage PASS](gap-audit/evidence/CAT4_REMOTE_STAGE_OWNER_PASS_20261208.json); MASE assembly 078, document 079, native FULL 080, candidate oil overlay 081. Reuse C1 oil baseline; do not activate candidate revisions automatically. |
| C5 | [Exact routes](gap-audit/M4_C5_EXACT_LOAD_ROUTES_20261208.json), tracked timeline and generated sanctions/press/OPEC base SQL, then selected timeline and sanctions additions. Preserve certification masks, known-at restrictions and source scopes. OPEC raw excluded from remote storage by D19; processed certified SQL route independent of those original bytes. |

Every loader must be called on the single target with source-scoped exact typed readback, rollback/constraint and repeat-zero checks. Existing source-specific owner proofs stand; full integrated persistence is not claimed. Preserve source-specific native/missing cells and vintages, use compatible unit/time/geography joins, exclude nonadditive or superseded representations. Never sum counts across different physical grains as independent observations.

## Receiving-team open gates and explicit limitations

- B03F full historical MIMIT load, all later-category integration and full native HICP persistence, effective oil overlay policy, final cross-source regression, B04–B06 backup/restore and capacity. [Build/restore contract](database/BUILD_RESTORE.md). Final single-file build orchestrator and GUI/Python query instructions belong to this separate workstream.
- 4 official press archives: fresh owner retrieval and archive SHA/size/member checks PASS on 2026-12-09, including three exact certified source manifests; [review](gap-audit/evidence/PHASE1_FINAL_C5_REVIEW_20261209.json). The 144724Z archive is superseded OP-002, preserved only. Post-S09 item declined under D24 and not certified/loaded.
- OPEC original 5970 files are owner-local only (D19). No upload or attempt to circumvent source rights. Structured certified SQL is reproducible from tracked files; original re-extraction requires authorized owner copies.
- MIMIT normalized bulk files not all stored remotely: the exact deterministic reconstruction route and expected hashes are published. Cat4 stage verified inputs and canonical files, not complete raw-native re-normalization or renewed MASE assembly. Historical certificates and SQL proof scope retained without repetition.

## Final acceptance

Premerge static review has matched 1390 path/blob references across the selected manifests and classified all 151 release assets. Main reconciliation preserved independent B03F0 and B03F1 work. The targeted C5 retrieval and generated loader gate passed on 2026-12-09. See the closure record for publication scope. No final physical database is asserted.

### Premerge reconciliation result

[Recorded evidence](gap-audit/evidence/PHASE1_PREMERGE_RECONCILIATION_20261208.json): merged latest main into work branch at 4b86f241c6f904b00679746e96e239388ab9008b. All four independent main commits preserved; 77 shared migration bytes unchanged, all 81 numbered migrations contiguous, no files deleted, all 1390 selected path/blob checks matched. This is the historical reconciliation checkpoint, before final acceptance.

[Targeted final C5 check](gap-audit/verify_final_c5_retrieval.py) (Python 3.11+, Git, authenticated gh) downloads only the four original press archives (69,108,998 bytes) and verifies sizes, hashes, member counts and the three certified source manifests; superseded OP-002 is archive-only. Stages only three C5 source folders from a pinned Git commit and compares the deterministic generated SQL hashes with certified values. No Docker, SQL, database mutation, Cat4 replay or repeated B01 downloads. Exact code compiled, positive/negative fixture and mock Git/gh end-to-end pass; actual owner remote check passed on 2026-12-09. Run with `python -B verify_final_c5_retrieval.py --repo <repo> --ref <pinned-commit> --out <new-folder-outside-repo>` and return final_c5_report.json. The owner report and exact pin reconciliation are retained in [the final review](gap-audit/evidence/PHASE1_FINAL_C5_REVIEW_20261209.json); no repeat required.
