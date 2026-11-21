# Italian government and EU press releases

[Project](../../../README.md) · [Phase 01](../../README.md) · [Events, News & Geopolitical Shocks](../README.md) · **official-press**

## Source and purpose

- **Official source:** [Italian government and EU press releases](https://www.mimit.gov.it/it/notizie-stampa)
- **Original temporal grain:** Publication date
- **Role in the study:** Announcements, official statements, press conferences, legislative explanations.

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [README.md](README.md) | Meaning, provider, columns, pipeline and file navigation |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Data-quality issues, independent evidence, corrections and resolutions |

The common source-directory convention uses `raw/` for immutable snapshots, `processed/` for normalized SQL-ready observations and quality reports, and source-specific Python/SQL scripts for reproducible transformations. Only files relevant to this source are stored here.

## Data fields and processing

**Core fields:** publisher, published timestamp, policy/market announcement, authoritative URL.

**Normalization:** Keep source column names, original units, geography and time definition in raw files. Convert into atomic `(source_id, geography, period, entity/product)` keyed observations, explicitly naming derived units. Use real observation and publication dates for time-aligned joins.

**Quality checks:** Validate source-period coverage, units and identifiers, outlier behavior and consistency before joining with other tables. Document identified discrepancies and independent verification in [DISCREPANCIES.md](DISCREPANCIES.md); apply exact-match, source-backed corrections to processed outputs without rewriting raw data.

## SQL mapping & provenance

| Property | Mapping |
| --- | --- |
| Source ID | `EVENTS_AND_NEWS__OFFICIAL_PRESS` ([registry](../../database/source_catalog.csv)) |
| SQL destination | `wds.news_events` — **candidate**, finalized after S04 profiling |
| Natural record key | source, publishing institution, primary URL and release timestamp |
| Proposed fields | publisher, published timestamp, policy/market announcement, authoritative URL. |
| Source lineage | Preserve `source_id`, `source_snapshot_sha256`, original URL and source publication time |
| Database state | **No verified deployment**; see [ER inventory](../../database/ER.md) |

Maintain separate publication, real-world event and legal effective dates; never treat duplicate syndicated reports as independent events.

## Integration

Announcements, official statements, press conferences, legislative explanations. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).
