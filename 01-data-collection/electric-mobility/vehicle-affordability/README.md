# IEA EV vehicle prices and affordability

[Project](../../../README.md) · [Phase 01](../../README.md) · [Electric Mobility](../README.md) · **vehicle-affordability**

## Source and purpose

- **Official source:** [IEA EV vehicle prices and affordability](https://www.iea.org/reports/global-ev-outlook-2026)
- **Original temporal grain:** Annual/selected markets
- **Role in the study:** EV versus ICE purchase cost, model availability and battery-cost trends.

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [README.md](README.md) | Meaning, provider, columns, pipeline and file navigation |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Data-quality issues, independent evidence, corrections and resolutions |

The common source-directory convention uses `raw/` for immutable snapshots, `processed/` for normalized SQL-ready observations and quality reports, and source-specific Python/SQL scripts for reproducible transformations. Only files relevant to this source are stored here.

## Data fields and processing

**Core fields:** country, year, price segment, EV/ICE vehicle price and comparative affordability.

**Normalization:** Keep source column names, original units, geography and time definition in raw files. Convert into atomic `(source_id, geography, period, entity/product)` keyed observations, explicitly naming derived units. Use real observation and publication dates for time-aligned joins.

**Quality checks:** Validate source-period coverage, units and identifiers, outlier behavior and consistency before joining with other tables. Document identified discrepancies and independent verification in [DISCREPANCIES.md](DISCREPANCIES.md); apply exact-match, source-backed corrections to processed outputs without rewriting raw data.

## SQL mapping & provenance

| Property | Mapping |
| --- | --- |
| Source ID | `ELECTRIC_MOBILITY__VEHICLE_AFFORDABILITY` ([registry](../../database/source_catalog.csv)) |
| SQL destination | `wds.vehicle_prices` — **candidate**, subject to S04 profiling |
| Natural record key | source, country, year, vehicle segment and price indicator |
| Proposed fields | country, year, price segment, EV/ICE vehicle price and comparative affordability. |
| Source lineage | Retain `source_id` and `source_snapshot_sha256` to identify provider and immutable input version |
| Database state | **No verified deployment**; see [ER inventory](../../database/ER.md) |

Different sources may share this table while retaining their original metric definitions and source IDs.

## Integration

EV versus ICE purchase cost, model availability and battery-cost trends. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).

## Acquired companion inputs (not yet certified)

The [IEA Global EV Trends certificate](../global-ev-trends/CERTIFICATION.md) pins the local original 2026 workbook and API archives. They contain 26,007 CSV price rows and 22,582 workbook price rows (3,425 API-only price-sales keys), excluded from the trend SQL table. The 2020 price series is absent in both formats. Reuse these originals and their hashes for affordability profiling, without duplicating trend facts; additional price sources and historical recovery remain to be assessed. Status remains S02 until the affordability-specific pipeline is evidenced.
