# Discrepancy Register — regional-income

**Audit status: NOT YET COMPLETED.** No claim of zero discrepancies is made merely because this file is empty.

| Issue ID | Source observation / period | Field | Original | Verified replacement | Evidence URL | Status |
| --- | --- | --- | --- | --- | --- | --- |
| — | — | — | — | — | — | Initial placeholder superseded by evidence/dispositions below |

## Resolution protocol
1. Record discrepancies from source reconciliation, duplicate keys, unit/period mismatch, source revisions or invalid values.
2. Distinguish **suspected** from **independently verified**; link dated primary evidence and record exact affected key and original value.
3. Do not alter immutable files in `raw/`. Apply only reviewed, exact-key corrections to derived data via an auditable correction manifest or script.
4. Keep unresolved data clearly flagged; exclude it from affected analysis where necessary.
5. Confirm the fix with a new quality report and regression test.

- RI-A01: catalogue range 2000–2024; actual raw coverage pending. Preserve NUTS classification vintage, ESA income item, direction, unit and total/per-capita distinction; no merging with GDP or other household indicators.

- RI-A02: original TSV acquired, metadata HTTP 400 due to unsupported references=all. R2 official descendants query, no data reload; owner live retry pending.

- RI-A02 resolved: corrected metadata query PASS, full independent matrix and DSD code validation PASS; 276,008 numeric, 33,292 missing. Distinct unit/direction/item/geography preserved. National IT 2000–2024 versus DE/FR/ES 2000–2023. [R3](../EUROSTAT_MACRO_R3_20261205.md).


## S09 disposition — 2026-12-08

B6N/BAL/EUR_HAB national Italy 2019–2024 and DE/FR/ES 2019–2023. Missing seven country-year slots in the selected indicator, no imputation. Keep native units, NA items and geography codes distinct. No NUTS concordance from prefixes; exact material gap and regional crosswalk review remain.

[Certificate](CERTIFICATION.md), [shared evidence](../CAT4_S09_CERTIFICATION_20261208.md). Restrictions on analytical use, not corrections of original values.
