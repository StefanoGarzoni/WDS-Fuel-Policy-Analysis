# Motus-E territorial charging reports

[Project](../../../README.md) · [Phase 01](../../README.md) · [Electric Mobility](../README.md) · **motus-e-charging**

## Source and purpose

- **Official source:** [Motus-E territorial charging reports](https://www.motus-e.org/studi_e_ricerche/le-infrastrutture-di-ricarica-a-uso-pubblico-in-italiasettima-edizione/)
- **Original temporal grain:** Annual/report snapshots
- **Role in the study:** Regional and city-level EV charging distribution, coverage and spatial measures.

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [README.md](README.md) | Meaning, provider, columns, pipeline and file navigation |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Data-quality issues, independent evidence, corrections and resolutions |

The common source-directory convention uses `raw/` for immutable snapshots, `processed/` for normalized SQL-ready observations and quality reports, and source-specific Python/SQL scripts for reproducible transformations. Only files relevant to this source are stored here.

## Data fields and processing

**Core fields:** report date, region/municipality, public point count and charger power grouping.

**Normalization:** Keep source column names, original units, geography and time definition in raw files. Convert into atomic `(source_id, geography, period, entity/product)` keyed observations, explicitly naming derived units. Use real observation and publication dates for time-aligned joins.

**Quality checks:** Validate source-period coverage, units and identifiers, outlier behavior and consistency before joining with other tables. Document identified discrepancies and independent verification in [DISCREPANCIES.md](DISCREPANCIES.md); apply exact-match, source-backed corrections to processed outputs without rewriting raw data.

## SQL mapping & provenance

| Property | Mapping |
| --- | --- |
| Source ID | `ELECTRIC_MOBILITY__MOTUS_E_CHARGING` ([registry](../../database/source_catalog.csv)) |
| SQL destination | `dbo.charging_infrastructure` — **candidate**, subject to S04 profiling |
| Natural record key | source, report period, territory and power class |
| Proposed fields | report date, region/municipality, public point count and charger power grouping. |
| Source lineage | Retain `source_id` and `source_snapshot_sha256` to identify provider and immutable input version |
| Database state | **No verified deployment**; see [ER inventory](../../database/ER.md) |

Different sources may share this table while retaining their original metric definitions and source IDs.

## Integration

Regional and city-level EV charging distribution, coverage and spatial measures. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).
