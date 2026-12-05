# Eurostat disposable income by NUTS2

[Project](../../../README.md) · [Phase 01](../../README.md) · [Socioeconomic Drivers & Fuel Demand](../README.md) · **regional-income**

## Source and purpose

- **Official source:** [Eurostat disposable income by NUTS2](https://ec.europa.eu/eurostat/databrowser/product/page/nama_10r_2hhinc)
- **Original temporal grain:** Annual
- **Role in the study:** Purchasing power and affordability of new EVs by region.

**Current stage:** S02 verified / S03 acquisition staged — [Eurostat macro batch](../EUROSTAT_MACRO_BATCH_20261205.md). Catalogue range 2000–2024; all published units, regions, ESA items and direction; actual coverage to be verified. Original TSV acquired, 276,008 numeric positions (owner profile); metadata HTTP 400, R2 recovery staged; full independent profile pending.

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [README.md](README.md) | Meaning, provider, columns, pipeline and file navigation |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Data-quality issues, independent evidence, corrections and resolutions |
| [../collect_eurostat_macro.py](../collect_eurostat_macro.py) | Shared Eurostat original acquisition and structural census |

The common source-directory convention uses `raw/` for immutable snapshots, `processed/` for normalized SQL-ready observations and quality reports, and source-specific Python/SQL scripts for reproducible transformations. Only files relevant to this source are stored here.

## Data fields and processing

**Core fields:** NUTS region, year, household income indicator, denomination/PPS or EUR.

**Normalization:** Keep source column names, original units, geography and time definition in raw files. Convert into atomic `(source_id, geography, period, entity/product)` keyed observations, explicitly naming derived units. Use real observation and publication dates for time-aligned joins.

**Quality checks:** Validate source-period coverage, units and identifiers, outlier behavior and consistency before joining with other tables. Document identified discrepancies and independent verification in [DISCREPANCIES.md](DISCREPANCIES.md); apply exact-match, source-backed corrections to processed outputs without rewriting raw data.

## SQL mapping & provenance

| Property | Mapping |
| --- | --- |
| Source ID | `SOCIOECONOMIC_DEMAND__REGIONAL_INCOME` ([registry](../../database/source_catalog.csv)) |
| SQL destination | `wds.macro_controls` — **candidate**, finalized after S04 profiling |
| Natural record key | source, NUTS region, year and income indicator |
| Proposed fields | NUTS region, year, household income indicator, denomination/PPS or EUR. |
| Source lineage | `source_id` + `source_snapshot_sha256` identify the reporting provider and raw version |
| Database state | **No verified deployment**; see [ER inventory](../../database/ER.md) |

Keep native reporting units and temporal grain; any aggregation or deflation for cross-source analysis belongs to a documented derived view.

## Integration

Purchasing power and affordability of new EVs by region. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).
