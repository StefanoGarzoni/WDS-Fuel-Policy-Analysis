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

## R3 independent audit — 2026-12-03

- FC-A07: 2026 definitive XLSX is test placeholder; retain original, exclude from analysis; use actual preliminary cells after review.
- FC-A08: three exact-byte alias pairs; 2025 same-month October/December, 2023 May/July Tab.11 potential mislabel, no presumed replacement.
- FC-A09: 10 additional 2006/2008 direct URLs found by rescanning frozen indexes; R4 recovery pending.
- FC-A10: three reference URLs yielded identical JavaScript shell; no verified rendered methodology; R4 recapture with distinct names and heading checks.
- FC-A11: older indexes contain sparse selected tables in 2010/2013; determine actual coverage from workbook/table dates. Historic complementary series retain different measures and rights.

See [R3 audit/R4](R3_AUDIT_R4_RECOVERY_20261203.md). No numeric corrections or certification.

## R4 evidence and primary review — 2026-12-03

FC-A09/A10 recovery executed: 34/34 originals and 3/3 rendered references, 715/715 profiles. FC-A08 July 2023 Tab.11 alias proven May by internal date; July remains missing. FC-A12 2022 workbook unit header absent, same-year 2023 comparison header corroborates unit; 13 row35 lubricant values differ (no overwrite). FC-A13 2014 row9 C18/C24 numeric 123/108 without source labels, quarantine. FC-A14 2024 FLUIDO 3/5 cumulative Aug–Nov #VALUE!, retain nonnumeric state. FC-A15 995 primary native keys multiple numeric values; 24 mixed-state keys; no assumed latest value or precision correction. See [R4 candidate](R4_PRIMARY_CANDIDATE_20261203.md). Legacy/history, publication and SQL pending.

## R5 historical HTML and publication — 2026-12-04

FC-A16: Friuli 2003 H1 petrol has consecutive blank/numeric TOTAL rows, four mixed-state keys; keep raw cells, no blank-to-zero or numeric duplication. FC-A17: 288 monthly diagnostic pairs between historic national totals and annual core show large measure/vintage differences, including motor diesel; no automatic equivalence, replacement or aggregate across sources. 192/192 original HTML replays matched and normalized; 72 literal dashes nonnumeric. R4 release upload and fresh owner hash readback PASS; API digests and commit tag independently checked. See [R5](R5_LEGACY_20261204.md). BEN and final SQL pending.

## R6 revision and BEN/history review — 2026-12-04

- FC-A15: all 995 numeric conflicts classified. 982 explicit preliminary/definitive pairs (2017), prefer definitive within native key; preserve both. 13 annual 2022 definitive/definitive lubricant differences remain unresolved. 24 Tab.9 preliminary numeric versus definitive blank keys; no confirmed numeric final.
- FC-A18: BEN Excel 488 printed zero positions may conflate zero, missing, confidential or negligible under source methodology; 93 literal Z positions remain nonnumeric.
- FC-A19: BEN road quantity reports: gasoline 2015 printed overflow; 15 earlier gasoline units unprinted (1998–2012); no inferred unit or replacement.
- FC-A20: external historical UNEM years 2015–2018 are headings only; no data. Distinguish total LPG from autotrazione; external publisher/provider and rights retained. See [R6](R6_RECONCILIATION_20261204.md). All selected outputs reproducible, no SQL certification.

## R7 consolidation — 2026-12-04

- FC-A21: four annual source decimals have 30–31 fractional digits; exact canonical text retained, typed decimal projection only when exact (scale <=18).
- FC-A22: 432 modern cross-family diagnostic pairs; incompatible national and territorial/sector totals must not be merged. Keep separate 864 annual and 459 Tab.9 core references. No auto-extension of one family with the other.
- FC-A23: indexed SISEN preconsuntivi 2026 file list differs from captured actual index; October 2026 external release dated 19 Nov; targeted live probe staged for 2026, July 2023, 2022/23 annual revisions and 1996–2002 historical headings. No inferred missing values or publication dates.
- FC-A24: 980,970 candidates / 1,068,313 physical evidence positions, 1,023 decision rows; all source hashes, coordinates, keys and numeric tokens verified locally. See [R7](R7_CONSOLIDATION_20261204.md). SQL draft not executed; external 213 history positions excluded pending rights/companion identity.

## R8 preliminary delta — 2026-12-04

- FC-A23 resolved within live index scope: ten new official preliminary workbooks Jan–Oct 2026; no November or October territorial bulletin found. 2026 test no longer indexed, original retained; 1996–2002 no selected documents. July 2023 Tab.11 and 2022/23 definitive revisions unchanged by SHA.
- FC-A25: 2,880 bilingual quantity pairs identical; preserve both physical cells, one candidate; percentages remain in originals, not separate quantity facts. Source-estimated # rows flagged.
- FC-A26: 2025 comparison differs from annual definitive for Jan diesel (-3), Feb diesel (-4) and Feb gasoline (-10), all THS_T; no overwrite. 34/60 cumulative diagnostics differ (max 58 THS_T); no recomputed source values.
- FC-A27: petrol and diesel monthly total vs network/extranetwork parts differs in 20/20 comparisons per product; native labels preserved, not certified additive components. [R8 QA](r8_delta_qa.json). Full assembly, publication, external companion review and SQL pending.

## R9 historical disposition and gate — 2026-12-04

- FC-A20: 75 Istat values included under two companion identities, exact PDFs with noncommercial/attribution scope. UNEM 138 values excluded from canonical redistributable scope pending permission; URL/SHA retained. No extension of MASE monthly core from unlike annual measures.
- R8 unresolved source-level differences and BEN quality exclusions retain explicit original/analysis dispositions. R9 SQL gate prepared; 8 local mock/contract tests and Istat exact PDF replay PASS. No actual SQL, cumulative assembly or delta release publication yet. See [R9](R9_SQL_GATE_20261204.md).

- R9 owner gate first attempt: publication/readback PASS; stopped before replay and SQL due to missing runner module in test directory. R2 materializes runner from pinned Git commit; retain original release tag target and cache. Evidence and release pins in [R9 QA](r9_gate_qa.json).

- R9 R2: 8/8 tests and three legacy CSV hashes PASS; generated legacy QA JSON hash mismatch, likely Windows line endings. R3 strict LF canonicalization only if exact frozen QA SHA matches; 11/11 local contract tests PASS; owner replay pending. Failure evidence lacks actual QA bytes; no claim that the cause is conclusively confirmed.

- R9-R3 closure: owner actual CRLF canonical SHA matched; all 11 tests, replay/assembly, first and second exact SQL readback, repeat-zero, rollback and 168 price-demand joins PASS. [S09 certificate](CERTIFICATION.md). Source-level exclusions and unresolved conflicts remain intentionally documented, not erased by SQL success.

- Cross-category UNRAE R6 reported consumption comparison: 114 cells, 76/92 quantity and 15/22 rounded growth matches. Preserve variants and avoid additional Category 4 fact copies. [Audit](../S05_HISTORICAL_TOURISM_UNRAE_20261206.md); original MASE certification unchanged.
