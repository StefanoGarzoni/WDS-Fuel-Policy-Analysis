# S09 certification — Eurostat household income (2026-12-08)

**Status: S09 — Analysis Ready for the explicitly selected and tested source-native scope.** No permanent DB or unrestricted analytical equivalence claim.

## Certified scope

12,372 native series; full canonical scope PASS. 21 B6N/BAL/EUR_HAB national study observations, Italy 6 (2019–2024), DE/FR/ES 5 each (2019–2023); 12 Italy annual period joins with complete 12-month price coverage.

Canonical SQL: 080; wds.cat4_euro_* and wds.v_cat4_euro_numeric_native. Source/snapshot, full native dimensions and period or physical document coordinate retained. Counts: 1 additional native scopes, 276008 numeric and 33292 missing native positions; 0 selected document positions (logical reuse excluded from these additional counts).

## Analytical constraints

Preserve exact native geo/direction/NA item/unit/year. PPS vs EUR, totals vs per capita and gross/net distinct. No NUTS concordance from prefixes, annual-to-monthly broadcast or backfill. National cross-source join verified; regional affordability/EV join still requires explicit geography mapping.

## Explicit gaps / exclusions

2025 absent for IT/DE/FR/ES and 2024 absent for DE/FR/ES in selected national indicator. 2000–2024 overall source coverage, not all series; check official availability in M2.

## Evidence and exact inputs

[Original scope](../EUROSTAT_MACRO_R3_20261205.md), [full SQL](../CAT4_NUMBERED_FULL_PASS_20261207.md). [Shared S08 and publication proof](../CAT4_S09_CERTIFICATION_20261208.md).

Selected structured members: native/eurostat/nama_10r_2hhinc.jsonl.gz and exact data/metadata roots.

[Open raw/structured manifest](../open_publication_20261207.json), [road manifest](../road_publication_20261207.json), [final material manifest](../material_final_publication_20261208.json). Exact source bindings, sizes, SHA and attribution in manifests. Owner verified fresh downloads; reviewer rechecked remote metadata. Retrieve by authenticated gh release download and verify all members. Replay tested source-specific loaders from linked evidence. Integrated GitHub-first adapters, full simultaneous persistence and restore remain M5. Selection retrospective unless actual available-from dates verified; no inferred release dates or causal conclusion from a join. Selected recovery decisions recorded; unresolved material gap searches and category B01–B06 remain open. No bulk rerun without material change.
