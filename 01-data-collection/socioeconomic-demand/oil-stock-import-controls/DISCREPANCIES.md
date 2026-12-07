# Discrepancy Register — oil-stock-import-controls

**Audit status: NOT YET COMPLETED.** No claim of zero discrepancies is made merely because this file is empty.

| Issue ID | Source observation / period | Field | Original | Verified replacement | Evidence URL | Status |
| --- | --- | --- | --- | --- | --- | --- |
| — | — | — | — | — | — | No findings entered; dataset acquisition/QA pending |

## Resolution protocol
1. Record discrepancies from source reconciliation, duplicate keys, unit/period mismatch, source revisions or invalid values.
2. Distinguish **suspected** from **independently verified**; link dated primary evidence and record exact affected key and original value.
3. Do not alter immutable files in `raw/`. Apply only reviewed, exact-key corrections to derived data via an auditable correction manifest or script.
4. Keep unresolved data clearly flagged; exclude it from affected analysis where necessary.
5. Confirm the fix with a new quality report and regression test.

- OC-A01: exact source reuse mapped to Category 1 017/018; no new source or physical facts. Consumer read-only SQL check staged but unexecuted. OC-A02: current import catalogue update after certified vintage; refresh-only comparison staged for both oil flows, preserve old originals.

- OC-A03: both refresh TSVs acquired; metadata recovery and full old/new exact key/value/flag comparison pending. Frozen certified scope unchanged.

- OC-A03 metadata recovery PASS; all refresh cells structurally verified, exact frozen-source comparison still pending. Net numeric counts not new facts; no duplicate source or new load. [R3](../EUROSTAT_MACRO_R3_20261205.md).

- OC-A04: exact old/new diff runner staged, synthetic transition tests and both new matrices self-check PASS; actual frozen/new difference not yet run. PK of frozen numeric tables is not snapshot-versioned, so revision design must remain additive. [Checkpoint](../S05_RECONCILIATION_20261206.md).

- OC-A04 actual comparison resolved; local sparse normalization and readback PASS. OC-A05: all changes July–October 2026, no study-window changes. 151,522 delta only, selected-vintage/provenance distinction; full real SQL overlay validation still pending. [Review](../S05_OWNER_REVIEW_20261206.md).

[Full bounded effective oil owner gate](../CAT4_OIL_EFFECTIVE_GATE_20261207.md): pinned original 017/018 base, separate complete-pair candidate view, full per-series old/new SHA/count comparison staged (57,676,050 raw positions, 32,471,084 refreshed numeric facts). Core local fixture PASS; actual owner SQL pending. No automatic activation or S09 increment.
