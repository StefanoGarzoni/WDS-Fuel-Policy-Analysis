# Eurostat harmonised inflation (HICP)

[Project](../../../README.md) · [Phase 01](../../README.md) · [Socioeconomic Drivers & Fuel Demand](../README.md) · **inflation-hicp**

## Source and purpose

- **Official sources:** [archived HICP index](https://ec.europa.eu/eurostat/databrowser/view/prc_hicp_midx/default/table?lang=en), [current ECOICOP 2 HICP](https://ec.europa.eu/eurostat/databrowser/product/view/prc_hicp_minr), [methodology and transition](https://ec.europa.eu/eurostat/web/hicp/information-data)
- **Original temporal grain:** Monthly
- **Role in the study:** General inflation and transport-price context.

**Current stage:** S09 · Analysis Ready for the explicitly selected and tested scope — [certificate](CERTIFICATION.md). Full isolated batch coverage; simultaneous complete HICP persistence remains M5.

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [README.md](README.md) | Meaning, provider, columns, pipeline and file navigation |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Data-quality issues, independent evidence, corrections and resolutions |
| [../collect_eurostat_macro.py](../collect_eurostat_macro.py) | Shared Eurostat original acquisition and structural census |

The common source-directory convention uses `raw/` for immutable snapshots, `processed/` for normalized SQL-ready observations and quality reports, and source-specific Python/SQL scripts for reproducible transformations. Only files relevant to this source are stored here.

## Data fields and processing

**Core fields:** country, month, harmonized CPI index/rate and reference base.

**Normalization:** Keep source column names, original units, geography and time definition in raw files. Convert into atomic `(source_id, geography, period, entity/product)` keyed observations, explicitly naming derived units. Use real observation and publication dates for time-aligned joins.

**Quality checks:** Validate source-period coverage, units and identifiers, outlier behavior and consistency before joining with other tables. Document identified discrepancies and independent verification in [DISCREPANCIES.md](DISCREPANCIES.md); apply exact-match, source-backed corrections to processed outputs without rewriting raw data.

## SQL mapping & provenance

| Property | Mapping |
| --- | --- |
| Source ID | `SOCIOECONOMIC_DEMAND__INFLATION_HICP` ([registry](../../database/source_catalog.csv)) |
| SQL destination | `wds.cat4_euro_*` and `wds.v_cat4_euro_numeric_native` |
| Natural record key | Provider, flow, export SHA, exact native frequency/unit/classification/geography and month |
| Proposed fields | country, month, harmonized CPI index/rate and reference base. |
| Source lineage | `source_id` + `source_snapshot_sha256` identify the reporting provider and raw version |
| Database state | Verified SQL scope ([certificate](CERTIFICATION.md)) |

Keep native reporting units and temporal grain; any aggregation or deflation for cross-source analysis belongs to a documented derived view.

## Integration

General inflation and transport-price context. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).

[Dataset certificate](CERTIFICATION.md) · [Coverage and validation](../CAT4_S09_CERTIFICATION_20261208.md) · [Analytical database](../../../02.5-database-engineering/README.md)
