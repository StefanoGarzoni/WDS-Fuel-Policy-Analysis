# S09 certification — ISTAT economic controls (2026-12-08)

**Status: S09 — Analysis Ready for the explicitly selected and tested source-native scope.** No permanent DB or unrestricted analytical equivalence claim.

## Certified scope

18 full individual ISTAT scopes, 49,320 equal repeated employment-window bindings retained; 36,074 + 4,306 + 2,337 selected historical positions. 12,969 common quarterly-account keys with exactly equal numeric values (12,615 identical full payloads); 5,634 S08 Italy quarterly GDP-price period matches.

Canonical SQL: 080 and 079; wds.cat4_istat_* and wds.cat4_document_objects/cells. Source/snapshot, full native dimensions and period or physical document coordinate retained. Counts: 18 additional native scopes, 4285171 numeric and 54682 missing native positions; 42717 selected document positions (logical reuse excluded from these additional counts).

## Analytical constraints

Keep flows, SEC95/SEC2010, industrial bases 2005/2010/2015/2021, seasonal adjustment, valuation, units, age and sex distinct. Historical national income is not household disposable income. Pre-1980 hours placeholders and 217 published nonnumeric final macro positions are not numeric facts. S08 cross-source test limited to selected GDP keys; other labour/industry series retain native semantics.

## Explicit gaps / exclusions

207 missing period slots among 108 nonempty selected GDP series, not necessarily missing national GDP totals. Historical nonselected cells and source limits remain explicit.

## Evidence and exact inputs

[Native SQL](../CAT4_REMAINING_BOUNDED_PASS_20261207.md), [document baseline](../CAT4_ROAD_CANONICAL_PASS_20261207.md), [delta](../CAT4_FINAL_INCREMENTAL_PASS_20261208.md). [Shared S08 and publication proof](../CAT4_S09_CERTIFICATION_20261208.md).

Selected structured members: 18 economic native/istat/*.jsonl.gz exports; selected/historical_macro_cells.csv.gz, economic subset of selected/historical_supplement.csv.gz, final selected/macro.json.

[Open raw/structured manifest](../open_publication_20261207.json), [road manifest](../road_publication_20261207.json), [final material manifest](../material_final_publication_20261208.json). Exact source bindings, sizes, SHA and attribution in manifests. Owner verified fresh downloads; reviewer rechecked remote metadata. Retrieve by authenticated gh release download and verify all members. Replay tested source-specific loaders from linked evidence. Integrated GitHub-first adapters, full simultaneous persistence and restore remain M5. Selection retrospective unless actual available-from dates verified; no inferred release dates or causal conclusion from a join. Selected recovery decisions recorded; unresolved material gap searches and category B01–B06 remain open. No bulk rerun without material change.
