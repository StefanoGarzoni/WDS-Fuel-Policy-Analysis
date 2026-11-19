# ACI Italian vehicle fleet

[Project](../../../README.md) · [Phase 01](../../README.md) · [Electric Mobility](../README.md) · **aci-fleet**

## Source and purpose

- **Official source:** [ACI Italian vehicle fleet](https://aci.gov.it/attivita-e-progetti/studi-e-ricerche/open-data/)
- **Original temporal grain:** Annual / province
- **Role in the study:** EV fleet stock and vehicle emission classes by geography.

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [README.md](README.md) | Meaning, provider, columns, pipeline and file navigation |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Data-quality issues, independent evidence, corrections and resolutions |

The common source-directory convention uses `raw/` for immutable snapshots, `processed/` for normalized SQL-ready observations and quality reports, and source-specific Python/SQL scripts for reproducible transformations. Only files relevant to this source are stored here.

## Data fields and processing

**Core fields:** year, region/province, fuel type/Euro class and registered vehicle stock.

**Normalization:** Keep source column names, original units, geography and time definition in raw files. Convert into atomic `(source_id, geography, period, entity/product)` keyed observations, explicitly naming derived units. Use real observation and publication dates for time-aligned joins.

**Quality checks:** Validate source-period coverage, units and identifiers, outlier behavior and consistency before joining with other tables. Document identified discrepancies and independent verification in [DISCREPANCIES.md](DISCREPANCIES.md); apply exact-match, source-backed corrections to processed outputs without rewriting raw data.

## SQL mapping & provenance

| Property | Mapping |
| --- | --- |
| Source ID | `ELECTRIC_MOBILITY__ACI_FLEET` ([registry](../../database/source_catalog.csv)) |
| SQL destination | `dbo.vehicle_fleet` — **candidate**, subject to S04 profiling |
| Natural record key | source, territory, year and fuel/emissions class |
| Proposed fields | year, region/province, fuel type/Euro class and registered vehicle stock. |
| Source lineage | Retain `source_id` and `source_snapshot_sha256` to identify provider and immutable input version |
| Database state | **No verified deployment**; see [ER inventory](../../database/ER.md) |

Different sources may share this table while retaining their original metric definitions and source IDs.

## Integration

EV fleet stock and vehicle emission classes by geography. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).
