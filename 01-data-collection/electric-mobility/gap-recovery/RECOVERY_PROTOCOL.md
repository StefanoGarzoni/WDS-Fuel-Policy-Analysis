# Recovery evidence and closure protocol

[Recovery overview](README.md) · [Central discrepancy register](DISCREPANCIES.md) · [Category 1 precedent](../../fuel-market/gap-recovery/README.md).

## Reference model

Category 1 separates [historical search](../../fuel-market/gap-recovery/HISTORICAL_GAP_RECOVERY_20261125.md), [handoff review](../../fuel-market/gap-recovery/RECOVERY_HANDOFF_REVIEW_20261125.md), [extraction completion](../../fuel-market/gap-recovery/EXTRACTION_COMPLETION_20261126.md), [discrepancy register](../../fuel-market/gap-recovery/DISCREPANCIES.md) and final additive SQL review. Its evidenced outcome: 145/161 PDF candidates, 24/26 missing Italian publications recovered, 127 contributing PDFs, 18 without verified target tables, 10,147 added cells, 182 exclusion records, 36 conflicting groups, 16 failed acquisitions. Missing reports are not automatically missing observation months. Original archive retention was verified independently; SQL additive scope separately certified.

## Apply the same structure to each Category 3 recovery

| Gate | Required record |
| --- | --- |
| Research | Exact missing artifact/period/geography/metric/definition; original links, alternatives, reason to try, documented failure or result. Dated search report; source-limited coverage rather than speculative nonexistence. |
| Acquisition review | Requested/final URL, actual retrieval time, status/error, archive/edition identity, hash, length, source rights; count attempted, acquired, failed, unattempted and distinct objects. Preserve original bytes in Git or indexed same-repository Releases. |
| Extraction completion | Actual source locator and original token; per-source expected/observed cells, exact numeric, missing/zero/estimated flags, exclusions/reasons, conflicts and semantic key overlaps. Document unprocessed relevant tables separately from out-of-scope material. Deterministic replay; no invented values. |
| Scientific reconciliation | Source-defined dates, units, geography, class/measure/basis, partial periods and vintages. Compare like-for-like first; separate non-equivalent alternatives, actual vs target, estimated vs exact and publication vs observation. Keep conflicting originals and source dependencies. |
| SQL and certification | Reuse canonical schema where compatible; additive DDL only if needed; source-specific and integrated regression, exact readback, zero second inserts, rollback, lineage and appropriate cross-source checks. Original certificate remains scoped to prior frozen data; new S09 covers only evidenced additions. |
| Documentation closure | Update dataset README, DISCREPANCIES, dated search/handoff/extraction evidence, certificate and parent recovery summary; ER/source catalog only for actual schema changes. Link final code, outputs and original archive manifest. Independently verify remote retrieval. |

## Tracking rules

Use the established per-dataset folders and the category recovery workspace. Keep docs in English and concise: tables, exact counters, links and explicit decisions; detailed enumerations and attempt logs in machine-readable evidence files. Preserve dated historical reports rather than rewriting past states as if they were current. A current README governs current status.

Every recovery report includes: baseline frozen commit and scope; relevant IDs in the dataset and central registers; exact failed paths or source-cell locator; attempt/results inventory; before/after comparable coverage; physical counts and unique semantic keys separately; remaining gaps and exclusions; original/processed SHA-256; code/test references; status and next action. For unavailable source records, keep the known evidence, date and reason; use `open`, `partial recovery`, `source-limited/documented`, `restricted`, `resolved`, or `validated handling` as appropriate. Do not mark as resolved until the specific original or equivalent observation is proven. A documented source limit can remain after scientific closure; it is not a fabricated value or proof that every possible source was searched.

Use separate acquisition, extraction, analysis and integration states. A successful download is not S09. Do not sum publications, physical positions, semantic keys, failed requests and missing months together. Each record has a stable identifier; central register groups related detailed issues rather than duplicating entire ledgers.

## Final category closure

Consolidate a dated recovery summary and outstanding limitations across all ten datasets, analogous to Category 1. Verify parent/child documentation, links, source catalogue, ER, SQL, archived originals, all relevant code and artifacts. Complete integrated database build, backup in GitHub and independent restore. No move to Category 4 before those gates. Current EAFO R3 acquisition is unaffected by this documentation checkpoint.

## Operating refinement — 2026-12-01

The project-wide [Post-S09 P01–P07 protocol](../../POST_S09_RECOVERY.md) is authoritative for sequencing, materiality, batching and stop rules. Existing evidence requirements remain; recover useful missing values and variables, not every repeated label. One consolidated real SQL gate per dataset, unless a failure or material change requires repetition. Document reasons for exclusions and open limitations. Keep integrated build/restore gate unchanged.
