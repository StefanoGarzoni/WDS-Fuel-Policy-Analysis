# ISTAT activity and employment

[Project](../../../README.md) · [Phase 01](../../README.md) · [Socioeconomic Drivers & Fuel Demand](../README.md) · **economic-controls**

## Source and purpose

- **Official source:** [ISTAT activity and employment](https://esploradati.istat.it/)
- **Original temporal grain:** Monthly/annual by variable
- **Role in the study:** Economic production, employment and activity as price/demand controls.

**Current stage:** S02 verified scope / S03 acquisition staged — [source assessment and overlap audit](S02_ACQUISITION_20261204.md). 17/18 SDMX responses and 9/9 historical documents acquired; 42 original objects independently hash verified. Monthly employment rate data pending (repeat timeout); [partition recovery](recover_istat_employment.py) staged; full profiling and certification pending.

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [README.md](README.md) | Meaning, provider, columns, pipeline and file navigation |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Data-quality issues, independent evidence, corrections and resolutions |
| [S02_ACQUISITION_20261204.md](S02_ACQUISITION_20261204.md) | Source scope, historical coverage and reuse/overlap audit |
| [collect_istat_controls.py](collect_istat_controls.py) | Bounded official SDMX/archive acquisition and evidence collector |

The common source-directory convention uses `raw/` for immutable snapshots, `processed/` for normalized SQL-ready observations and quality reports, and source-specific Python/SQL scripts for reproducible transformations. Only files relevant to this source are stored here.

## Data fields and processing

**Core fields:** region/country, period, economic activity, employment and industrial indicators.

**Normalization:** Keep source column names, original units, geography and time definition in raw files. Convert into atomic `(source_id, geography, period, entity/product)` keyed observations, explicitly naming derived units. Use real observation and publication dates for time-aligned joins.

**Quality checks:** Validate source-period coverage, units and identifiers, outlier behavior and consistency before joining with other tables. Document identified discrepancies and independent verification in [DISCREPANCIES.md](DISCREPANCIES.md); apply exact-match, source-backed corrections to processed outputs without rewriting raw data.

## SQL mapping & provenance

| Property | Mapping |
| --- | --- |
| Source ID | `SOCIOECONOMIC_DEMAND__ECONOMIC_CONTROLS` ([registry](../../database/source_catalog.csv)) |
| SQL destination | `wds.macro_controls` — **candidate**, finalized after S04 profiling |
| Natural record key | source, country/region, period and economic indicator |
| Proposed fields | region/country, period, economic activity, employment and industrial indicators. |
| Source lineage | `source_id` + `source_snapshot_sha256` identify the reporting provider and raw version |
| Database state | **No verified deployment**; see [ER inventory](../../database/ER.md) |

Keep native reporting units and temporal grain; any aggregation or deflation for cross-source analysis belongs to a documented derived view.

## Integration

Economic production, employment and activity as price/demand controls. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).
