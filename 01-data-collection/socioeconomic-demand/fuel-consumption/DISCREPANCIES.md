# Discrepancy Register — fuel-consumption

**Audit status: NOT YET COMPLETED.** No claim of zero discrepancies is made merely because this file is empty.

| Issue ID | Source observation / period | Field | Original | Verified replacement | Evidence URL | Status |
| --- | --- | --- | --- | --- | --- | --- |
| — | — | — | — | — | — | No findings entered; dataset acquisition/QA pending |

## Open acquisition/semantic checks (2026-12-03)

- FC-A01: pre-2003 bulletin index and pre-2002 definitive availability not yet verified; never fill missing history with zero.
- FC-A02: monthly versus cumulative and preliminary versus definitive observations may overlap; preserve native measures and vintages and reconcile before selecting analysis facts.
- FC-A03: provincial boundaries, network/extra-network channels and historical product definitions require real-file profiling. No numeric discrepancy proven yet.
- FC-A04: old HTML bulletin sections and newer Excel revisions require completeness review of rendered indexes and exact payloads. Acquisition runner staged, not live-tested.

## Resolution protocol
1. Record discrepancies from source reconciliation, duplicate keys, unit/period mismatch, source revisions or invalid values.
2. Distinguish **suspected** from **independently verified**; link dated primary evidence and record exact affected key and original value.
3. Do not alter immutable files in `raw/`. Apply only reviewed, exact-key corrections to derived data via an auditable correction manifest or script.
4. Keep unresolved data clearly flagged; exclude it from affected analysis where necessary.
5. Confirm the fix with a new quality report and regression test.

## R1 acquisition failure — 2026-12-03

FC-A05: R1 primary page was captured with loading overlay; 2 filename-template labels were falsely selected. R1 final archive 131 verified originals, 271 failed receipts. Archived 2016–2026 bulletin HTML contains 434 selected distinct URLs, 303 not downloaded. R2 direct-link recovery staged; no inferred replacement data, no S03 closure.

## R2 inventory gate — 2026-12-03

FC-A06: Two real direct HTTP samples passed, but the obsolete 33-document floor stopped acquisition. Actual fully rendered index contains 25 annual documents 2002–2026; preliminary monthly data is linked to bulletin Tav. 9. R3 verifies annual years and reference rather than imposing a fixed count. Bulletin navigation advertises 2003–2026; earlier historical discovery remains open. 133/133 original hashes verified; no inference on numeric coverage or certification.
