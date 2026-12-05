# Discrepancy Register — inflation-hicp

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

- HI-A01: Eurostat ECOICOP 2 replaces ECOICOP 1 in January 2026. Historical four monthly flows frozen through 2025; successor prc_hicp_minr back series and current periods distinct by classification/unit/base. No implicit splice, no derived rate inserted as original. Acquisition and overlap audit pending.

- HI-A02: all five original TSVs acquired, metadata HTTP 400; R2 official descendants query. Current successor reaches 2026-11 in owner profile; no semantic splice or final fact count yet.

- HI-A02 resolved: all five metadata responses valid, complete structural matrix audit PASS. HI-A03: diagnostic CP00 vs TOTAL comparison across four countries and common units gives 75/68/78/28 differing study values (each 336 pairs); classification/precision/revision scope distinct; no implicit splice. [R3](../EUROSTAT_MACRO_R3_20261205.md).
