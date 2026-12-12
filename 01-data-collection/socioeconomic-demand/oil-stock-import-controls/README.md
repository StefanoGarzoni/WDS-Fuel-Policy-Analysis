# Eurostat oil stock and import controls

[Project](../../../README.md) · [Phase 01](../../README.md) · [Socioeconomic Drivers & Fuel Demand](../README.md)

**Current stage:** S09 · Analysis Ready for the explicitly selected and tested scope — [certificate](CERTIFICATION.md). Logical reuse only; candidate overlay not activated.

This analytical dataset reuses the already certified [Category 1 oil imports/stocks](../../fuel-market/oil-imports-stocks/README.md). Original sources: [nrg_ti_oilm](https://ec.europa.eu/eurostat/databrowser/product/view/nrg_ti_oilm) and [nrg_stk_oilm](https://ec.europa.eu/eurostat/databrowser/product/view/nrg_stk_oilm). Monthly imported quantities by partner and product, separate stock/flow quantities, THS_T. Canonical physical source ID `FUEL_MARKET__OIL_IMPORTS_STOCKS`; Category 4 logical dataset ID `SOCIOECONOMIC_DEMAND__OIL_STOCK_IMPORT_CONTROLS` is not inserted as another physical source. Read `wds.v_oil_supply_all_observed` (017/018), preserving all native scope/flags/provenance. 32,320,255 certified numeric observations, no additional physical facts. Missing positions remain missing.

[Dataset certificate](CERTIFICATION.md) · [Coverage and validation](../CAT4_S09_CERTIFICATION_20261208.md) · [Analytical database](../../../02.5-database-engineering/README.md)
