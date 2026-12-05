# Discrepancy Register — tourism-seasonality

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

- TS-A01: ISTAT metadata documents 2025 accommodation-scope discontinuity; no naive time splice. TS-A02: ISTAT/Eurostat may share underlying Italian survey; keep native provider/edition evidence and reconcile authority in S05, never sum duplicates. Historic annual vs monthly data, residence, geography and accommodation categories distinct. Source bytes pending. See [batch](../TRAFFIC_TOURISM_BATCH_20261205.md).
