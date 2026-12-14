# ISTAT tourism and seasonal demand

[Project](../../../README.md) · [Phase 01](../../README.md) · [Socioeconomic Drivers & Fuel Demand](../README.md) · **tourism-seasonality**

## Source and purpose

- **Official source:** [ISTAT tourism and seasonal demand](https://esploradati.istat.it/)
- **Original temporal grain:** Monthly/annual
- **Role in the study:** Traffic/holiday/tourism seasonality as fuel-demand proxy.

**Current stage:** S09 · Analysis Ready for the explicitly selected and tested scope — [certificate](CERTIFICATION.md). Scoped SQL and analytical proof; final integrated database remains M5.

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [README.md](README.md) | Meaning, provider, columns, pipeline and file navigation |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Data-quality issues, independent evidence, corrections and resolutions |
| [../TRAFFIC_TOURISM_BATCH_20261205.md](../TRAFFIC_TOURISM_BATCH_20261205.md) | Verified source scope, overlap audit and acquisition plan |
| [../collect_traffic_tourism.py](../collect_traffic_tourism.py) | Shared original-source collector and evidence packaging |

The common source-directory convention uses `raw/` for immutable snapshots, `processed/` for normalized SQL-ready observations and quality reports, and source-specific Python/SQL scripts for reproducible transformations. Only files relevant to this source are stored here.

## Data fields and processing

**Core fields:** region, month, visitors/overnights and related seasonal indicator.

**Normalization:** Keep source column names, original units, geography and time definition in raw files. Convert into atomic `(source_id, geography, period, entity/product)` keyed observations, explicitly naming derived units. Use real observation and publication dates for time-aligned joins.

**Quality checks:** Validate source-period coverage, units and identifiers, outlier behavior and consistency before joining with other tables. Document identified discrepancies and independent verification in [DISCREPANCIES.md](DISCREPANCIES.md); apply exact-match, source-backed corrections to processed outputs without rewriting raw data.

## SQL mapping & provenance

| Property | Mapping |
| --- | --- |
| Source ID | `SOCIOECONOMIC_DEMAND__TOURISM_SEASONALITY` ([registry](../../database/source_catalog.csv)) |
| SQL destination | `wds.cat4_euro_*`, `wds.cat4_istat_*`, native numeric views and `wds.cat4_document_objects/cells` |
| Natural record key | Provider, flow, export SHA, all native dimensions/period, or document object/sheet/row/column |
| Proposed fields | region, month, visitors/overnights and related seasonal indicator. |
| Source lineage | `source_id` + `source_snapshot_sha256` identify the reporting provider and raw version |
| Database state | Verified SQL scope ([certificate](CERTIFICATION.md)) |

Keep native reporting units and temporal grain; any aggregation or deflation for cross-source analysis belongs to a documented derived view.

## Integration

Traffic/holiday/tourism seasonality as fuel-demand proxy. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).

[Dataset certificate](CERTIFICATION.md) · [Coverage and validation](../CAT4_S09_CERTIFICATION_20261208.md) · [Analytical database](../../../02.5-database-engineering/README.md)
