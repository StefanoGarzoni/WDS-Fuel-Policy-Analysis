# Oil stock & import controls — canonical source reuse (2026-12-05)

**Status:** exact reuse mapping verified; Category 4 SQL consumption gate pending. This is an analytical use of an already S09-certified source, not a second acquisition or physical fact store.

| Contract | Value |
| --- | --- |
| Category 4 logical dataset | SOCIOECONOMIC_DEMAND__OIL_STOCK_IMPORT_CONTROLS |
| Actual physical source ID | FUEL_MARKET__OIL_IMPORTS_STOCKS |
| Source data codes | nrg_ti_oilm, nrg_stk_oilm |
| Canonical fact view | wds.v_oil_supply_all_observed |
| Migrations | 017_eurostat_oil_supply.sql, 018_eurostat_oil_supply_view.sql |
| Frozen source vintage | 2026-11-22 |
| Expected original numeric observations | 32,320,255 |
| Additional Category 4 physical facts | 0 |

[Category 1 certificate](../../fuel-market/oil-imports-stocks/CERTIFICATION.md) and [real SQL evidence](../../fuel-market/oil-imports-stocks/processed/sql_integration_evidence.json) reviewed. Existing 017 CHECK constraints explicitly require the original source ID; no additional physical source ID or cloned snapshot is inserted. Category 4 catalog entry remains a logical consumer (candidate until its reuse gate), not a new database source. Import: 24,385,642 observations, 2008-01–2026-10, snapshot c517110aa35957707b66b714f24ffc138976099938bc2c425a8d731e030adf41. Stocks: 7,934,613 observations, 2013-01–2026-10, snapshot 8dac7006fe8b52946dafe1dc94822949d01b7d2ac5d6b131b42b47ac5e419e19. 29,381,646 literal zeros reconstructed losslessly, 25,355,795 missing positions absent from numeric view. Use original `THS_T`, dataset code, stock-flow/partner, product, geography, period, flags and provenance. Do not aggregate parent and child products or partner totals simultaneously. No category-specific copies, conversion or inferred missing zero.

The [read-only SQL check](check_reuse.sql) compares source/dataset/snapshot/unit/period/count/zero census to the certified evidence. Execute against a database containing the certified frozen scope before granting Category 4 S09. It does not insert or update anything. The earlier real SQL certificate remains valid for the source, not evidence that this new check has run.

Current Eurostat import catalogue shows a 2026-12-03 update after the frozen snapshot. Both current oil data codes are included as refresh-only acquisition in the [Eurostat batch](../EUROSTAT_MACRO_BATCH_20261205.md); compare the new hashes and original cells with frozen Category 1, store only novel originals/approved revisions under canonical source identity, never replace old certified bytes. The view and old scope remain authoritative until revised scope is certified.

R1 refresh originals acquired (2026-12-05): imports 24,498,556 numeric positions, stocks 7,972,528, same outer observed dates as frozen baseline. Owner profile; raw hashes independently verified. Counts differ but are not an additive delta. Exact cell diff and metadata pending. See [R2 QA](../eurostat_macro_r2_qa.json).

R3: both current original TSV and SDMX metadata pairs verified; full matrix profiles independently matched owner. Both new hashes differ from frozen Category 1. Numeric net count +112,914 imports and +37,915 stocks, not an exact revision delta. No new physical fact load; exact old/new native-cell comparison and consumer SQL gate pending. [Audit](../EUROSTAT_MACRO_R3_20261205.md).

2026-12-06: exact native-cell revision comparator staged; local 57,676,050 current positions self-compared, old/new actual comparison pending. [Checkpoint](../S05_RECONCILIATION_20261206.md). Existing source frozen.

Real frozen/new comparison completed: 150,829 missing-to-numeric and 693 numeric revisions; 151,522 exact normalized sparse rows. [Review and additive design](../S05_OWNER_REVIEW_20261206.md). Old view remains authoritative until real SQL gate; no duplicate source or overwritten original.
