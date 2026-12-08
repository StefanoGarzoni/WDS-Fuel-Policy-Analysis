# Eurostat oil stock and import controls

[Project](../../../README.md) · [Phase 01](../../README.md) · [Socioeconomic Drivers & Fuel Demand](../README.md)

**Current stage:** S09 · Analysis Ready for the explicitly selected and tested scope — [certificate](CERTIFICATION.md). Earlier checkpoints below are historical. Logical reuse only; candidate overlay not activated.

This analytical dataset reuses the already certified [Category 1 oil imports/stocks](../../fuel-market/oil-imports-stocks/README.md). Original sources: [nrg_ti_oilm](https://ec.europa.eu/eurostat/databrowser/product/view/nrg_ti_oilm) and [nrg_stk_oilm](https://ec.europa.eu/eurostat/databrowser/product/view/nrg_stk_oilm). Monthly imported quantities by partner and product, separate stock/flow quantities, THS_T. Canonical physical source ID `FUEL_MARKET__OIL_IMPORTS_STOCKS`; Category 4 logical dataset ID `SOCIOECONOMIC_DEMAND__OIL_STOCK_IMPORT_CONTROLS` is not inserted as another physical source. Read `wds.v_oil_supply_all_observed` (017/018), preserving all native scope/flags/provenance. 32,320,255 certified numeric observations, no additional physical facts. Missing positions remain missing. Current snapshot refresh-only comparison staged in [Eurostat batch](../EUROSTAT_MACRO_BATCH_20261205.md); no duplicated source or migration. No permanent deployment or Category 4 SQL certification yet.

[Revision comparator and owner gate](../S05_RECONCILIATION_20261206.md): exact actual current-matrix self-check PASS, real frozen/new diff pending; do not overwrite 017/018 or create category 4 copy.

**Revision checkpoint:** [151,522 sparse delta rows normalized](../S05_OWNER_REVIEW_20261206.md); 150,829 additions, 693 changed values; real old/new owner gate and local normalization PASS. Canonical frozen source unchanged, real SQL overlay and reuse consumer gate pending.

[Full bounded effective oil owner gate](../CAT4_OIL_EFFECTIVE_GATE_20261207.md): pinned original 017/018 base, separate complete-pair candidate view, full per-series old/new SHA/count comparison staged (57,676,050 raw positions, 32,471,084 refreshed numeric facts). Core local fixture PASS; actual owner SQL pending. No automatic activation or S09 increment.


**2026-12-07 latest checkpoint:** Full bounded oil effective overlay and numbered migration integration PASS; no automatic activation, S09/P01–P07 remaining. See [numbered integration evidence](../CAT4_NUMBERED_FULL_PASS_20261207.md) and [remaining work](../CAT4_REMAINING_CANONICAL_GATE_20261207.md).


[Final incremental SQL and publication PASS; S08 gate](../CAT4_FINAL_INCREMENTAL_PASS_20261208.md): 2702 selected additions (83851 cumulative document positions), 13 new raw originals and three structured exports verified. M1.2 closed for selected scope; M1.3 bounded analytical gate staged; no S09 increment or full-category simultaneous persistence.


**2026-12-08 latest checkpoint:** [S09 certificate](CERTIFICATION.md) supersedes previous pending stage labels; [global gap audit](../../gap-audit/M2_BASELINE_20261208.md) started. Full DB validation and any selected future recovery remain separate.
