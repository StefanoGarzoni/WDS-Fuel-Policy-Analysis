# Phase 1 — final delivery and responsibility contract (2026-12-08)

**Owner clarification (2026-12-08):** this workstream closes the entire data-collection and source-integration phase on main. Building, populating, deploying, validating and restoring the single integrated physical database is assigned to the separate database workstream. Source-specific SQL evidence, tested migrations, reproducible loaders and design documentation remain our deliverables. Do not equate S09 with full integrated persistence. Do not require the separate build/restore to pass before declaring this workstream's handoff complete. Prior references to M5 as physical integrated build are superseded for this workstream; preserve historical evidence and transfer unfinished integration gates explicitly.

| Milestone | Exit condition |
| --- | --- |
| M1 | 42 active datasets scoped S09, one explicit exclusion D13. Complete for current certified scopes. |
| M2 | Global material gap audit, exact coverage checks, reasoned source-constrained exclusions, any material additions certified and published. |
| M3 | Global consistency: source identity, vintage, units, grain, geography, keys/FKs, duplicate/nonadditive observations, compatible joins, known-at semantics, reuse vs new entities; affected regression evidence. |
| M4 | Definitive source-aware ER and data dictionary crosschecked against all final DDL; complete per-dataset input/output manifests, raw and structured availability, versions, loaders, dependencies, counts, checksums, usage limits, and documented exceptions. Distinguish files present from bytes actually retrievable and verified. |
| M5 | Reconcile working branches with the actual latest main without discarding independent work; merge all intended Phase 1 artifacts into main; verify references, pins, schema order, no duplicate migrations, correct source catalog, reproducible retrieval and exact handoff instructions. No integrated DB construction. |
| M6 | Final Phase 1 release/handoff on main with scope checklist, known limitations, evidence index and remaining receiving-team integration tasks. |

## Architecture checkpoint, not final ER approval

Live GitHub comparison at this checkpoint: audit branch 8f93ce31039182f0643ac007a0f7ed9ca8040c6e; main f98bf8740bd56525da971e10ca22eb18a941c008. All 77 shared numbered migration names and blob hashes agree. Audit branch alone adds 078–081 (81 numbered files total). No numbered migration change on main since the common schema. Main independently contains the 2026-12-08 B03F0 capacity checkpoint and B03F1 preparation; preserve these in eventual merge. ER files differ because of these parallel changes. Existing [ER](database/ER.md) includes Cat4 numbered extension and Category 5 definitions. It is a living historical registry, not yet a final exhaustive table-by-table and FK audit. The current [source catalog](database/source_catalog.csv) has 62 data records (logical consumers and excluded sources included); database README had a stale count of 60. Do not interpret 62 as physical source IDs loaded into a DB.

Category 4 physical additions per actual DDL (19 tables):
- 078: fuel_demand, fuel_demand_evidence, fuel_demand_decisions, fuel_demand_core_map; native-resolved and core-monthly views. MASE and ISTAT companion quantities stay source-specific; do not copy controls into fuel_prices.
- 079: cat4_document_objects, cat4_document_cells; v_cat4_document_numeric_candidates. Objects FK to original source snapshots; cells FK to objects; nonnumeric/held/context states retained but excluded from inappropriate analytical projection.
- 080: cat4_native_scopes, cat4_native_originals, cat4_native_batches; cat4_euro_axis, cat4_euro_series, cat4_euro_numeric, cat4_euro_missing; cat4_istat_response, cat4_istat_series, cat4_istat_obs, cat4_istat_binding. Scope registry and exact original roles link to existing source registry/snapshots. Batch and native row/axis identities preserve data and missing tokens. Eurostat and ISTAT native numeric views require FULL and complete scope. cat4_stage is staging-only.
- 081: cat4_oil_revision_pairs, cat4_oil_revisions; v_cat4_oil_supply_candidate. Existing Category 1 oil source identity, source snapshots and 017/018 reused; candidate revision layer distinct, not automatically activated and not a second physical feed.

M3/M4 must independently inventory every migration's tables, final PK/FK/unique constraints and views/functions (including later ALTERs), reconcile the source catalog and all 42 active dataset-to-object mappings, flag logical-only consumers and exclusions, and present a current readable ER plus data dictionary. Keep historical candidate diagrams clearly marked historical. Separate structural definitions from scope SQL evidence and physical deployment. No blanket assertion that every entity is represented until that audit passes.

## Receiving-team handoff

At the final merged commit provide a machine-readable dataset/source/artifact/load manifest with exact release/tag/asset IDs or Git paths/blobs and SHA-256, retrieval commands, raw and structured roles, duplicate representations to avoid, loaders and dependencies, ordered schema migrations, expected physical/semantic counts by certified scope, idempotence/rollback evidence, and known exceptions. Large normalized MIMIT availability and OPEC local-only D19/D24 need explicit disposition; never promise public redistribution or bypass rights. HICP full simultaneous scope completion, oil base-plus-overlay governance, whole-phase integrated build, final backup/restore and capacity checks are receiving-team validation tasks, not waived. If any handoff artifact is not remotely retrievable, record exact reason and approved delivery/reproduction route; unresolved material absence blocks M5/M6 unless explicitly accepted by the owner.

No final merge, data modification, or new SQL execution occurred in this scope clarification checkpoint.

## Current closure checkpoint — 2026-12-08

63 current catalog records after ISTAT mileage companion addition; 95 physical table definitions, 81 numbered migrations unchanged. [Current routing checkpoint](gap-audit/M4_HANDOFF_ROUTING_CHECKPOINT_20261208.md) preserves B01 129 asset byte-readback evidence and verifies unchanged current metadata; no repetition required. [M2 bounded disposition](gap-audit/M2_BOUNDED_DISPOSITIONS_20261208.md) records all 43 datasets and remaining legal original/scope review. OPEC D19 is already owner-approved local-only, not an outstanding approval to upload. MIMIT normalized exports not all remotely stored, reproduction contract still to finalize. No final merge or integrated build.

## Updated premerge checkpoint

The [global handoff](PHASE1_GLOBAL_HANDOFF_20261208.md) supersedes pending route-binding statements above. Static route index 42/42 active; [global manifest](gap-audit/PHASE1_GLOBAL_HANDOFF_INDEX_20261208.json) and category-specific manifests now published. MIMIT reconstruction and OPEC exception disposition explicit. Cat4 owner remote stage PASS. M3/M4 structural and routing reconciliation is documented; final GitHub acceptance and main publication remain pending. No new integrated SQL executed.

## Final acceptance — 2026-12-09

[Closure record](PHASE1_CLOSURE_20261209.md) supersedes the earlier pending acceptance checkpoints. All 42 active source routes, 81 numbered migrations and explicit exceptions are handed off; Cat4 and final C5 remote verification passed. Full physical DB build, capacity, validation, backup and restore remain the separate receiving workstream. No new SQL execution in this final gate.
