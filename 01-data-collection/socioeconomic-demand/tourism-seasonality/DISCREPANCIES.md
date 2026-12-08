# Discrepancy Register — tourism-seasonality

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

- TS-A01: ISTAT metadata documents 2025 accommodation-scope discontinuity; no naive time splice. TS-A02: ISTAT/Eurostat may share underlying Italian survey; keep native provider/edition evidence and reconcile authority in S05, never sum duplicates. Historic annual vs monthly data, residence, geography and accommodation categories distinct. Source bytes pending. See [batch](../TRAFFIC_TOURISM_BATCH_20261205.md).

- TS-A03: five ISTAT XMLs share exact native observations; 484,554 repeated positions identical in values and attributes, no conflicts. Actual FREQ includes A and M even for nominally annual/monthly flows. TS-A04: regional Eurostat native annual axis plus month dimension, R2 exact DSD validator staged; historic index unavailable, actual 2026 historical XLSX acquired. [Audit](../TRAFFIC_TOURISM_R2_20261205.md).

- TS-A04 regional data recovery resolved, all three Eurostat matrices verified. Historical index/PDF failures persist; document limitations retained. TS-A05: national/regional nights 864 comparable keys, 189 differing numeric; preserve native unit and month/annual aggregate scope, select authority before analytical joins. [R3](../TRAFFIC_TOURISM_R3_20261206.md).

- TS-A05: historical 104-workbook inventory verified; actual 2 XLSX physical profile PASS, 102 tourism XLS pending xlrd. Preserve workbook/sheet/cell and original formats; no conversion into inferred facts. [Checkpoint](../S05_RECONCILIATION_20261206.md).

- TS-A05 physical profile resolved; all 104 original workbook hashes matched, complete owner physical-cell census. Figure 1 title/workbook numeric scale still pending explicit reconciliation, no guessed unit conversion. [Review](../S05_OWNER_REVIEW_20261206.md).

- TS-A06: exact native duplicate normalization complete (484,554 repeats, including 149 missing), all five physical responses reconstructed. Same DSD and complete native payload equality required; cross-provider equivalence not assumed. [Evidence](../S05_ISTAT_NATIVE_20261206.md).

- TS-A06: national Italy monthly comparison across 12 precisely scoped ISTAT/Eurostat series, 5,292 pairs, 1,008/1,008 study values equal; outside study 585 numeric differences and 912 missing-either positions. Retain flags, attributes and both provenance bindings; no blanket merge or 2025 scope splice. [Review](../S05_TOURISM_PROVIDER_20261206.md).

- TS-A07: selected historical workbook count scale reconciled to thousands of nights using original PDF page 1 anchors; derived count conversion retains original numeric token. 68 absent positions, 2025 comparable scope distinct. 90 national historical table comparisons exact. [Review](../S05_HISTORICAL_TOURISM_UNRAE_20261206.md).

- TS-A08: [historical supplement](../S06_CLOSURE_REVIEW_20261206.md): 38,204 additional reported positions; 288 national cross-table comparisons and 12,328 numeric accommodation sums exact, eight nonnumeric cases retained. March 2009 layout handled explicitly; geography includes totals, not only provinces. Occupancy scope unresolved; keep separate until verified. Supplement SQL and overall audit pending.


## S09 disposition — 2026-12-08

12 exact national provider mappings only (1008 equal study values); 585 different and 912 missing-either pairs outside study retained, no provider sum. 2025 scope break, historical 1939–1955 blanks, platform nights distinct from total nights; pre-study detailed sheets deferred not assumed duplicate. No imputation.

[Certificate](CERTIFICATION.md), [shared evidence](../CAT4_S09_CERTIFICATION_20261208.md). Restrictions on analytical use, not corrections of original values.
