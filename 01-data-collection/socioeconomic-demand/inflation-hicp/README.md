# Eurostat harmonised inflation (HICP)

[Project](../../../README.md) · [Phase 01](../../README.md) · [Socioeconomic Drivers & Fuel Demand](../README.md) · **inflation-hicp**

## Source and purpose

- **Official sources:** [archived HICP index](https://ec.europa.eu/eurostat/databrowser/view/prc_hicp_midx/default/table?lang=en), [current ECOICOP 2 HICP](https://ec.europa.eu/eurostat/databrowser/product/view/prc_hicp_minr), [methodology and transition](https://ec.europa.eu/eurostat/web/hicp/information-data)
- **Original temporal grain:** Monthly
- **Role in the study:** General inflation and transport-price context.

**Current stage:** S02 verified / S03 acquisition staged — [Eurostat macro batch](../EUROSTAT_MACRO_BATCH_20261205.md). Acquire archived ECOICOP 1 indices and three monthly rate flows plus current ECOICOP 2 prc_hicp_minr; maintain classification and index bases as separate scopes. All five original TSVs acquired; metadata HTTP 400, R2 recovery staged; full independent profile pending.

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
| SQL destination | `wds.macro_controls` — **candidate**, finalized after S04 profiling |
| Natural record key | source, country, month and HICP measure |
| Proposed fields | country, month, harmonized CPI index/rate and reference base. |
| Source lineage | `source_id` + `source_snapshot_sha256` identify the reporting provider and raw version |
| Database state | **No verified deployment**; see [ER inventory](../../database/ER.md) |

Keep native reporting units and temporal grain; any aggregation or deflation for cross-source analysis belongs to a documented derived view.

## Integration

General inflation and transport-price context. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).
