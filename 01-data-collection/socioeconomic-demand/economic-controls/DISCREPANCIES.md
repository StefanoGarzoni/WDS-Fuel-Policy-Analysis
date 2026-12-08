# Discrepancy Register — economic-controls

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

## S02 preliminary risks (2026-12-04)

- EC-A01: industrial indices have distinct reference bases; do not concatenate levels without documented rebasing.
- EC-A02: pre-2021 labour-force regulation and current definitions differ. Preserve native scope, not a single joined series.
- EC-A03: SEC95 historical accounts versus current SEC2010 editions; chained volumes not additive, original rounding and missing tokens retained.
- EC-A04: overlapping national GDP/resources/uses/territorial releases must be reconciled by actual native keys and provenance, not simply summed. Official current and historical data bytes pending acquisition; no verified numeric discrepancy claim yet.

- EC-A05: owner self-test WinError 32/267 before acquisition; R2 explicit XML stream ownership and invalid-input file handle regression checks. Local extracted functions tested; Windows retry pending. See [R2 note](S02_ACQUISITION_20261204.md).

- EC-A06: connection interruption recovered via cache; R2 second acquisition 17/18 flows, 9/9 history. Monthly employment rate observations timed out; metadata already present. Exact archive and raw integrity checked, one targeted retry pending. No new numeric discrepancy claim.

- EC-A07: repeated full monthly employment-rate timeout with otherwise intact cache; five nonoverlapping time windows staged, native dimension census verified from actual DSD; delta-only recovery. No complete source scope claim until live responses reviewed.

- EC-A07 resolved for selected acquisition (2026-12-05): all five partition downloads valid, four returned an extra calendar year. Offline actual-period/native-key audit verified 338,420 positions, 49,320 identical repeats, 289,100 unique keys, zero conflicting overlaps and zero internal series gaps. All 59 editions retained; full semantic normalization pending. See [R4](S03_ACQUISITION_R4_20261205.md).

- EC-A08: full selected SDMX structural audit PASS across 17 baseline flows and employment recovery; zero unknown dimension codes and no within-response native-key duplicates. Monolithic execution exceeded reviewer time limit; three complete disjoint reports persisted. Historical XLS profiling and cross-flow equivalence pending. [Audit](S04_NATIVE_AUDIT_20261206.md).

- EC-A09: 12,969 common GDP/resources-uses keys exact numeric equality; 354 current-price note-only differences, both evidence references retained. No generalized inter-flow dedup. EC-A10: historical XLS native profiling staged, full xlrd run pending. [Checkpoint](../S05_RECONCILIATION_20261206.md).

- EC-A10 physical profile resolved (all 9 originals hashed and all physical cells profiled); semantic selection pending. EC-A11: three hours tables 1970–1979 contain 1,110 explicit zero literals outside methodological 1980–2010 scope; preserve originals, exclude from analytical hours, do not extend to other measures. [Review](../S05_OWNER_REVIEW_20261206.md).

- EC-A12: historical GDP 650 cells / 243 primary valuation-year keys; 407 alternate numeric comparisons (12 equal, 395 differences within source precision ranges), preserve alternate values and source coordinates. EC-A13: 246 national labour totals across April/June 2011 equal exactly; no inferred sector equivalence. Native source scopes separate. [S05 checkpoint](../S05_NATIVE_NORMALIZATION_20261206.md).

- EC-A14: selected SDMX native representation PASS; exact employment-window overlap removed from values only, physical references retained. Quarterly GDP common scope remains separately represented until analytical equivalence selection. [Evidence](../S05_ISTAT_NATIVE_20261206.md).

- EC-A15: [historical supplement](../S06_CLOSURE_REVIEW_20261206.md): 4,306 additional expenditure, production and value-added positions. Preserve valuation and classification; no parent/child aggregation or vintage splice. 18 earlier historical numeric tokens exceed exact DECIMAL(38,12) projection, raw values retained; NULL projection is not a missing source observation. Supplement SQL and overall audit pending.


## S09 disposition — 2026-12-08

GDP common 12,969 equal numeric, 354 metadata differences; no automatic merge. Industrial index bases, SEC95/SEC2010, adjustment and native attributes distinct. Preserve pre-1980 hours placeholders and 217 published nonnumeric final macro cells. 207 absent selected quarterly series-period slots; material coverage review M2.

[Certificate](CERTIFICATION.md), [shared evidence](../CAT4_S09_CERTIFICATION_20261208.md). Restrictions on analytical use, not corrections of original values.
