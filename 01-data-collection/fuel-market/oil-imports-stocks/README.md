# Eurostat crude/product imports and stocks

[Project](../../../README.md) · [Phase 01](../../README.md) · [Fuel Market & Petroleum Prices](../README.md) · **oil-imports-stocks**

## Source and purpose

- **Official source:** [Eurostat crude/product imports and stocks](https://ec.europa.eu/eurostat/databrowser/product/view/nrg_stk_oilm)
- **Original temporal grain:** Monthly
- **Role in the study:** Inventory dynamics as potential oil-market supply controls; imports by origin via nrg_ti_oilm.

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [README.md](README.md) | Meaning, provider, columns, pipeline and file navigation |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Data-quality issues, independent evidence, corrections and resolutions |

The common source-directory convention uses `raw/` for immutable snapshots, `processed/` for normalized SQL-ready observations and quality reports, and source-specific Python/SQL scripts for reproducible transformations. Only files relevant to this source are stored here.

## Data fields and processing

**Core fields:** country, product, period, import origin/stock category, reported quantity and unit.

**Normalization:** Keep source column names, original units, geography and time definition in raw files. Convert into atomic `(source_id, geography, period, entity/product)` keyed observations, explicitly naming derived units. Use real observation and publication dates for time-aligned joins.

**Quality checks:** Ensure stock and flow measures are not mixed; harmonize mass/volume/energy units and partner-country identifiers. Document identified discrepancies and independent verification in [DISCREPANCIES.md](DISCREPANCIES.md); apply exact-match, source-backed corrections to processed outputs without rewriting raw data.

## Integration

Inventory dynamics as potential oil-market supply controls; imports by origin via nrg_ti_oilm. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).
