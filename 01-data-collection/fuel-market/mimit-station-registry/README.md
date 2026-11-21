# MIMIT station registry

[Project](../../../README.md) · [Phase 01](../../README.md) · [Fuel Market & Petroleum Prices](../README.md) · **mimit-station-registry**

## Source and purpose

- **Official source:** [MIMIT station registry](https://www.mimit.gov.it/it/open-data/elenco-dataset/carburanti-prezzi-praticati-e-anagrafica-degli-impianti)
- **Original temporal grain:** Daily historical snapshots
- **Role in the study:** Station coordinates, brands, motorway locations and stable identifiers for price joins.

## What this directory contains

| File / folder | Contents |
| --- | --- |
| [README.md](README.md) | Meaning, provider, columns, pipeline and file navigation |
| [DISCREPANCIES.md](DISCREPANCIES.md) | Data-quality issues, independent evidence, corrections and resolutions |

The historical MIMIT [two-feed archive plan](../mimit-station-prices/manifest/archives_2015_2026_planned.csv) includes all **46 quarterly anagrafica archives** from 2015-Q1 through 2026-Q2. The full original archives will be published to GitHub Releases alongside the price archives (one release per year, separate asset names); price and registry data remain separate datasets with distinct source IDs. This is an acquisition **plan**, not completed historical QA or SQL ingestion.

The common source-directory convention uses `raw/` for immutable snapshots, `processed/` for normalized SQL-ready observations and quality reports, and source-specific Python/SQL scripts for reproducible transformations. Only files relevant to this source are stored here.

## Data fields and processing

**Core fields:** station ID, locality and coordinates, brand, road type and metadata-validity date.

**Normalization:** Keep source column names, original units, geography and time definition in raw files. Convert into atomic `(source_id, geography, period, entity/product)` keyed observations, explicitly naming derived units. Use real observation and publication dates for time-aligned joins.

**Quality checks:** Track identifier changes and geocoding errors; use time-valid station attributes for joins. Document identified discrepancies and independent verification in [DISCREPANCIES.md](DISCREPANCIES.md); apply exact-match, source-backed corrections to processed outputs without rewriting raw data.

## SQL mapping & provenance

| Property | Mapping |
| --- | --- |
| Source ID | `FUEL_MARKET__MIMIT_STATION_REGISTRY` — [central source catalog](../../database/source_catalog.csv) |
| SQL destination | `wds.stations` — **Candidate table family; no physical DDL** |
| Natural record key | source, station ID and record-validity interval |
| Data fields | station ID, locality and coordinates, brand, road type and metadata-validity date. |
| Lineage | Record `source_id` and original `source_snapshot_sha256`; the composite key refers to `wds.source_snapshots` |

| Database state | **No executed canonical SQL deployment verified**; [ER inventory](../../database/ER.md) |

Source folders document how their own records map into shared SQL entities. Another source can target the same table without sharing its `source_id` or raw snapshot identity.

## Integration

Station coordinates, brands, motorway locations and stable identifiers for price joins. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).
