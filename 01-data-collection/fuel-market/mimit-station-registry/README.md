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

**Lifecycle: S04 · Profiling (2019 and 2020 source years audited; 39 quarter-pairs remain).** The original MIMIT [dual-feed verified manifest](../mimit-station-prices/manifest/github_release_assets.json) records all **47 quarterly anagrafica archives** (2015-Q1 through 2026-Q3), retained in [GitHub Releases](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/releases) with exact SHA-256 and byte-size checks. The 47 price counterparts have distinct asset names. The real **2019 and 2020 full source years** have been profiled and matched to original prices. The remaining **39 quarter-pairs** have not been profiled yet; no historic registry observations have been normalized or loaded into SQL. The database schema is defined and tested in disposable SQL Server with synthetic records only.

The common source-directory convention uses `raw/` for immutable snapshots, `processed/` for normalized SQL-ready observations and quality reports, and source-specific Python/SQL scripts for reproducible transformations. Only files relevant to this source are stored here.

## Data fields and processing

**Verified 2019-Q1 source fields:** `idImpianto`, `Gestore`, `Bandiera`, `Tipo Impianto`, `Nome Impianto`, `Indirizzo`, `Comune`, `Provincia`, `Latitudine`, `Longitudine`. Source date comes from the daily original CSV filename; there is no independent effective-date or release-time field.

**Normalization:** Keep source column names, original units, geography and time definition in raw files. Convert into atomic `(source_id, geography, period, entity/product)` keyed observations, explicitly naming derived units. Use real observation and publication dates for time-aligned joins.

**Quality checks:** Track identifier changes and geocoding errors; use time-valid station attributes for joins. Document identified discrepancies and independent verification in [DISCREPANCIES.md](DISCREPANCIES.md); apply exact-match, source-backed corrections to processed outputs without rewriting raw data.

## SQL mapping & provenance

| Property | Mapping |
| --- | --- |
| Source ID | `FUEL_MARKET__MIMIT_STATION_REGISTRY` — [central source catalog](../../database/source_catalog.csv) |
| SQL destination | `wds.stations` + `wds.station_registry_snapshots` — **DDL defined and synthetic CI-tested** |
| Natural record key | source, station ID and record-validity interval |
| Data fields | station ID, locality and coordinates, brand, road type and metadata-validity date. |
| Lineage | Record `source_id` and original `source_snapshot_sha256`; the composite key refers to `wds.source_snapshots` |

| Database state | **DDL tested on an isolated SQL Server with synthetic records; real-source rows not loaded**; [ER inventory](../../database/ER.md) |

Source folders document how their own records map into shared SQL entities. Another source can target the same table without sharing its `source_id` or raw snapshot identity.

## S04 — Original 2019 Q1 source profile and temporal joins

Both original MIMIT 2019-Q1 Release archives were independently verified against their SHA-256 manifests before full scanning. The registry archive has SHA-256 `48b50ae74f168d8d3bdb15e981365a70948a06f415c975d70ad45b5cd612ca66` and contains 90 daily CSV files with the same 10-column schema. [Schema evidence](processed/2019_Q1_schema_profile.json) · [Full price–registry source audit](processed/2019_Q1_price_registry_join.json) · [Successful CI](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45047185973).

| Verified 2019 Q1 fact | Result |
| --- | ---: |
| Registry station-day rows | **2,010,651** |
| Unique station IDs in the quarter | **22,976** |
| Registry daily files; missing days | **90; 0** |
| Duplicated station IDs on the same day | **0** |
| Distinct original brand labels | **193** |
| Registry rows with missing/invalid coordinates | **256** |
| Registry coordinates outside a conservative Italian bounding box | **102** |
| Original prices matched on exact date + station ID | **8,395,992 / 8,398,152 (99.974%)** |
| Prices without same-day registry | **2,160**, always retained |

**Temporal rule:** Station manager, brand, municipality, province and coordinates belong to the original daily snapshot, not to a timeless station row. Join prices and registry on the exact same day and `idImpianto`. A SQL LEFT JOIN preserves unmatched prices with NULL attributes, never inferring a location from future snapshots.

## S04 — Full 2019: verified multi-quarter original-source reconciliation

The [yearly QA summary](processed/2019_source_year_summary.json) is reproducible by [summarize_profiled_year.py](summarize_profiled_year.py) and cross-checks all 8 original 2019 archive SHA-256 fingerprints. [Annual automated checks](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45048565289) passed.

| Observed 2019 quantity | Result |
| --- | ---: |
| Daily registry CSV files / station-day observations | **365 / 8,316,189** |
| Daily price CSV files / days containing real measurements | **365 / 363** |
| Real price observations / exact-date registry matches | **34,787,377 / 34,758,291** |
| Price rows without matching same-day station metadata | **29,086** |
| Registry rows with invalid/missing coordinates | **1,071** (station-days, not distinct stations) |
| Registry rows outside conservative Italian coordinate box | **694** (station-days) |

The original price files dated **2019-10-03 and 2019-10-04** contain **metadata only (316 repetitions each)**, despite being present in the archive. They have zero usable source observations, and are flagged without inventing data. From 2019-11-01 an additional group of source price station IDs lacks same-day anagrafica; this is a **referential discrepancy**, not proof of a location or station closure. [Quarterly detail](processed/2019_Q4_price_registry_join.json).
## S04 — 2020 paired-source provenance and quality

The [full 2020 annual QA](processed/2020_source_year_summary.json) links all four actual 2020 price/anagrafica pairs by original file SHA-256, exact station ID and observation date. It checks **36,175,861** source prices, of which **36,044,707** have same-day registry matches; **131,154** remain unmatched. The anagrafica supplies **8,608,524** actual station-day rows.

**Observed original-source issues** (see [DISCREPANCIES.md](DISCREPANCIES.md)): **2020-05-07** appears twice in Q2 anagrafica with one metadata-only and one populated member; the price file for that date contains no usable observations. The **2020-12-25** registry and prices files are both metadata-only. In Q3, **2020-09-09** has two byte-identical populated price TAR members: one observation set is counted, both original copies remain traceable. All 366 calendar dates have physical source files but usable registry data cover **365** days and usable price observations **364** days. Missing observations have not been invented.

The registry sample includes **1,120 station-day rows** with invalid/missing coordinates and **655** outside the conservative Italy coordinate bounding box. These are observation counts, *not* distinct installations or independently verified geolocation errors. This is **source profiling (S04)**, not an executed load of actual source rows into SQL.

## Normalized SQL mapping (S04 design; no real source rows loaded)

| Original field | Canonical destination |
| --- | --- |
| `idImpianto` | `wds.stations.station_id`; `wds.station_registry_snapshots.station_id` |
| Quarter original source SHA-256 | `source_snapshot_sha256` FK to `wds.source_snapshots` |
| Original daily CSV filename and date | `archive_member`, `snapshot_date` |
| `Gestore`, `Bandiera`, `Tipo Impianto` | `source_manager`, `source_brand`, `source_station_type` |
| `Nome Impianto`, `Indirizzo` | `source_station_name`, `source_address` |
| `Comune`, `Provincia` | `source_municipality`, `source_province` |
| `Latitudine`, `Longitudine` | preserve exact `source_latitude/longitude`, derive checked decimal `latitude/longitude`, set `coordinate_anomaly` |

[DDL 008](../../database/schema/008_station_registry_snapshots.sql) · [Exact-day LEFT JOIN view 009](../../database/schema/009_station_price_registry_view.sql) · [Synthetic SQL Server CI](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45047392459). DDL was executed against an ephemeral test instance only. No 2019 source observations have been inserted into SQL.

## Integration

Station coordinates, brands, motorway locations and stable identifiers for price joins. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).
