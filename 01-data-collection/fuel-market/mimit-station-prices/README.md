# MIMIT historical station prices

[Project](../../../README.md) · [Phase 01](../../README.md) · [Fuel Market & Petroleum Prices](../README.md) · **mimit-station-prices**

## Source and purpose

- **Official source:** [MIMIT historical station prices](https://www.mimit.gov.it/it/open-data/elenco-dataset/carburanti-archivio-prezzi)
- **Original temporal grain:** Daily snapshots; since 2015
- **Role in the study:** Historical pump-price distribution across stations, provinces, brands and service types.

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [README.md](README.md) | Meaning, provider, columns, pipeline and file navigation |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Data-quality issues, independent evidence, corrections and resolutions |

The common source-directory convention uses `raw/` for immutable snapshots, `processed/` for normalized SQL-ready observations and quality reports, and source-specific Python/SQL scripts for reproducible transformations. Only files relevant to this source are stored here.

## Data fields and processing

**Core fields:** station ID, date/time, fuel, displayed price, self/served flag, geographic identifier.

**Normalization:** Keep source column names, original units, geography and time definition in raw files. Convert into atomic `(source_id, geography, period, entity/product)` keyed observations, explicitly naming derived units. Use real observation and publication dates for time-aligned joins.

**Quality checks:** Detect station ID churn, duplicate snapshots and uneven reporting before computing geographic price aggregates. Document identified discrepancies and independent verification in [DISCREPANCIES.md](DISCREPANCIES.md); apply exact-match, source-backed corrections to processed outputs without rewriting raw data.

## Integration

Historical pump-price distribution across stations, provinces, brands and service types. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).
