# Post-S09 — Dataset recovery and category closure

**Mandatory after all datasets of a category reach scoped S09, before the next category.** Applies to future categories and the current Category 3 recovery from 2026-12-01. It refines the existing S01–S09 process; does not replace certificates or weaken evidence gates.

| Gate | Work and completion evidence |
| --- | --- |
| P01 | Inspect certified exports, original inventory, source coverage, metric/grain/geography, missing periods, nulls/zeros, physical duplicates and semantic repeats, conflicting vintages, arithmetic and existing discrepancy ledger. Freeze baseline and quantify exact gaps. |
| P02 | Research exact gaps on authoritative sources; plan all compatible acquisitions together, including alternate official paths. One bounded owner acquisition handoff where needed; hash, archive, normalize and reconcile source-backed corrections. Never overwrite original vintage or invent missing values. |
| P03 | Review complementary data against the actual fuel-price, policy, mobility and demand research questions, including useful controls, geographic granularity and comparative series. Separate genuinely new measures from repeated numbers and ancillary content. |
| P04 | Acquire and integrate material additions in one batch wherever possible. If P02/P03 discovery can be combined, use one owner download handoff; avoid incremental micro-downloads. Record candidate, source/URL, coverage, relevance, redundancy/access/cost and explicit include/defer/exclude rationale for each unselected source or group. Preserve available originals. |
| P05 | Reuse existing ER/schema and source IDs first; evaluate any new entity, key, units, timing and lineage. Update dataset README, discrepancy ledger, QA, parent summaries, ER/registry/loaders as affected at each substantial milestone. Test reproducibility, exactness, collisions, source semantics and prior regressions. |
| P06 | One cumulative real SQL handoff per dataset after all selected recovery work. Exact readback, repeat load zero, constraints/rollback, lineage and relevant cross-source joins. If no data/schema changes, perform a bounded final real SQL regression of the certified scope rather than inventing a new S09 increment. Repeat only on failure or material changes. |
| P07 | Review evidence; certify additive S09 only for verified additions, publish originals, manifests, code, QA, updated documentation and proof to GitHub. Mark dataset post-S09 reviewed with explicit remaining source limits. Move to next dataset without waiting for marginal opportunities. |

## Materiality and stop rule

Prioritize actual missing target observations, errors, comparable historical coverage and genuinely useful new variables. Do not equate complete raw-document acquisition with mandatory exhaustive transcription. Retain the 1970-to-latest source-availability policy for relevant measures; preserve earlier authentic records. A repeated chart, peripheral prose, forecast outside scope, paid-only source or very costly low-value extraction may be excluded/deferred with explicit justification, original reference and documented limitations. Never claim unresolved gaps are filled. No silent source correction, extrapolation or treating repetitions as independent samples. High-value unresolved gaps require a bounded source search and documented outcome; no endless re-search absent new evidence.

Owner assistance only for necessary acquisition, actual SQL, unavailable execution environment or material scientific decisions. Use a single consolidated terminal/ZIP handoff, preferably both gap and complementary source acquisition together. Continue autonomous code, QA, Git operations and documentation until the next real owner gate.

## Category close

All datasets have P01–P07 dispositions, outstanding limitations explicitly classified, and parent/child docs, ER and source catalog consistent. Verify GitHub-first retrieval, full relevant replay, integrated SQL build, backup and independent restore per [database contract](database/BUILD_RESTORE.md). No move to next category before these gates; the integrated database release remains distinct from per-dataset SQL checks.
