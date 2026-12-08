# S09 certification — Eurostat HICP (2026-12-08)

**Status: S09 — Analysis Ready for the explicitly selected and tested source-native scope.** No permanent DB or unrestricted analytical equivalence claim.

## Certified scope

47 exhaustive isolated canonical batches across five complete original matrices (4+5+5+8+25); exact readback/replay and partial activation rejection. Four independently recomputed old/new diagnostics. 44 selected country/unit/all-items series (11 per country) each with 84 months, 3,696 positions; 1,848 Italy monthly price-value pairs. No simultaneous complete HICP persistence claim.

Canonical SQL: 080; wds.cat4_euro_* and wds.v_cat4_euro_numeric_native (complete FULL scopes only). Source/snapshot, full native dimensions and period or physical document coordinate retained. Counts: 5 additional native scopes, 40810752 numeric and 25432592 missing native positions; 0 selected document positions (logical reuse excluded from these additional counts).

## Analytical constraints

CP00 and TOTAL classifications, I96/I05/I15/I25 bases, annual/monthly/12-month-average rates separate. Diagnostic study differences 75/68/78/28 retained. No splice, rebase or sum without separate verified transformation. A single analytical question selects one native flow/unit/base; no release-time inference.

## Explicit gaps / exclusions

No gaps in selected all-items series. Native missing positions remain exact. Complete full-scope HICP persistence/public view census required in M5; transport sub-index concordance and choice of deflator remain downstream.

## Evidence and exact inputs

[Original scope](../EUROSTAT_MACRO_R3_20261205.md), [bounded SQL](../CAT4_REMAINING_BOUNDED_PASS_20261207.md). [Shared S08 and publication proof](../CAT4_S09_CERTIFICATION_20261208.md).

Selected structured members: native/eurostat/prc_hicp_midx, manr, mmor, mv12r, minr JSONL.GZ exports and matching raw data/metadata roots.

[Open raw/structured manifest](../open_publication_20261207.json), [road manifest](../road_publication_20261207.json), [final material manifest](../material_final_publication_20261208.json). Exact source bindings, sizes, SHA and attribution in manifests. Owner verified fresh downloads; reviewer rechecked remote metadata. Retrieve by authenticated gh release download and verify all members. Replay tested source-specific loaders from linked evidence. Integrated GitHub-first adapters, full simultaneous persistence and restore remain M5. Selection retrospective unless actual available-from dates verified; no inferred release dates or causal conclusion from a join. Selected recovery decisions recorded; unresolved material gap searches and category B01–B06 remain open. No bulk rerun without material change.
