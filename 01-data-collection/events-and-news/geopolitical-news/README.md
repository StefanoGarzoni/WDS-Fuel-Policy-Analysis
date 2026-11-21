# Geopolitical event registry

[Project](../../../README.md) · [Phase 01](../../README.md) · [Events, News & Geopolitical Shocks](../README.md) · **geopolitical-news**

## Source and purpose

- **Official source:** [Geopolitical event registry](https://www.consilium.europa.eu/en/policies/sanctions-against-russia/timeline-sanctions-against-russia/)
- **Original temporal grain:** Event-based
- **Role in the study:** Sanctions, supply disruptions and international events around price shocks.

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [README.md](README.md) | Meaning, provider, columns, pipeline and file navigation |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Data-quality issues, independent evidence, corrections and resolutions |

The common source-directory convention uses `raw/` for immutable snapshots, `processed/` for normalized SQL-ready observations and quality reports, and source-specific Python/SQL scripts for reproducible transformations. Only files relevant to this source are stored here.

## Data fields and processing

**Core fields:** event ID, published/event timestamp, geopolitical category, verified source.

**Normalization:** Keep source column names, original units, geography and time definition in raw files. Convert into atomic `(source_id, geography, period, entity/product)` keyed observations, explicitly naming derived units. Use real observation and publication dates for time-aligned joins.

**Quality checks:** Validate source-period coverage, units and identifiers, outlier behavior and consistency before joining with other tables. Document identified discrepancies and independent verification in [DISCREPANCIES.md](DISCREPANCIES.md); apply exact-match, source-backed corrections to processed outputs without rewriting raw data.

## SQL mapping & provenance

| Property | Mapping |
| --- | --- |
| Source ID | `EVENTS_AND_NEWS__GEOPOLITICAL_NEWS` ([registry](../../database/source_catalog.csv)) |
| SQL destination | `wds.news_events` — **candidate**, finalized after S04 profiling |
| Natural record key | source, event ID, original publication and event date |
| Proposed fields | event ID, published/event timestamp, geopolitical category, verified source. |
| Source lineage | Preserve `source_id`, `source_snapshot_sha256`, original URL and source publication time |
| Database state | **No verified deployment**; see [ER inventory](../../database/ER.md) |

Maintain separate publication, real-world event and legal effective dates; never treat duplicate syndicated reports as independent events.

## Integration

Sanctions, supply disruptions and international events around price shocks. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).
