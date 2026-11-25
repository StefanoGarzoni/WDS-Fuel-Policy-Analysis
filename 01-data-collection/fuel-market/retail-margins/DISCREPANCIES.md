# Discrepancy Register — retail-margins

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

## Original handoff QA — 2026-11-24

[Shared CIF MED/retail margin acquisition audit](../refined-wholesale/SOURCE_HANDOFF_AUDIT_20261124.md). Open: missing monthly report vintages (24 HTTP 404), missing FIGISC attachments (2 HTTP 500), older quarterly glossary subtraction order versus newer stated gross-margin formula, incomplete printed chart labels, and partial-year 2024 FIGISC aggregates. Keep separate source/market/service/period identifiers. No S03 or S09 promotion yet.

## Normalization decisions (2026-11-25)

[README review](README.md#normalization-review--2026-11-25): 1,157 original printed margin cells, 427 missing/ambiguous individual chart-label slots (6 monthly, 421 quarterly). Combined monthly coverage has no gaps Jan 2022–Oct 2026 for either fuel. Seven one-cent cross-family differences preserved; no inferred corrections. Earliest glossary subtraction-order inconsistency remains a documented semantic caveat; only published distribution values stored, no recomputation or sign flip. FIGISC service modes and 2024 partial period remain distinct. [Full shared QA](../refined-wholesale/processed/extraction_qa.json). Real isolated SQL passed on 2026-11-25; [S09 certificate](CERTIFICATION.md). Semantic and source-coverage limitations remain documented.

## Historical expansion audit — 2026-11-25

[Shared gap recovery investigation](../refined-wholesale/HISTORICAL_GAP_RECOVERY_20261125.md): additional annual/monthly FIGISC sources and network/service-specific gross versus net-of-biofuel margins require distinct series dimensions. No new original bytes or observations yet; prior frozen S09 scope unchanged.
