# ISTAT tourism and seasonal demand

[Project](../../../README.md) · [Phase 01](../../README.md) · [Socioeconomic Drivers & Fuel Demand](../README.md) · **tourism-seasonality**

## Source and purpose

- **Official source:** [ISTAT tourism and seasonal demand](https://esploradati.istat.it/)
- **Original temporal grain:** Monthly/annual
- **Role in the study:** Traffic/holiday/tourism seasonality as fuel-demand proxy.

**Current stage:** S03 selected statistical acquisition complete / S04 statistical structural PASS. Five ISTAT and three Eurostat flows; exact ISTAT native overlap reconciled, Eurostat national/regional diagnostic differences documented. Historical document review, semantic cross-provider mapping, publication and SQL pending. [R3](../TRAFFIC_TOURISM_R3_20261206.md).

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
| SQL destination | `wds.tourism_activity` — **candidate**, finalized after S04 profiling |
| Natural record key | source, territory, month and tourism metric |
| Proposed fields | region, month, visitors/overnights and related seasonal indicator. |
| Source lineage | `source_id` + `source_snapshot_sha256` identify the reporting provider and raw version |
| Database state | **No verified deployment**; see [ER inventory](../../database/ER.md) |

Keep native reporting units and temporal grain; any aggregation or deflation for cross-source analysis belongs to a documented derived view.

## Integration

Traffic/holiday/tourism seasonality as fuel-demand proxy. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).

[Historical workbook profiler](../S05_RECONCILIATION_20261206.md) staged: 104 tourism workbooks, two XLSX profiled locally, BIFF8 pending; physical cell count not tourism facts.

Historical physical profile complete: 104 original workbooks, 457 sheets, 234,325 nonempty cells. [Review](../S05_OWNER_REVIEW_20261206.md); semantic scope and historical figure units still pending.

Eurostat native matrix representation and full exact roundtrip PASS, two byte-identical runs. [S05 evidence](../S05_NATIVE_NORMALIZATION_20261206.md); semantic selection and actual SQL pending. No physical fact count or source closure inferred from compression.

[Five ISTAT flow native normalization](../S05_ISTAT_NATIVE_20261206.md) PASS: 625,547 scoped native keys, 484,554 equal repeats with preserved response bindings. Historical and cross-provider semantics/SQL pending.
