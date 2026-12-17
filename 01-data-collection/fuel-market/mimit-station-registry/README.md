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

**Lifecycle: S09 · Analysis Ready** for the source-frozen original MIMIT 2015-Q1–2026-Q3 registry. See [full S09 certification](CERTIFICATION.md) and [47-quarter machine-readable SQL evidence](processed/2015_2026_historical_registry_s09_evidence.json). All **94,610,645** original registry source rows reconcile into **94,609,790** unique SQL-verified station-day observations plus 855 byte-identical source duplicates. All 30,008 original field-width defects were recovered with source-keyed audited rules (zero quarantines). SQL Server 2022 tests verified 47 full original quarters, second imports with zero new rows, intentional corruption/rollback, genuine original price-to-registry same-day joins and two authentic adjacent-quarter cohabitation tests. Source date gaps, questionable coordinates and missing same-day price metadata remain unfilled. These tests ran in isolated CI databases, not a permanent WDS database. The separate historical station-price series is independently [S09](../mimit-station-prices/CERTIFICATION.md), with all 47 original price quarters verified.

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
| Natural record key | source ID + actual daily snapshot date + station ID; no invented validity periods |
| Data fields | station ID, locality and coordinates, brand, road type and metadata-validity date. |
| Lineage | Record `source_id` and original `source_snapshot_sha256`; the composite key refers to `wds.source_snapshots` |

| Database state | **47 complete original registry quarters verified in real SQL Server 2022 CI**; 94,609,790 unique source-accurate station/day facts, real repeat-load and corruption rollback; no permanent SQL deployment; [ER inventory](../../database/ER.md) |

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

## S04 — 2019–2025 verified original registry source coverage

[Core study QA](processed/2019_2025_research_window_source_QA.json) reconciles all 28 source pairs against GitHub Release SHA-256s and seven annual summaries. **58,441,161** original registry CSV lines were encountered; **58,428,233** have the expected column count and numeric station ID. Exactly **12,928** original lines have malformed CSV field counts (not repaired); these occur in 2022 (**4,067**), 2023 (**6,669**), 2024 (**1,462**) and 2025 (**730**). Source-forensic reports retain affected original dates, line numbers and a bounded number of examples.

Common [malformed anagrafica examples](processed/2022_Q2_anagrafica_original_forensics.json) include unescaped semicolons inside the original `Indirizzo` text (notably the HTML entity `&#039;`); other cases insert an extra empty field. All these source-width defects were subsequently recovered by auditable [S05 rules](s05_validate_recovery.py), checked against the original SHA-pinned archives over all 47 quarters. No original TAR was rewritten; extra empty-field corrections are recorded in the source anomaly ledger.

The price-to-station exact-day match rate across **239,893,681** parseable price observations is **99.70547%**; **706,554** price rows have no same-day registry. They remain in the source-aware LEFT JOIN with missing geographic attributes. The additional **19 quarter-pairs are now also fully source-profiled and normalized** (47/47 historical quarters). The source SQL Server pilot and the complete **47-quarter original-source SQL test suite passed**; [S09 certificate](CERTIFICATION.md).

## Normalized SQL mapping (S09 original-source SQL verified)

| Original field | Canonical destination |
| --- | --- |
| `idImpianto` | `wds.stations.station_id`; `wds.station_registry_snapshots.station_id` |
| Quarter original source SHA-256 | `source_snapshot_sha256` FK to `wds.source_snapshots` |
| Original daily CSV filename and date | `archive_member`, `snapshot_date` |
| `Gestore`, `Bandiera`, `Tipo Impianto` | `source_manager`, `source_brand`, `source_station_type` |
| `Nome Impianto`, `Indirizzo` | `source_station_name`, `source_address` |
| `Comune`, `Provincia` | `source_municipality`, `source_province` |
| `Latitudine`, `Longitudine` | preserve exact `source_latitude/longitude`, derive checked decimal `latitude/longitude`, set `coordinate_anomaly` |

[DDL 008](../../database/schema/008_station_registry_snapshots.sql) · [Exact-day LEFT JOIN view 009](../../database/schema/009_station_price_registry_view.sql) · [Synthetic SQL Server CI](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45047392459). DDL was executed against an ephemeral test instance only. All 47 full historical MIMIT registry quarters have been loaded and verified in isolated SQL Server 2022 CI; no permanent WDS SQL database is claimed.

## Integration

Station coordinates, brands, motorway locations and stable identifiers for price joins. The integrated analysis joins this source to complementary datasets only through compatible geographical, product and temporal keys. For database transformations and shared conventions, see [Phase 01 data contract](../../README.md).

## Archived GitHub Actions workflows

[Workflows (`workflows/`)](workflows/) contains the original YAML automation definitions used during data engineering and validation. These workflows preserve historical station-registry profiling, original-source anomaly triage and recovery, annual and cross-quarter QA, registry SQL integration, price/registry join checks and S09 certification. The workflows that use both historical datasets are kept here when their controlling scripts and QA outputs belong to the registry; the [historical price workflows](../mimit-station-prices/workflows/) remain separate.

The definitions are retained alongside their authoritative data or schema for traceability and reproducibility. They are **archived, not active GitHub Actions**: GitHub only discovers workflow definitions under the repository-root `.github/workflows/` directory. To replay one via Actions, review its original triggers, branch filters, permissions, dependencies and pinned run/artifact IDs, restore the necessary YAML files to that directory, and verify that the historical inputs and required services are still available. Local scripts and versioned evidence remain the primary replay and certification references.
