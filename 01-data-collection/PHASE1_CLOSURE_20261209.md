# Phase 1 — final source handoff, 2026-12-09

**Decision:** source collection and source-specific integration handoff accepted for the certified scopes; this is not certification of the single persistent physical database. The separate database workstream must finish the full integrated build.

## Acceptance checklist

| Gate | Accepted evidence |
| --- | --- |
| M1 source certification | 42 active S09 scopes across five categories; GDELT excluded under D13. |
| M2 material gaps | [Bounded dispositions](gap-audit/M2_BOUNDED_DISPOSITIONS_20261208.md), [legal review](gap-audit/M2_LEGAL_FINAL_DISPOSITION_20261208.md), mileage and nonhousehold additions. |
| M3 consistency | [Semantic review](database/audit/SHARED_TABLE_SEMANTIC_REVIEW_20261208.json) and scoped source certificates; no merging incompatible vintages or grains. |
| M4 schema, artifacts and reproducibility | [Global index](gap-audit/PHASE1_GLOBAL_HANDOFF_INDEX_20261208.json), [ER](database/ER_CURRENT_INDEX_20261208.md), [dictionary](database/audit/SQL_TABLE_DICTIONARY_20261208.json), [Cat4 actual staging](gap-audit/evidence/CAT4_REMOTE_STAGE_OWNER_PASS_20261208.json), [C5 actual replay](gap-audit/evidence/PHASE1_FINAL_C5_REVIEW_20261209.json). |
| M5 reconciliation | [Premerge reconciliation](gap-audit/evidence/PHASE1_PREMERGE_RECONCILIATION_20261208.json); four independent main commits preserved, 81 contiguous migrations and 77 shared migration bytes unchanged. Publication by fast-forward of the reconciled branch, subject to unchanged main head and final pin check. |
| M6 final delivery | This record, [global handoff](PHASE1_GLOBAL_HANDOFF_20261208.md) and [responsibility contract](PHASE1_FINAL_HANDOFF_CONTRACT_20261208.md). |

## Final verified scope

13 fuel-market, 8 policy, 10 electric-mobility, 7 socioeconomic-demand and 4 events/news datasets. 63 catalog records including companions, logical consumers and exclusions; 95 physical table definitions, 1,261 columns, 95 primary keys, 113 foreign keys, 35 unique constraints, 19 explicit indexes in static DDL. Not a live deployed schema census.

151 release assets classified. 129 assets have prior B01 owner byte verification (includes seven redundant delivery parts); 12 Cat4 assets passed actual remote staging; four press archives passed fresh download and verification (three bound to certified manifests, one superseded OP-002). Six other historical backup/evidence assets are metadata-inventoried, not required by the selected load routes. No unnecessary duplication of downloads or facts.

Final C5 owner test: 69,108,998 bytes, 2,486 archive members, 1,893 manifest-bound members, 593 superseded archive-only members; three generated SQL files matched exact certified SHA-256. [Exact original report](gap-audit/evidence/WDS_PHASE1_FINAL_C5_REPORT_20261209-091231.json), SHA-256 `86760f07fbd2054362245911e8140d8d9a06e87fe56a60457e1e16b45c0b129d`; Git blob `1587e1f23c6686685b480bc7a9d7347c4d2ff32b`. Reviewed against the exact route manifest and owner terminal output. No new SQL execution.

## Receiving DB workstream

Start from [the global handoff](PHASE1_GLOBAL_HANDOFF_20261208.md) and [machine-readable index](gap-audit/PHASE1_GLOBAL_HANDOFF_INDEX_20261208.json); do not reopen source collection merely to repeat passed gates. Preserve the existing B03 checkpoints and instance; finish B03F historical MIMIT, C4 and C5 persistent integration, full HICP scope and oil-overlay governance, whole-database validation, capacity, backup and independently tested restore. Build the final clean-checkout Python entry point and prerequisite/GUI/Python-query guides. Do not equate S09 with persistent full integration or historical completeness.

Explicit retained limits: OPEC D19 owner-local originals (certified structured SQL reproducible without them); official press D24 rejected post-S09 item; MIMIT bulk normalization on demand from 94 pinned originals; Cat4 staging not a repeated full raw-native/MASE assembly. Source-constrained coverage and certification masks remain binding. No final database binary or new GitHub release asset is supplied by this handoff. The repository record is the source-workstream delivery.
