# IEA Global EV Data Explorer

[Project](../../../README.md) · [Phase 01](../../README.md) · [Electric Mobility](../README.md) · **global-ev-trends**

## Source and purpose

- **Official source:** [IEA Global EV Data Explorer](https://www.iea.org/data-and-statistics/data-tools/global-ev-data-explorer)
- **Original temporal grain:** Annual, indicators vary
- **Role in the study:** EV sales/stock, charging rollout, energy and oil displacement estimates.

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [README.md](README.md) | Meaning, provider, columns, pipeline and file navigation |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Data-quality issues, independent evidence, corrections and resolutions |

The common source-directory convention uses `raw/` for immutable snapshots, `processed/` for normalized SQL-ready observations and quality reports, and source-specific Python/SQL scripts for reproducible transformations. Only files relevant to this source are stored here.

## Data fields and processing

**Core fields:** country, year, sales/stock, charging indicators and modeled oil displacement.

**Normalization:** Keep source column names, original units, geography and time definition in raw files. Convert into atomic `(source_id, geography, period, entity/product)` keyed observations, explicitly naming derived units. Use real observation and publication dates for time-aligned joins.

**Quality checks:** Validate source-period coverage, units and identifiers, outlier behavior and consistency before joining with other tables. Document identified discrepancies and independent verification in [DISCREPANCIES.md](DISCREPANCIES.md); apply exact-match, source-backed corrections to processed outputs without rewriting raw data.

## SQL mapping & provenance

| Property | Mapping |
| --- | --- |
| Source ID | `ELECTRIC_MOBILITY__GLOBAL_EV_TRENDS` ([registry](../../database/source_catalog.csv)) |
| SQL destination | `wds.ev_registrations + wds.vehicle_fleet` — **candidate**, subject to S04 profiling |
| Natural record key | source, country, year, measurement and vehicle type |
| Proposed fields | country, year, sales/stock, charging indicators and modeled oil displacement. |
| Source lineage | Retain `source_id` and `source_snapshot_sha256` to identify provider and immutable input version |
| Database state | **No verified deployment**; see [ER inventory](../../database/ER.md) |

This source may populate **two separate facts** (registration flows versus fleet stock), with each emitted record and target documented at S04.

## Integration

EV sales/stock, charging rollout, energy and oil displacement estimates. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).
