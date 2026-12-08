# S09 certification — ISTAT and Eurostat tourism (2026-12-08)

**Status: S09 — Analysis Ready for the explicitly selected and tested source-native scope.** No permanent DB or unrestricted analytical equivalence claim.

## Certified scope

Three full Eurostat and one full ISTAT scope. 1,174 + 38,204 + 155 historical/editorial positions. 1,008/1,008 exact national provider pairs (12 series × 84 months), 168 actual monthly price-to-national-nights joins. 585 different numeric pairs and 912 missing-either pairs outside study window.

Canonical SQL: 080 and 079; wds.cat4_euro_*, wds.cat4_istat_* and wds.cat4_document_objects/cells. Source/snapshot, full native dimensions and period or physical document coordinate retained. Counts: 4 additional native scopes, 1815966 numeric and 1549267 missing native positions; 39533 selected document positions (logical reuse excluded from these additional counts).

## Analytical constraints

ISTAT primary for 12 explicitly tested Italy study keys only, Eurostat reference. No provider sum, blanket equivalence or sum of rates. Preserve 2025 scope break, 481m comparable vs 535m expanded totals; no historical splice. Platform nights and shares separate; regional native year+month and geography versions retained.

## Explicit gaps / exclusions

1939–1955 historical editorial blanks, provider variation outside mapped scope; 419 detailed pre-study sheets deferred, not claimed extracted or redundant. Material residual historical coverage subject to M2.

## Evidence and exact inputs

[Historical review](../S05_HISTORICAL_TOURISM_UNRAE_20261206.md), [SQL provider join](../CAT4_NUMBERED_FULL_PASS_20261207.md), [delta](../CAT4_FINAL_INCREMENTAL_PASS_20261208.md). [Shared S08 and publication proof](../CAT4_S09_CERTIFICATION_20261208.md).

Selected structured members: native/istat/tourism.jsonl.gz, native/eurostat/tour_occ_arm, nim, nin2m JSONL.GZ; selected/historical_tourism.csv.gz, tourism subset of historical_supplement.csv.gz and final selected/tourism.json.

[Open raw/structured manifest](../open_publication_20261207.json), [road manifest](../road_publication_20261207.json), [final material manifest](../material_final_publication_20261208.json). Exact source bindings, sizes, SHA and attribution in manifests. Owner verified fresh downloads; reviewer rechecked remote metadata. Retrieve by authenticated gh release download and verify all members. Replay tested source-specific loaders from linked evidence. Integrated GitHub-first adapters, full simultaneous persistence and restore remain M5. Selection retrospective unless actual available-from dates verified; no inferred release dates or causal conclusion from a join. Selected recovery decisions recorded; unresolved material gap searches and category B01–B06 remain open. No bulk rerun without material change.
