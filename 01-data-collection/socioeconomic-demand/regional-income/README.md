# Eurostat disposable income by NUTS2

[Project](../../../README.md) · [Phase 01](../../README.md) · [Socioeconomic Drivers & Fuel Demand](../README.md) · **regional-income**

## Source and purpose

- **Official source:** [Eurostat disposable income by NUTS2](https://ec.europa.eu/eurostat/databrowser/product/page/nama_10r_2hhinc)
- **Original temporal grain:** Annual
- **Role in the study:** Purchasing power and affordability of new EVs by region.

**Current stage:** S03 selected acquisition verified / S04 structural PASS — [R3 audit](../EUROSTAT_MACRO_R3_20261205.md). 276,008 original numeric and 33,292 missing positions, 12,372 native series; 2000–2024 overall. Metadata/code membership and entire matrix verified. Semantic scope, original publication and SQL pending.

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

Eurostat native matrix representation and full exact roundtrip PASS, two byte-identical runs. [S05 evidence](../S05_NATIVE_NORMALIZATION_20261206.md); semantic selection and actual SQL pending. No physical fact count or source closure inferred from compression.


**2026-12-07 latest checkpoint:** Full canonical SQL PASS on 12,372 native series and 276,008 numeric values; geography/vintage rules and S08/S09 remain. See [numbered integration evidence](../CAT4_NUMBERED_FULL_PASS_20261207.md) and [remaining work](../CAT4_REMAINING_CANONICAL_GATE_20261207.md).


[Final incremental SQL and publication PASS; S08 gate](../CAT4_FINAL_INCREMENTAL_PASS_20261208.md): 2702 selected additions (83851 cumulative document positions), 13 new raw originals and three structured exports verified. M1.2 closed for selected scope; M1.3 bounded analytical gate staged; no S09 increment or full-category simultaneous persistence.
