# MIT road mobility and ANAS traffic

[Project](../../../README.md) · [Phase 01](../../README.md) · [Socioeconomic Drivers & Fuel Demand](../README.md) · **traffic-activity**

## Source and purpose

- **Official source:** [MIT road mobility and ANAS traffic](https://www.mit.gov.it/)
- **Original temporal grain:** Monthly indicators if available
- **Role in the study:** Road and freight activity, particularly relevant for diesel consumption.

**Current stage:** S02 verified / S03 acquisition staged. MIT observatory, CNIT historic volumes/appendices, ANAS monthly bulletins and November 2015 PANAMA data, Eurostat road freight annual/quarterly. [Batch plan](../TRAFFIC_TOURISM_BATCH_20261205.md); no live acquisition or SQL certification yet.

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [README.md](README.md) | Meaning, provider, columns, pipeline and file navigation |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Data-quality issues, independent evidence, corrections and resolutions |
| [../TRAFFIC_TOURISM_BATCH_20261205.md](../TRAFFIC_TOURISM_BATCH_20261205.md) | Verified source scope, overlap audit and acquisition plan |
| [../collect_traffic_tourism.py](../collect_traffic_tourism.py) | Shared original-source collector and evidence packaging |

The common source-directory convention uses `raw/` for immutable snapshots, `processed/` for normalized SQL-ready observations and quality reports, and source-specific Python/SQL scripts for reproducible transformations. Only files relevant to this source are stored here.

## Data fields and processing

**Core fields:** road/network, vehicle class, period, traffic intensity and/or freight flows.

**Normalization:** Keep source column names, original units, geography and time definition in raw files. Convert into atomic `(source_id, geography, period, entity/product)` keyed observations, explicitly naming derived units. Use real observation and publication dates for time-aligned joins.

**Quality checks:** Validate source-period coverage, units and identifiers, outlier behavior and consistency before joining with other tables. Document identified discrepancies and independent verification in [DISCREPANCIES.md](DISCREPANCIES.md); apply exact-match, source-backed corrections to processed outputs without rewriting raw data.

## SQL mapping & provenance

| Property | Mapping |
| --- | --- |
| Source ID | `SOCIOECONOMIC_DEMAND__TRAFFIC_ACTIVITY` ([registry](../../database/source_catalog.csv)) |
| SQL destination | `wds.transport_activity` — **candidate**, finalized after S04 profiling |
| Natural record key | source, road area, reporting period, vehicle class and traffic metric |
| Proposed fields | road/network, vehicle class, period, traffic intensity and/or freight flows. |
| Source lineage | `source_id` + `source_snapshot_sha256` identify the reporting provider and raw version |
| Database state | **No verified deployment**; see [ER inventory](../../database/ER.md) |

Keep native reporting units and temporal grain; any aggregation or deflation for cross-source analysis belongs to a documented derived view.

## Integration

Road and freight activity, particularly relevant for diesel consumption. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).
