# S09 certification — Eurostat oil supply logical reuse (2026-12-08)

**Status: S09 — Analysis Ready for the explicitly selected and tested source-native scope.** No permanent DB or unrestricted analytical equivalence claim.

## Certified scope

Category 1 original S09: 32,320,255 numeric. Full bounded 67-batch old/new SQL comparison of 57,676,050 physical positions, 150,829 new numeric + 693 changed numeric = 151,522 revision rows, 32,471,084 refreshed numeric positions. Exact replay, rollback, incomplete-pair hiding. No 2019–2025 revision; only July–October 2026 changes.

Canonical SQL: 017/018 and 081; wds.v_oil_supply_all_observed and separate wds.v_cat4_oil_supply_candidate. Source/snapshot, full native dimensions and period or physical document coordinate retained. Counts: 0 additional native scopes, 0 numeric and 0 missing native positions; 0 selected document positions (logical reuse excluded from these additional counts).

## Analytical constraints

Frozen 017/018 authoritative. Candidate 081 overlay not automatically activated, requires complete prior base in final DB. THS_T only, stock/import flows and product/partner totals distinct. Certified for existing-source reuse and tested candidate vintage comparison, not separate causal/price join.

## Explicit gaps / exclusions

Provider begins 2008 (imports) and 2013 (stocks); preserve missing vs true zeros. Full simultaneous baseline+overlay and activation governance M5; do not insert logical consumer as another physical source ID.

## Evidence and exact inputs

[C1 certificate](../../fuel-market/oil-imports-stocks/CERTIFICATION.md), [reuse contract](REUSE_SCOPE_20261205.md), [bounded overlay](../CAT4_OIL_EFFECTIVE_PASS_20261207.md). [Shared S08 and publication proof](../CAT4_S09_CERTIFICATION_20261208.md).

Selected structured members: Frozen C1 originals/structured scope in existing certificate; selected/oil_delta.csv.gz and refreshed roots in open release.

[Open raw/structured manifest](../open_publication_20261207.json), [road manifest](../road_publication_20261207.json), [final material manifest](../material_final_publication_20261208.json). Exact source bindings, sizes, SHA and attribution in manifests. Owner verified fresh downloads; reviewer rechecked remote metadata. Retrieve by authenticated gh release download and verify all members. Replay tested source-specific loaders from linked evidence. Integrated GitHub-first adapters, full simultaneous persistence and restore remain M5. Selection retrospective unless actual available-from dates verified; no inferred release dates or causal conclusion from a join. Selected recovery decisions recorded; unresolved material gap searches and category B01–B06 remain open. No bulk rerun without material change.
