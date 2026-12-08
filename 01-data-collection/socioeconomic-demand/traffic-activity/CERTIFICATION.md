# S09 certification — Eurostat and MIT road traffic (2026-12-08)

**Status: S09 — Analysis Ready for the explicitly selected and tested source-native scope.** No permanent DB or unrestricted analytical equivalence claim.

## Certified scope

Full annual and quarterly freight matrices (67,673 and 267,171 numeric). 260 MIT summary + 1,131 rights-filtered supplementary cells + 210 final printed positions (166 quarter, 44 YTD); eight unit conflicts and 16 stock-context cells excluded from candidate view. 966 annual and 3,624 quarterly Italy period joins.

Canonical SQL: 080 and 079; wds.cat4_euro_* and wds.cat4_document_objects/cells. Source/snapshot, full native dimensions and period or physical document coordinate retained. Counts: 2 additional native scopes, 334844 numeric and 290548 missing native positions; 1601 selected document positions (logical reuse excluded from these additional counts).

## Analytical constraints

Freight tonnes, tonne-km, vehicle-km, TGM, IMR, counts and percentage changes not interchangeable. Quarter/YTD, benchmark, network, class and vintages separate. Preserve six later report differences and 17 summary comparison-key disagreements; no arbitrary replacement. Some raster summary units unresolved; never use as a level.

## Explicit gaps / exclusions

120 absent quarterly slots among 69 nonempty IT freight series; earlier 2020–2021 MIT coverage not claimed complete. Nine ANAS/two CNIT rights holds, 326 derived historic road positions and third-party AISCAT annexes excluded from certified publication. No inferred graph heights.

## Evidence and exact inputs

[Native SQL](../CAT4_NUMBERED_FULL_PASS_20261207.md), [road SQL](../CAT4_ROAD_CANONICAL_PASS_20261207.md), [delta](../CAT4_FINAL_INCREMENTAL_PASS_20261208.md). [Shared S08 and publication proof](../CAT4_S09_CERTIFICATION_20261208.md).

Selected structured members: native/eurostat/road_go_ta_tott.jsonl.gz, road_go_tq_tott.jsonl.gz; selected/mit_road_summary.csv, selected/road_supplement.csv.gz and final selected/road.json.

[Open raw/structured manifest](../open_publication_20261207.json), [road manifest](../road_publication_20261207.json), [final material manifest](../material_final_publication_20261208.json). Exact source bindings, sizes, SHA and attribution in manifests. Owner verified fresh downloads; reviewer rechecked remote metadata. Retrieve by authenticated gh release download and verify all members. Replay tested source-specific loaders from linked evidence. Integrated GitHub-first adapters, full simultaneous persistence and restore remain M5. Selection retrospective unless actual available-from dates verified; no inferred release dates or causal conclusion from a join. Selected recovery decisions recorded; unresolved material gap searches and category B01–B06 remain open. No bulk rerun without material change.

## S09 additive mileage — 2026-12-08

Three ISTAT original/revised workbooks, 48 tables, 4753 document positions (4559 numeric, 194 explicit nonnumeric), 52 generic candidate positions; 3 snapshots and one companion source identity. SQL 001/079 scratch exact readback, repeat-zero, conflict rollback PASS; existing certified traffic scope unchanged. 6354 total documentary positions including prior 1601, not independently additive observations. No new DDL. Keep MIT 8 scale holds, primary ISTAT correct original and distinct editions. See [review](../../gap-audit/M2_MILEAGE_OWNER_PASS_20261208.md), [release manifest](../../gap-audit/mileage_publication_20261208.json), [SQL QA](../../gap-audit/mileage_sql_20261208.json). This does not certify full integrated database persistence.
