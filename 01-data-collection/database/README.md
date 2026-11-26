# Database Architecture & Source Lineage

[Project](../../README.md) → [Phase 01](../README.md) → **Database**

This directory owns the **shared SQL Server data model**. Individual source folders own acquisition, parsing and validation. Multiple datasets may write different observations into the same canonical table: data remains distinguishable by `source_id`, period, geography, grain and original snapshot fingerprint.

## ECB real-data S09 schema and evidence

- [010_exchange_rates.sql](schema/010_exchange_rates.sql) defines `wds.exchange_rates`, keyed by source/quote date/currency pair, linked to the original ZIP source snapshot.
- [011_exchange_rates_monthly_view.sql](schema/011_exchange_rates_monthly_view.sql) defines observed quote-day monthly averages without interpolation.
- [ECB certification](../fuel-market/ecb-fx/CERTIFICATION.md) records **7,141 real source observations** 1999–2026, **335 months**, **668** joins with MASE monthly facts and successful [ephemeral SQL Server 2022 CI](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45055698229). Persistent DB integration is not claimed.

The project requests data since **1970 where a source supports it**, up to its latest verifiably published observation. Not all providers exist in 1970; ECB EUR reference rates start 1999. Sources must be acquired and treated over *all* actually available dates, not just 2019–2025.

## EIA Brent primary-source S09 schema and real-data verification

The [complete EIA Brent certification](../fuel-market/brent-crude/CERTIFICATION.md) records 9,132 official original XLS observations (1987-05-20 through 2026-11-17), from the 2026-11-22 immutable `RBRTEd.xls` source. [SQL Server integration run #45061330178](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45061330178) passed with **9,132 exact original rows**, **475 monthly averages**, **6,642 same-day ECB matches**, **740 monthly MASE fact joins**, 0 additional rows on reimport and rollback of a deliberately changed price.

- `wds.oil_market_prices` ([012](schema/012_oil_market_prices.sql)): daily market quote with stable `FUEL_MARKET__BRENT_CRUDE` source ID, source/date/commodity/currency/unit primary key and original XLS SHA FK.
- `wds.v_brent_eur_daily` ([013](schema/013_brent_fx_daily_view.sql)): keep every Brent USD price and join only exact-day ECB FX; NULL where unmatched, no invented 1987–1998 euro prices.
- `wds.v_brent_monthly` ([014](schema/014_brent_monthly_view.sql)): observed-day average, never calendar-date interpolation.

These SQL tables and views were tested against **real** source data in an **ephemeral SQL Server 2022 integration database**. No persistent/shared SQL database deployment is claimed. The project 1970 lower boundary remains source-limited; EIA spot Brent daily history begins 1987.

## European Commission Weekly Oil Bulletin — full historical S09 SQL proof

The [original-source certification](../fuel-market/eu-oil-bulletin/CERTIFICATION.md) and [SQL Server real-data CI #45064897959](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45064897959) verify every actual EC consumer-price and ancillary exchange-rate reference cell from the 2026-11-22 frozen official XLSX. The certified price series covers **2005-01-03 to 2026-11-16**, with **1,093 observed Mondays, 30 source geographies/aggregates, six petroleum products, both tax variants**. The project floor **1970** remains source-limited.

- [015_eu_oil_bulletin_prices.sql](schema/015_eu_oil_bulletin_prices.sql) defines `wds.eu_oil_bulletin_prices` (**288,711** source-backed facts) and `wds.eu_oil_bulletin_fx_references` (**30,754** independently preserved source FX reference facts). Source ID `FUEL_MARKET__EU_OIL_BULLETIN`, exact original XLSX snapshot FK, source/period/geography/product/tax-status keys; source units EUR/1000L vs EUR/tonne are explicit.
- [016_eu_oil_bulletin_road_fuels_view.sql](schema/016_eu_oil_bulletin_road_fuels_view.sql) defines `wds.v_eu_oil_bulletin_road_fuels`, **63,530** source petrol/diesel week+geography+product groups. The view provides EUR/L only for positive non-suspect source rows; 43 gross-below-net pairs (86 flagged source rows) remain intact in base tables.
- **2,122** original Italian weekly prices join corresponding real MASE weekly SQL facts; second EC import inserts **0** facts; deliberate price corruption was detected and rolled back.
- Additional Consumption, VAT and excise sheets are preserved in the same original XLSX, **not** represented as certified SQL facts by the weekly-price dataset. Such different statistical grains require separate normalization/QA.
- All proof was executed in **ephemeral SQL Server 2022**, **not a persistent project database**.

## Eurostat original Oil Imports & Stocks — real-data S09 integration

The [Eurostat source certification](../fuel-market/oil-imports-stocks/CERTIFICATION.md) and [successful SQL Server 2022 original-source CI #45068798448](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45068798448) verify **all 32,320,255 authentic original numeric observations** from two complete 2026-11-22 official gzip snapshots. The stock source `nrg_stk_oilm` covers **2013-01–2026-10**, imports `nrg_ti_oilm` covers **2008-01–2026-10**; the requested 1970 floor is source-limited.

- [017_eurostat_oil_supply.sql](schema/017_eurostat_oil_supply.sql) creates `wds.oil_supply_nonzero` (**2,938,609 original individual nonzero numeric rows**), `wds.oil_supply_zero_runs` (**832,628 compressed original numeric zero runs**), `wds.oil_supply_month_calendar` and strict original-source FK/series/month constraints.
- [018_eurostat_oil_supply_view.sql](schema/018_eurostat_oil_supply_view.sql) reconstructs original numeric zero observations only on the original source months; **29,381,646 genuine original source numeric zero facts** remain present in the observed-data view without physically materializing each as a base table row. **25,355,795 missing source cells** remain missing; original **1,840 negative** values and **193,469 provisional `p`** observations retain their signs/flags.
- Every original physical SQL row/value, raw source SHA and original-data counts were reconciled. **448** Italy MASE monthly fact matches with the import-month history and **328** with stock-month history were verified. **Second SQL import inserted zero rows**; deliberate altered quantity was detected and its transaction rolled back.
- The source unit is Eurostat **`THS_T` = thousand tonnes**, and each original record preserves dataset, geography, petroleum product, partner/stock-flow, source flag and original series. Do not treat stocks as flows, aggregate partner and product totals blindly, or use reference-month data before actual source publication.
- Integration is certified on **ephemeral SQL Server 2022 CI**, not on an asserted persistent/shared project database. Future source revisions require new immutable original snapshots and recertification.

## MIMIT original historical station registry — S09 real-source SQL certification

[Historical registry certificate](../fuel-market/mimit-station-registry/CERTIFICATION.md) · [47-quarter SQL Server source verification](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45157622732) · [complete machine-readable evidence](../fuel-market/mimit-station-registry/processed/2015_2026_historical_registry_s09_evidence.json).

All original-provider-available 2015 Q1–2026 Q3 registry quarters: **94,610,645** source records, **30,008** source-field repairs, **855** identical source duplicates, and **94,609,790** unique SQL-verified station-day facts. The 47 source quarters passed real-data SQL Server 2022 field comparison, second import with zero new rows and corruption rollback. [Two real price/registry join tests](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45158443326) and [two adjacent-quarter shared-database tests](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45160221870) also passed. SQL migration [024](schema/024_mimit_registry_original_manager_unbounded.sql) preserves full original Gestore text.

**Scope:** the registry and historical station-price sources are separately S09 over their respective 47 original quarters; see [historical price S09 certificate](../fuel-market/mimit-station-prices/CERTIFICATION.md). SQL Server instances used for validation were isolated and temporary, not a permanent WDS database. Missing original days and questionable geography are not imputed.

## MIMIT current daily 2026-11-22 — S09 real-source SQL evidence

[Complete daily original-source certification](../fuel-market/mimit-daily-prices/CERTIFICATION.md) · [successful SQL Server CI #45141029110](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45141029110). The two owner-uploaded complete MIMIT current-feed originals internally state **`Estrazione del 2026-11-22`**, have independent immutable SHA-256 hashes, and contain **92,833 source price observations** and **23,977 source active station rows**. [Source QA and full reversible source-repair manifest](../fuel-market/mimit-daily-prices/processed/validation_report.json) document all **115** original unescaped-vendor-pipe station fields and their exact field/text reconstruction, **4** invalid/missing original coordinates, and **126** rounded *derived SQL coordinates* with full original text retained. All 59 original fuel labels are preserved; unverified alternative commercial product mappings are kept NULL.

The current-source S09 executes [007](schema/007_station_fuel_prices.sql) price facts, [008](schema/008_station_registry_snapshots.sql) same-day station metadata and [019](schema/019_mimit_current_daily_join_view.sql) current-source same-day LEFT JOIN. **Every original price (92,833) joins to a station on the exact same 2026-11-22 source date, 0 unmatched**, with original source SHA FKs, full SQL row-by-row equality, 0 new facts on the second import and successful deliberate SQL price alteration/rollback. SQL Server 2022 was **ephemeral in GitHub Actions**, not a permanent/persistent WDS database.

**Scope/provenance restriction:** independent HTTPS source download from MIMIT was blocked by CI network timeouts. Source authenticity is based on the repository owner's manually downloaded official originals plus fully checked uploaded bytes/header/date. **Historical station prices and the independent historical station registry (2015–2026 Q3) are separately S09** after real SQL Server 2022 validation of all 47 original quarters; this current-feed S09 certifies **one** reference date, not a historical 1970–2026 series.

## EIA International oil production (OPEC research variable) — source-SHA S09 SQL

[Full EIA original-source S09 certification](../fuel-market/opec-production/CERTIFICATION.md) · [successful real SQL Server CI #45144469223](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45144469223). EIA directly publishes historical **crude oil including lease condensate**, **NOT** official OPEC-authored crude-only production or OPEC quotas. The complete source-vintage-specific EIA `INTL.zip` original was captured **2026-11-23** with SHA-256 `2a79be689b8d93787745b129630b1a5a97365ecb4528381d02da490264628857`. This provider covers **January 1973–July 2026 monthly**, **1973–2025 annual**, subject to producer/geographic availability.

- [Schema 020](schema/020_eia_opec_crude_production.sql) defines `wds.oil_production_series` and `wds.oil_production` with immutable original ZIP source FK, exact original numeric/missing `--` token, series metadata, original geography group expression, source year/month and separate numeric `DECIMAL(38,18)` representation. **522 source series and 117,527 original source observations** inserted and compared field by field against normalized original evidence.
- **109,066** authentic numeric observations include **35,718 published numeric zeros**, while **8,461 source missing `--`** cells are stored with NULL numeric quantity. None are fabricated, interpolated or dropped.
- [View 021](schema/021_eia_opec_crude_production_view.sql) uses EIA's own **OPEC** and **WORL** aggregates, verifies **696** matching original monthly/annual reporting periods, avoids retroactively guessing OPEC country membership. **Second complete source import inserted 0**, intentional changed source value was detected and rolled back.
- SQL ran in **ephemeral GitHub Actions SQL Server 2022**, **not a permanently deployed project SQL instance**. The study's 1970 earliest data acquisition cutoff is bounded by the actual EIA original series' first 1973 observation; the most recent available monthly source is July 2026, not November 2026.

## United Nations refinery capacity original 1990–2024 — full S09 real SQL integration

[First-party UNSD/UNdata source certification](../fuel-market/refinery-capacity/CERTIFICATION.md) · [successful original-source SQL Server 2022 CI #45148800831](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45148800831). The original official UNdata Energy Statistics Database national/area **"Crude petroleum - refinery capacity"** ZIP (2026-11-23 vintage, SHA-256 `2cbe427064dc46dba5f48d367d41df49cf0c95b5a1f10b7c00e73c3a1b447aa1`) has **4,045** original country/area-year observations, **146** original published area names, **1990–2024** annual dates, and original unit `Metric tons,  thousand`. The latest 2024 reporting year is **incomplete (27 areas)** and no pre-1990 data are invented.

- [Schema 022](schema/022_undata_refinery_capacity.sql) creates canonical `wds.refinery_capacity`, keyed by original source, original area string and year, with immutable ZIP SHA FK, exact original member SHA, physical CSV row, numeric original text, original unit and *both* source `Quantity Footnotes` columns separately retained. **685** values have the official `1,Estimate` footnote; **10** are authentic published numeric zero.
- [View 023](schema/023_undata_refinery_capacity_view.sql) retains all **4,045** original observations and calculates year-on-year values only for **3,898** genuine immediately consecutive actual source years, never filling source-absent country/years with zero.
- SQL Server 2022 real-data CI actually inserted and compared all 4,045 original rows and source values, verified full source units/flags, found **0** inserted rows on a complete repeat, and detected/rolled back deliberate original-value corruption.
- **Do not conflate UNdata national annual capacity with the unverified Concawe refinery site map and counts**: `raw/dashboard_data_EU.xlsx` is unrelated EV charging data and `raw/refineries_extracted.txt` lacks original source provenance. The legacy `dbo.Refineries` parser/loader was not used.
- SQL runs used isolated **ephemeral** SQL Server 2022 in Actions, **not a persistent WDS database deployment**.

## Directory map

| Artifact | Purpose |
| --- | --- |
| [ER.md](ER.md) | Overall entity–relationship diagram, table inventory and design/deployment status |
| [source_catalog.csv](source_catalog.csv) | Registry of 45 stable source identifiers, dataset paths and table destinations |
| [schema/001_provenance.sql](schema/001_provenance.sql) | SQL Server DDL for `wds.data_sources` and `wds.source_snapshots` |
| [schema/002_fuel_prices.sql](schema/002_fuel_prices.sql) | Canonical shared national/aggregate fuel price facts |
| [schema/003_mase_source_seed.sql](schema/003_mase_source_seed.sql) | Idempotent registration of the MASE monthly source and raw snapshot |
| [schema/004_monthly_view.sql](schema/004_monthly_view.sql) | Shared, source-aware analytical view `wds.v_fuel_prices_monthly` |
| [schema/015_eu_oil_bulletin_prices.sql](schema/015_eu_oil_bulletin_prices.sql) | Original EC bulletin price facts and source FX reference facts, original XLSX SHA and quality flags; 319,465 authentic SQL facts verified |
| [schema/016_eu_oil_bulletin_road_fuels_view.sql](schema/016_eu_oil_bulletin_road_fuels_view.sql) | EC petrol/diesel EUR/L analytic view with suspect price exclusion and 2,122 MASE weekly fact joins |
| [schema/017_eurostat_oil_supply.sql](schema/017_eurostat_oil_supply.sql) | Original source-FK monthly Eurostat stock/import facts, exact 2.94m nonzero and 0.83m losslessly compressed numeric zero runs plus actual month calendars |
| [schema/018_eurostat_oil_supply_view.sql](schema/018_eurostat_oil_supply_view.sql) | Original-source-only reconstruction of 32,320,255 Eurostat numeric observations with 25.36m missing cells never imputed |
| [schema/012_oil_market_prices.sql](schema/012_oil_market_prices.sql) | Source-aware Brent and future commodity quotes, exact original-source FK and 9,132 real EIA records CI-verified |
| [schema/013_brent_fx_daily_view.sql](schema/013_brent_fx_daily_view.sql) | Brent/USD quotes with exact-date ECB FX LEFT JOIN and NULL when unavailable |
| [schema/014_brent_monthly_view.sql](schema/014_brent_monthly_view.sql) | Brent observed-day monthly means with 475 real-source months |
| [schema/008_station_registry_snapshots.sql](schema/008_station_registry_snapshots.sql) | Original MIMIT daily station registry: 47 full original quarters verified in real SQL Server 2022 CI; [historical registry S09 certificate](../fuel-market/mimit-station-registry/CERTIFICATION.md) |
| [schema/020_eia_opec_crude_production.sql](schema/020_eia_opec_crude_production.sql) | Complete first-party EIA crude+condensate original production series/facts with source snapshot SHA FK: 522 series, 117,527 original monthly/annual cells, including missing `--` |
| [schema/022_undata_refinery_capacity.sql](schema/022_undata_refinery_capacity.sql) | Original first-party UNdata/UNSD annual country/area refinery capacity 1990–2024, 4,045 source observations, two exact source footnote fields, ZIP/member SHA lineage |
| [schema/023_undata_refinery_capacity_view.sql](schema/023_undata_refinery_capacity_view.sql) | All observed original refinery capacity facts plus 3,898 genuine gap-safe annual changes, no invented 2024 area coverage |
| [schema/021_eia_opec_crude_production_view.sql](schema/021_eia_opec_crude_production_view.sql) | Provider-defined EIA OPEC–World observed original periods, 643 monthly + 53 annual matches, no artificially inferred membership |
| [schema/019_mimit_current_daily_join_view.sql](schema/019_mimit_current_daily_join_view.sql) | **Real-data verified** source/day/station joined MIMIT live prices and station registry, 92,833 original price facts and 0 unmatched ([CI #45141029110](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45141029110)) |
| [schema/009_station_price_registry_view.sql](schema/009_station_price_registry_view.sql) | Exact-day price/station LEFT JOIN; real original-source SQL tests on two separate dates, missing stations preserved with NULL attributes; historical price and registry sources separately S09; full-history SQL join not claimed |
| [schema/007_station_fuel_prices.sql](schema/007_station_fuel_prices.sql) | MIMIT station-price schema and binary label key migration 025 executed in genuine original-source SQL tests; 47 price quarters certified S09; no persistent deployment |
| [schema/005_weekly_source_report_date.sql](schema/005_weekly_source_report_date.sql) | Add original weekly report date to shared fact table, nullable for monthly sources |
| [schema/006_weekly_view.sql](schema/006_weekly_view.sql) | Source-aware `wds.v_fuel_prices_weekly` view, no imputation |

**All canonical tables are in schema `wds`** to avoid case-insensitive collisions with old `dbo.FuelPrices` and `dbo.Refineries`. **DDL in Git is a design artifact, not evidence of deployment.** A physical SQL table is considered deployed only after a database execution and schema check are recorded.

## Large source files

All 94 original MIMIT quarter archives (47 prices, 47 registry; 2015-Q1 to 2026-Q3; **7,455,296,144 compressed bytes**) are now retained in [GitHub Releases](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/releases) with the [versioned SHA-256 inventory](../fuel-market/mimit-station-prices/manifest/github_release_assets.json). Historical source files are intentionally excluded from standard Git history. Link each loaded source snapshot to its immutable archive SHA-256 and daily tar member name. The [MIMIT history dataset](../fuel-market/mimit-station-prices/README.md) documents this pattern; its SQL [contract passed CI](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/44908303611) on synthetic rows; subsequent full historical-price S09 proof is documented in [historical price S09 certificate](../fuel-market/mimit-station-prices/CERTIFICATION.md).

## Provenance contract

- **`source_id`** is an immutable, repository-wide source identifier (see `source_catalog.csv`); it never changes when two sources reuse one table.
- **`source_snapshot_sha256`** identifies the exact immutable raw file behind the normalized facts. It references `wds.source_snapshots`, together with `source_id`.
- A natural key always includes source, geography, observation period/grain and relevant product/entity qualifiers. Within an operational fact table, a newer snapshot may supersede a previously published row, with previous raw versions retained for replay.
- `wds.data_sources` connects a source ID to its provider and repository directory. `wds.source_snapshots` records source file/version provenance; both are designed before downstream data tables.
- **A table is not a dataset.** For example `wds.fuel_prices` combines comparable MASE and EU national price rows, while MIMIT individual-station prices require their own station-level table and station dimension.
- **Shared field names and units:** ISO geography, period dates, `frequency`, fuel identifiers and explicit `*_eur_l` fields. For event-driven tables preserve announced, enacted and effective timestamps separately.

## Executable S07–S08 integration

The MASE source uses [load_canonical_sqlserver.py](../fuel-market/mase-monthly-prices/load_canonical_sqlserver.py) to validate the processed CSV, execute reviewed DDL, insert the exact rows transactionally, check the database, and reject any conflicting re-import. The script defaults to **offline preview**; `--apply` writes, `--check` verifies read-only. [SQL smoke tests](../fuel-market/mase-monthly-prices/sql_integration_smoke.py) cover repeated imports, direct SQL comparisons and rollback in an isolated test DB. A successful [SQL Server 2022 test run](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/44903306759) establishes the MASE data contract's runtime reproducibility; **no permanent shared instance is implied**.

### Weekly MASE S09 integration

[Weekly importer](../fuel-market/mase-weekly-prices/load_weekly_sqlserver.py) uses the same schema and source/snapshot identity contract. The [weekly SQL Server CI](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/44904904171) verified **2,206 weekly facts alongside 740 monthly facts** in `wds.fuel_prices`, separate SQL views, all monetary values, absence of missing-week filler, idempotent reimport and rollback. [Weekly certification](../fuel-market/mase-weekly-prices/CERTIFICATION.md) defines scientific limitations. This is a successful reproducibility test in an **ephemeral** SQL Server instance, not persistent deployment.

### MIMIT S04 original-source audit: 2019–2025 complete

The [original 2019-Q1 paired-source audit](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45047185973) confirmed **8,395,992 / 8,398,152** price facts can link to a same-day registry entry, **2,160** cannot. Registry source profiling found **2,010,651** station-days from **22,976** distinct stations, and documented 358 coordinate problem rows (256 invalid/missing + 102 outside a conservative bounding box). The original data are unchanged.

`wds.stations` holds the identity; `wds.station_registry_snapshots` stores source-date-specific location, brand and manager with the original archive SHA. `wds.v_station_prices_with_registry` performs LEFT JOIN on **exact ID and date**, preserving unmatched price records. [Synthetic SQL schema CI](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45047392459) passed, followed by [47-quarter authentic historical registry SQL verification](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45157622732); full historical-price SQL proofs are separately documented in [historical price S09 certificate](../fuel-market/mimit-station-prices/CERTIFICATION.md).

**2019 source milestone:** [all-four-quarter yearly audit](../fuel-market/mimit-station-registry/processed/2019_source_year_summary.json) has checked the provenance of eight official original archives. It found **34,787,377** actual price facts, **34,758,291** exact-date registry matches and two price files containing no usable data (2019-10-03, 2019-10-04). This older annual price report is source-level QA; the separate complete historical registry source has since been SQL-verified, and full historical station-price SQL verification has subsequently completed.
**Whole 2019–2025 study-window S04:** [research QA](../fuel-market/mimit-station-registry/processed/2019_2025_research_window_source_QA.json) verifies **28 original source pairs**, 239,893,681 parseable price observations, 58,428,233 parseable registry station-days, **239,187,127** exact-day matches and **706,554** unmatched prices. Original raw source data additionally contain 6 unparseable price lines and 12,928 malformed registry lines, documented for S05. **9 dates lack usable prices**; no missing data are filled. The 19 extra original source pairs (2015–18/2026) were subsequently source-profiled, with registry SQL certification completed independently. The canonical registry SQL DDL and all 47 original registry quarters have since been validated in real SQL Server 2022; real-price join samples passed as well. Historical station-price S07–S09 has subsequently completed; see [historical price S09 certificate](../fuel-market/mimit-station-prices/CERTIFICATION.md).

## Schema governance

**S04:** derive the logical model and data-source mappings from profiling. **S06:** align normalized exports with canonical fields. **S07:** execute reviewed DDL and transactional loaders, assert foreign keys/unique constraints and verify database row counts. **S08:** validate views and cross-source temporal joins. **S09:** record dataset/version certification.

Shared schema changes are made in `database/schema/`, not independently in each source folder; source-specific READMEs record source-to-target mappings. The existing individual SQL loader files may implement a different physical table shape and are **not implicitly canonical ingestion**. Only run a loader when its actual target schema/units have been checked.

[Dataset lifecycle](../README.md#standard-dataset-lifecycle) · [Repository conventions](../../CONTRIBUTING.md)

### Historical MIMIT prices — S09 (2026-11-24)

385,935,154 canonical original price facts were field-by-field verified in SQL Server 2022 across all 47 original quarters: 42 successful historical hosted jobs plus five local Developer-edition tests. Exactly 196 anomalous source observations are quarantined and three identical original duplicates are accounted for. Tests used isolated disposable databases, not a persistent WDS instance. The two-date SQL join evidence remains distinct from the full-price tests. See [historical price S09 certificate](../fuel-market/mimit-station-prices/CERTIFICATION.md) and [binary source-label key migration 025](schema/025_mimit_price_original_fuel_binary_key.sql). Source catalog DDL status remains `ddl_defined` because no permanent project database deployment is claimed.

### Published fuel-market report observations (2026-11-25)

[DDL 026](schema/026_reported_fuel_market_observations.sql) defines a source-vintage-aware table with exact PDF cell provenance; [027](schema/027_reported_fuel_market_views.sql) defines a same-series agreement view (NULL if values disagree) and a same-report component join, not a synthetic continuous price series. CIF MED and gross distribution margins retain separate source IDs. The existing daily Brent table 012 is unchanged. **Real local SQL Server 2022 Developer integration passed on 2026-11-25:** 3,875 original structured printed rows (2,718 quotes + 1,157 margins), all fields compared twice, 0 second-load inserts, 49 source-ID/PDF snapshots, 3,875 lineage matches, rollback passed, 2,080 series-period groups and 1,042 exact same-report component joins match Python. [SQL evidence](../fuel-market/refined-wholesale/processed/sql_integration_evidence.json) · [independent review](../fuel-market/refined-wholesale/processed/s09_review.json) · [wholesale S09](../fuel-market/refined-wholesale/CERTIFICATION.md) · [margin S09](../fuel-market/retail-margins/CERTIFICATION.md). No permanent DB. See [source review](../fuel-market/refined-wholesale/README.md#normalization-review--2026-11-25).

## Additive fuel-market historical recovery — DDL 028/029 (2026-11-26)

[028](schema/028_reported_fuel_market_recovery.sql) defines `wds.reported_fuel_market_recovery_observations`: 26 columns, original printed number/unit and normalized value, exact PDF/ZIP provenance, page/cell key, publication vintage, market, service, network, measure and delivery basis, product, frequency and period. The PK is `observation_id`, unique physical cell is (source_snapshot_sha256, pdf_page, locator), and the composite FK to `wds.source_snapshots` preserves both existing source IDs. The certified 026 table is unchanged. `source_catalog.csv` retains the existing primary target for the two IDs; this table is their documented additive target, not another catalog source.

[029](schema/029_reported_fuel_market_recovery_views.sql): `wds.v_fuel_market_all_reported` combines base and recovery with explicit corpus, `wds.v_fuel_market_all_series` retains evidence count and range with NULL agreed value on conflict, and `wds.v_recovery_report_components` joins only compatible same-PDF period/product/service/network/unit and designated series pairs. FOB, CIF and incompatible margin definitions stay separate. No unverified vintage overrides or unit guesses.

Offline recovery preflight: 10,147 original cells, 153 snapshots, 4,582 semantic groups, 36 conflicting groups, 2,348 pairs. [Proof](../fuel-market/gap-recovery/recovery_20261125/recovery_sql_preflight.json). Combined real SQL result: 14,022 observations and 202 source-ID/PDF snapshots. [Owner-run real SQL runner](../fuel-market/gap-recovery/run_gap_sql_local.py) executed successfully on the owner's PC. Base 026/027 real SQL certification remains intact; no persistent deployment; additive S09 passed.

### Final recovery integration proof — 2026-11-26

**Real SQL Server 2022 Developer 16.0.4325.4 passed** at tested commit `9a839e0a87e1ea36d610b03b65a669db33bc6cc3`. DDL 028/029 executed with the corrected matching binary unit collations. 3,875 base and 10,147 additive original cells, 0 duplicate reimports, 14,022 complete field/lineage matches, 202 snapshots, 6,566 groups (36 conflicts, agreed value NULL), 2,348 recovery same-report pairs and mutation rollback verified. [Owner SQL proof](../fuel-market/gap-recovery/recovery_20261125/sql_integration_evidence.json) · [independent review](../fuel-market/gap-recovery/recovery_20261125/s09_review.json). Source-specific final exports match the recovery preflight fields exactly; [wholesale](../fuel-market/refined-wholesale/CERTIFICATION.md) and [margins](../fuel-market/retail-margins/CERTIFICATION.md) now S09 for both scopes. No persistent deployment. Source catalog retains the primary 026 target with additive 028/029 mapping documented here.
