# Database Architecture & Source Lineage

**Current static DDL inventory:** [ER current index](ER_CURRENT_INDEX_20261208.md) · [table dictionary](audit/SQL_TABLE_DICTIONARY_20261208.json) · [DDL/source catalog audit](audit/DDL_STATIC_CENSUS_20261208.json). 81 migrations, 95 declared tables; static definitions, not an integrated deployment census.

**Responsibility update (2026-12-08):** [Phase 1 final delivery contract](../PHASE1_FINAL_HANDOFF_CONTRACT_20261208.md). This workstream delivers audited, complete-in-scope data, schema, documentation and reproducibility on main. M5 is branch consolidation/merge and technical handoff; physical integrated database build, load and restore are the separate receiving team's tasks. Earlier M5/physical-build references are historical for this workstream, not waived technical validations.

[Project](../../README.md) → [Phase 01](../README.md) → **Database**

This directory owns the **shared SQL Server data model**. Individual source folders own acquisition, parsing and validation. Multiple datasets may write different observations into the same canonical table: data remains distinguishable by `source_id`, period, geography, grain and original snapshot fingerprint.

**Persistent build checkpoint (2026-12-05):** B03E2 PASS, 29/31 frozen primary datasets, 13,748,528 physical rows, 64 tables, migrations 001–068, 44 source IDs and 1,885 snapshots. [Independent evidence review](b03e2_review_20261205.json). [B03F0 capacity trial](b03f0_review_20261208.json) PASS; [B03F1 first persistent quarter](B03F1_INTEGRATED_LOAD_20261208.md) staged. Residual raw replay and B04–B06 remain open. Later categories and migrations 069+ are separate from this frozen build. No published final database/restore claim.

## Directory map

| Artifact | Purpose |
| --- | --- |
| [ER.md](ER.md) | Overall entity–relationship diagram, table inventory and design/deployment status |
| [source_catalog.csv](source_catalog.csv) | Registry of 63 catalog records after ISTAT mileage companion addition; source IDs, dataset paths and table destinations. Physical/logical routes indexed in [global handoff](../gap-audit/PHASE1_GLOBAL_HANDOFF_INDEX_20261208.json) |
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
| [schema/026_reported_fuel_market_observations.sql](schema/026_reported_fuel_market_observations.sql) / [027 views](schema/027_reported_fuel_market_views.sql) | Base published quote/margin cells (3,875), real SQL verified |
| [schema/028_reported_fuel_market_recovery.sql](schema/028_reported_fuel_market_recovery.sql) / [029 views](schema/029_reported_fuel_market_recovery_views.sql) | Additive recovery (10,147), unified views over 14,022 cells, real SQL verified |
| [schema/030_electricity_prices.sql](schema/030_electricity_prices.sql) / [031 view](schema/031_electricity_prices_view.sql) | Eurostat household electricity: 239,085 original cells and 7,805 modern tax-inclusive EUR/kWh view facts, real SQL verified; [certificate](../electric-mobility/electricity-prices/CERTIFICATION.md) |
| [schema/032_ev_registrations.sql](schema/032_ev_registrations.sql) / [033 fleet impact](schema/033_ev_fleet_impact.sql) / [034 view](schema/034_ev_registrations_view.sql) | Ember: 47,014 sales/registration rows, 61 latest-area modelled impact rows, 6,355 monthly EV-share facts, real SQL verified; [certificate](../electric-mobility/ev-registrations/CERTIFICATION.md) |
| [schema/035_unrae_registration_observations.sql](schema/035_unrae_registration_observations.sql) / [036 view](schema/036_unrae_registration_views.sql) | UNRAE 64,169 domestic source cells, 229 source PDF metadata rows, 464 exact-label view rows; real SQL verified for base and selected R3–R16 scopes; [latest certificate](../electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R16.md) |
| [schema/047_unrae_european_market_observations.sql](schema/047_unrae_european_market_observations.sql) | UNRAE European companion: 255 source cells (240 country, 15 comparator), 9 reused report snapshots; real SQL verified; [R8 certificate](../electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R8.md) |
| [schema/037_aci_vehicle_fleet.sql](schema/037_aci_vehicle_fleet.sql) / [038 views](schema/038_aci_vehicle_fleet_views.sql) | ACI generic fleet facts and source-native matrices; 30,485 typed positions, 4,194,257 source rows and 3,135,931 matrix rows; real SQL Server 2022 verified; [certificate](../electric-mobility/aci-fleet/CERTIFICATION.md) |
| [schema/039_charging_infrastructure.sql](schema/039_charging_infrastructure.sql) / [040 views](schema/040_charging_infrastructure_views.sql) | EAFO infrastructure/companion cells and reusable document provenance; 470 documents, 11,583 positions; real SQL Server 2022 verified; [certificate](../electric-mobility/charging-infrastructure/CERTIFICATION.md) |
| [schema/041_motus_workbook_native.sql](schema/041_motus_workbook_native.sql) | Motus-E native workbook coordinates and exact numeric view; 1,849 mapped positions / 1,207 raw cells, real SQL Server 2022 verified; [certificate](../electric-mobility/motus-e-charging/CERTIFICATION.md) |
| [schema/042_eurostat_charging.sql](schema/042_eurostat_charging.sql) | Eurostat native annual charging cubes, 4,270 positions and 316 source-preserving numeric point totals; real SQL Server 2022 verified; [certificate](../electric-mobility/eurostat-charging/CERTIFICATION.md) |
| [schema/043_iea_ev_observations.sql](schema/043_iea_ev_observations.sql) | IEA native 2026 CSV/XLSX trend facts and legacy PDF annex cells; 60,285 positions, four source-aware views; real SQL Server 2022 verified; [certificate](../electric-mobility/global-ev-trends/CERTIFICATION.md) |
| [schema/044_mimit_charging.sql](schema/044_mimit_charging.sql) | MIMIT charging report provenance and selected physical observations; 15 reports, 4,188 facts and four views; real SQL Server 2022 verified with R1 runner; [certificate](../electric-mobility/public-charging-costs/gap-recovery/CERTIFICATION_POST_S09.md) |
| [schema/045_iea_affordability.sql](schema/045_iea_affordability.sql) | Reuse 043 annual native fact; 48,589 affordability positions, 33 chart documents, 1,551 native chart positions; four prior trend views unchanged in real joint SQL; [certificate](../electric-mobility/vehicle-affordability/CERTIFICATION.md) |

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

## Schema governance

**S04:** derive the logical model and data-source mappings from profiling. **S06:** align normalized exports with canonical fields. **S07:** execute reviewed DDL and transactional loaders, assert foreign keys/unique constraints and verify database row counts. **S08:** validate views and cross-source temporal joins. **S09:** record dataset/version certification.

Shared schema changes are made in `database/schema/`, not independently in each source folder; source-specific READMEs record source-to-target mappings. The existing individual SQL loader files may implement a different physical table shape and are **not implicitly canonical ingestion**. Only run a loader when its actual target schema/units have been checked.

[Dataset lifecycle](../README.md#standard-dataset-lifecycle) · [Repository conventions](../../CONTRIBUTING.md)


## Verified Category 1 SQL contracts

All 13 datasets are S09 for documented source scopes; executed in isolated SQL Server databases, not a persistent shared database. [Category inventory and certificates](../fuel-market/README.md) are authoritative for counts, dates and SQL proof.

| Dataset group | Physical SQL contract | Evidence |
| --- | --- | --- |
| MASE monthly/weekly | `wds.fuel_prices`, migrations 001–006 | [Monthly](../fuel-market/mase-monthly-prices/CERTIFICATION.md), [weekly](../fuel-market/mase-weekly-prices/CERTIFICATION.md) |
| MIMIT current/historical prices and registry | station facts, snapshots and join views; 007–009, 019, 024–025 | [Current](../fuel-market/mimit-daily-prices/CERTIFICATION.md), [prices](../fuel-market/mimit-station-prices/CERTIFICATION.md), [registry](../fuel-market/mimit-station-registry/CERTIFICATION.md) |
| ECB and Brent | exchange rates and oil prices, 010–014 | [ECB](../fuel-market/ecb-fx/CERTIFICATION.md), [Brent](../fuel-market/brent-crude/CERTIFICATION.md) |
| EU Weekly Oil Bulletin | price and road-fuel views, 015–016 | [Certificate](../fuel-market/eu-oil-bulletin/CERTIFICATION.md) |
| Eurostat imports/stocks | nonzero facts and lossless zero runs, 017–018 | [Certificate](../fuel-market/oil-imports-stocks/CERTIFICATION.md) |
| EIA production | original series and facts, 020–021 | [Certificate](../fuel-market/opec-production/CERTIFICATION.md) |
| UNSD refinery capacity | capacity facts and changes, 022–023 | [Certificate](../fuel-market/refinery-capacity/CERTIFICATION.md) |
| Wholesale and margins | base 026/027 + additive recovery 028/029; 14,022 combined cells | [Wholesale](../fuel-market/refined-wholesale/CERTIFICATION.md), [margins](../fuel-market/retail-margins/CERTIFICATION.md), [SQL proof](../fuel-market/gap-recovery/recovery_20261125/sql_integration_evidence.json) |

## Additive fuel-market historical recovery — DDL 028/029 (2026-11-26)

[028](schema/028_reported_fuel_market_recovery.sql) stores 10,147 additional source cells, original unit and semantic dimensions; [029](schema/029_reported_fuel_market_recovery_views.sql) supplies unified observations, semantic groups and same-report pairs. Base 026/027 unchanged. [ER](ER.md) and [catalog](source_catalog.csv) specify both destinations. 14,022 rows, 202 snapshots, 6,566 groups, 36 conflicts and 2,348 recovery pairs passed real SQL on the owner's PC. [Independent review](../fuel-market/gap-recovery/recovery_20261125/s09_review.json). No permanent deployment. Prior detailed architecture narrative remains in [the historical revision](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/blob/06ed63609abdd705f6b49390b2ffd18dbede77ae/01-data-collection/database/README.md).


## Integrated database build and restore

[Build/restore contract](BUILD_RESTORE.md) · [Schema initializer](initialize_schema.py). See the current persistent-build checkpoint above; no final downloadable database yet.


**Affordability S09 (2026-11-30):** reuse 043 annual IEA fact with distinct source ID. [045](schema/045_iea_affordability.sql) isolates trend views and adds two chart-native tables linked by shared provenance; joint real SQL full regression passed. 45 canonical migrations were versioned at the affordability checkpoint; 046 subsequently added, full sequence not yet tested. [Certificate](../electric-mobility/vehicle-affordability/CERTIFICATION.md).

**EAFO R3 selected additive S09:** [046](schema/046_eafo_companion_precision.sql) widens existing companion value to decimal(38,20), no new table. 5,841 added, 17,424 combined positions, full 952-row quarterly regression. [Certificate](../electric-mobility/charging-infrastructure/gap-recovery/CERTIFICATION_R3_EXTENSION.md). 46 numbered migrations at that checkpoint; integrated schema and full database build pending.

**EAFO residual additive S09:** 136 additional positions, 17,560 combined, no new migration or table; 952-row quarterly view regression PASS. [Certificate](../electric-mobility/charging-infrastructure/gap-recovery/CERTIFICATION_RESIDUAL.md). 46 numbered migrations at that checkpoint; full build/restore pending.

**UNRAE R3 additive S09:** 930 added cells, 51,685 combined, no new DDL; unchanged 464 monthly view rows and regression checks. [Certificate](../electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R3.md). Canonical migration count at this checkpoint: 46.

**UNRAE R4 additive S09:** 1,635 added, 53,320 combined, no new DDL. Full 464-row view regression PASS. [Certificate](../electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R4.md). Canonical migration count at this checkpoint: 46.

**UNRAE R5/R6 additive S09:** 5,198 + 176 added cells, 58,694 combined, no new DDL. [R5](../electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R5.md) · [R6](../electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R6.md). Full 464-row view regression, 40 Ember/80 MASE pairs and real SQL exact readback PASS. Canonical migration count at this checkpoint: 46; integrated build/restore pending.

**UNRAE R7 additive S09:** 1,617 additional cells, 60,311 combined / 211 snapshots, no new DDL. [Certificate](../electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R7.md). Joint real SQL and 464-row view regression PASS. Integrated build/restore pending.

**UNRAE R8 additive S09:** [047](schema/047_unrae_european_market_observations.sql) creates `wds.unrae_european_market_observations` with shared UNRAE report snapshot FK. 255 comparative positions, 60,566 combined / 211 snapshots. Real SQL double apply, exact readback twice, trusted constraints and five negative checks PASS; 035/036 unchanged. [Certificate](../electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R8.md). Current canonical migration count: 47. Unified build/restore pending.

**UNRAE R9 additive S09:** 484 additional native press cells and four newly contributing snapshots, 60,795 domestic + 255 comparative = 61,050 / 215. Distinct stock, registration, CO2 band/channel and method scopes. 035/036/047 unchanged, 27 R9 technical aggregate checks and full prior regression PASS. [Certificate](../electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R9.md). Current 47 canonical migrations; integrated build/restore pending.

**UNRAE R10 additive S09:** 278 printed historical chart positions and seven newly contributing snapshots, 61,073 domestic + 255 comparative = 61,328 / 222. Manual transcription and chart-region flags, vintages and identical variants preserved. 035/036/047 unchanged, 51 R10 technical aggregate checks and full prior regression PASS. [Certificate](../electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R10.md). Current 47 canonical migrations; integrated build/restore pending.

**UNRAE R11 additive S09:** 26 native prose claims, one newly contributing snapshot, 61,099 domestic + 255 comparative = 61,354 / 223. Credit requests, registrations and transfers distinct. 035/036/047 unchanged; 13 R11 technical aggregates and full regression PASS. [Certificate](../electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R11.md). Current 47 canonical migrations; integrated build/restore pending.

**UNRAE R12 additive S09:** 334 printed historical panel positions, two reused snapshot IDs. 61,433 domestic + 255 comparative = 61,688 / 223. 035/036/047 unchanged; 28 R12 technical aggregate checks and full regression PASS. Manual panel-bbox/variant flags and distinct units retained. [Certificate](../electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R12.md). Current 47 migrations; integrated build/restore pending.

**UNRAE R13 additive S09:** 289 credit positions, 61,722 domestic + 255 comparative = 61,977 / 224. 035/036/047 unchanged; 38 aggregates and full regression PASS. [Certificate](../electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R13.md). 47 migrations, integrated build/restore pending.

**UNRAE R14 additive S09:** 668 selected credit/regional positions, 62,390 domestic + 255 comparative = 62,645 / 229. 035/036/047 unchanged; 60 aggregates and full regression PASS. [Certificate](../electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R14.md). 47 migrations, integrated build/restore pending.

**UNRAE R15 additive S09:** 985 selected credit positions, 63,375 domestic + 255 comparative = 63,630 / 229. 035/036/047 unchanged; 82 aggregates and full regression PASS. [Certificate](../electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R15.md). 47 migrations, integrated build/restore pending.

**UNRAE R16 additive S09:** 794 credit positions, no new snapshots, 64,424 / 229 verified. 035/036/047 unchanged; preserve chart-window shares, demographics, price bands, revisions and original discrepancy. [Design](../electric-mobility/italy-registrations/gap-recovery/R16_CREDIT_DEMOGRAPHICS_MONTHLY_20261201.md). SQL and original replay PASS on frozen 47-migration scope. [Certificate](../electric-mobility/italy-registrations/gap-recovery/CERTIFICATION_R16.md). Main now has 51 migrations including 048–051 from the colleague; joint build pending.

## Fiscal incentives — DDL 048-051 (2026-12-01)

[048](schema/048_incentive_programs.sql) program header, [049](schema/049_policy_events.sql) shared legal events, [050](schema/050_incentive_grant_terms.sql) grant terms and funding, [051](schema/051_incentive_views.sql) analytical view and publication-safe function. Verified with `ev-incentives/run_sql_validation.sh` in a disposable SQL Server 2025 container (not 2022): schema and load twice, 19 same-source and 4 cross-dataset checks, one negative check. They replace uncommitted drafts numbered 043/044. **S09 for a defined row subset only** ([certificate](../policies-and-incentives/ev-incentives/CERTIFICATION.md)); no persistent deployment.

## Incentive utilization — DDL 052 (2026-12-01)

[052](schema/052_incentive_utilization.sql) stores printed booking counts with screenshot SHA lineage and a retrieval-time-safe function. Verified with `ecobonus-bookings/run_sql_validation.sh` in a disposable SQL Server 2022 container: double load, 79 rows reconciled, 14 checks, one negative check. **S09 for 74 rows of one snapshot only** ([certificate](../policies-and-incentives/ecobonus-bookings/CERTIFICATION.md)); no persistent deployment.

## Reported incentive utilization — DDL 068 (2026-12-03; renumbered from 069)

[068](schema/068_incentive_utilization_reported.sql) adds `wds.incentive_utilization_reported` and `incentive_utilization_reported_known_at(@as_of)` for figures printed in official text, with printed unit, approximation word, stated reference date and publication date. It depends only on 001; 052 is unchanged. Verified with `ecobonus-bookings/gap-recovery/run_sql_validation_gap_recovery.sh` in a disposable SQL Server 2022 container: 001, 048-052 and 069, all loaders twice, 34 rows reconciled, 16 gap checks, the unchanged v1 S08 checks (14) and three negative checks. **Additive S09 for 34 rows** ([certificate](../policies-and-incentives/ecobonus-bookings/gap-recovery/CERTIFICATION_GAP_RECOVERY.md)); no persistent deployment. Number 068 is reserved for charging-grants; the full 001-069 sequence was not run together.

## Vehicle environmental regulations — DDL 053 (2026-12-01)

[053](schema/053_vehicle_regulation_obligations.sql) adds `wds.vehicle_regulation_obligations` and a publication-safe function; legal events reuse 049. Verified with `environmental-regulations/run_sql_validation.sh` in a disposable SQL Server 2022 container (001, 048–051, 053; loaders twice; 21 checks; two negative checks). **S09 for 63 obligation wordings and 35 events only** ([certificate](../policies-and-incentives/environmental-regulations/CERTIFICATION.md)); no persistent deployment; unified build not tested. Post-S09 (2026-12-03): companion source `POLICIES_AND_INCENTIVES__ENVIRONMENTAL_REGULATIONS_GAP_RECOVERY` (14 events, 33 obligations, 17 snapshots) reuses 049 and 053 without new DDL; verified with `environmental-regulations/gap-recovery/run_sql_validation_gap_recovery.sh` (loaders twice, 16 additive checks, v1 S08 21/21 before and source-filtered 21/21 after; the unfiltered v1 S08 fails 3 checks once both sources are loaded, ENV-017); [additive certificate](../policies-and-incentives/environmental-regulations/gap-recovery/CERTIFICATION_GAP_RECOVERY.md).

## Charging obligations — DDL 055 (2026-12-01)

[055](schema/055_charging_obligations.sql) adds `wds.charging_obligations` and a publication-safe function; legal events reuse 049. Verified with `afir-charging-mandates/run_sql_validation.sh` in a disposable SQL Server 2022 container (001, 049, 055 alone; then with 048-051, 053 and the other policy loaders; loaders twice per stage; 26 checks per stage; four negative checks). **S09 for 87 obligation rows and 17 events only** ([certificate](../policies-and-incentives/afir-charging-mandates/CERTIFICATION.md)); no persistent deployment; unified build not tested.

Post-S09 gap recovery (2026-12-03), no new DDL: companion source `POLICIES_AND_INCENTIVES__AFIR_CHARGING_MANDATES_GAP_RECOVERY` (slug `afir-charging-mandates-gap-recovery`) reuses 001/049/055 for TEN-T Regulation (EU) 2024/1679 (1 event, 4 obligations). Verified with `afir-charging-mandates/gap-recovery/run_sql_validation_gap_recovery.sh` in a disposable SQL Server 2022 (RTM-CU28) container on 2026-12-03. Steps: v1 and the other policy loaders run twice; v1 S08 passes 26/26 before the additive rows; the additive loader runs twice; 16 additive checks pass; the v1 loader is rerun; the unfiltered v1 S08 fails only on its source check (AFIR-010); the source-filtered v1 S08 passes 26/26; two negative checks pass ([log](../policies-and-incentives/afir-charging-mandates/gap-recovery/processed/P06_SQL_RUN.log)). [Additive certificate](../policies-and-incentives/afir-charging-mandates/gap-recovery/CERTIFICATION_GAP_RECOVERY.md).

## Local access restrictions — DDL 054 (2026-12-01)

[054](schema/054_access_restrictions.sql) stores vehicle restriction rules per legal act version, verbatim condition sections and dated zone municipality lists, with snapshot SHA lineage; it depends only on 001. Verified with `local-emission-zones/run_sql_validation.sh` in a disposable SQL Server 2022 container: 054 with 001 alone, double load, 67/23/560 rows reconciled, 25 checks, two loader negative checks ([report](../policies-and-incentives/local-emission-zones/processed/S08_INTEGRATION_VALIDATION.md)). **S09 for 48 rules, 17 condition texts and 560 list rows, Lombardy regional acts only** ([certificate](../policies-and-incentives/local-emission-zones/CERTIFICATION.md)); no persistent deployment.

Post-S09 gap recovery (2026-12-03), no new DDL (reserved 073 unused): companion source `POLICIES_AND_INCENTIVES__LOCAL_EMISSION_ZONES_GAP_RECOVERY` (slug `local-emission-zones-gap-recovery`) reuses 054 for DGR 4843/2025 Annex 1: 19 rules, 6 condition sections, acquired from a municipal republication whose act text equals the official act ([workspace](../policies-and-incentives/local-emission-zones/gap-recovery/README.md)). Verified with `local-emission-zones/gap-recovery/run_sql_validation_gap_recovery.sh` in a disposable SQL Server 2022 container: v1 load twice, additive load twice (19/6), 22 additive checks, v1 loader and S08 (25/25) rerun with the additive rows present, one negative check ([log](../policies-and-incentives/local-emission-zones/gap-recovery/processed/P06_SQL_RUN.log)); no persistent deployment.

## Ownership tax benefits — DDL 058 + 060 (2026-12-02)

[058](schema/058_policy_benefits.sql) adds `wds.policy_benefits` (one row per provision text version) and a publication-safe function; legal events reuse 049. [060](schema/060_policy_benefits_validity_basis.sql) only widens the validity-basis rule (regional version-history dates and entry-into-force computed from the act's own rule); no table or column change. Verified with `ev-tax-benefits/run_sql_validation.sh` in a disposable SQL Server 2022 container: double load, 22 benefit rows and 12 events reconciled, 26 checks incl. as-of join with ev-incentives, loader negative checks ([log](../policies-and-incentives/ev-tax-benefits/processed/S07_S08_SQL_RUN_v3.log)). **S09 v2 for a defined subset only** (IT national, Piemonte, Valle d'Aosta, Trento, DE current, ES) ([certificate](../policies-and-incentives/ev-tax-benefits/CERTIFICATION.md)); no persistent deployment.

Post-S09 gap recovery (2026-12-03), no new DDL (reserved 072 unused): companion source `POLICIES_AND_INCENTIVES__EV_TAX_BENEFITS_GAP_RECOVERY` (slug `ev-tax-benefits-gap-recovery`) reuses 049, 058 and 060 for Campania l.r. 36/2020 art. 5 c. 1 (2020 wording) and its replacement by l.r. 24/2023 (2 benefit rows, 2 events). Verified with `ev-tax-benefits/gap-recovery/run_sql_validation_gap_recovery.sh` in a disposable SQL Server 2022 container: additive loader alone on 001/049/058/060, ev-incentives, v2 and additive loads twice, 22 additive checks, v2 S08 (26/26) and v2 loader rerun with the additive rows present, one negative check ([log](../policies-and-incentives/ev-tax-benefits/gap-recovery/processed/P06_SQL_RUN.log)). [Additive certificate](../policies-and-incentives/ev-tax-benefits/gap-recovery/CERTIFICATION_GAP_RECOVERY.md); no persistent deployment.

## Charging grant windows — DDL 059 (2026-12-02)

[059](schema/059_incentive_application_windows.sql) adds `wds.incentive_application_windows`; programs, events, terms and funding reuse 048–051. Verified with `charging-grants/run_sql_validation.sh` in a disposable SQL Server 2022 container (001, 048–051, 059; loader twice; joint load with ev-incentives; altered-row negative check): 4 programs, 63 events, 19 terms, 49 funding lines, 16 windows ([log](../policies-and-incentives/charging-grants/processed/S07_S08_SQL_RUN_v3.log)). **S09 v2 for a defined subset only** ([certificate](../policies-and-incentives/charging-grants/CERTIFICATION.md)); no persistent deployment.

Post-S09 gap recovery (2026-12-03), no new DDL: companion source `POLICIES_AND_INCENTIVES__CHARGING_GRANTS_GAP_RECOVERY` (slug `charging-grants-gap-recovery`) reuses 048-051 and 059 for DM Ambiente 22 dicembre 2000 (1 program, 1 event, 1 term, 1 rule-only window) and the 2018 PNIRE regional table (1 event, 57 funding lines). Verified with `charging-grants/gap-recovery/run_sql_validation_gap_recovery.sh` in a disposable SQL Server 2022 container: v2 load twice, additive load twice, additive checks, v2 loader and S08 rerun, ev-incentives source-filtered S08, one negative check ([log](../policies-and-incentives/charging-grants/gap-recovery/processed/P06_SQL_RUN.log)). The views of 051 are not source-filtered (CG-024). [Additive certificate](../policies-and-incentives/charging-grants/gap-recovery/CERTIFICATION_GAP_RECOVERY.md); no persistent deployment.

## Fleet CO2 targets — DDL 061 (2026-12-02)

[061](schema/061_fleet_co2_targets.sql) adds `wds.fleet_co2_targets` and `fleet_co2_targets_known_at(@as_of)`; legal events reuse 049. Verified with `eu-co2-standards/run_sql_validation.sh` in a disposable SQL Server 2022 container: double load (23 events, 27 targets), four negative checks, 28 checks alone and with ev-incentives, environmental-regulations and afir ([log](../policies-and-incentives/eu-co2-standards/processed/S07_S08_SQL_RUN_v2.log)). **S09 for a defined subset only** ([certificate](../policies-and-incentives/eu-co2-standards/CERTIFICATION.md)); no persistent deployment.

Post-S09 gap recovery (2026-12-03), no new DDL: companion source `POLICIES_AND_INCENTIVES__EU_CO2_STANDARDS_GAP_RECOVERY` (slug `eu-co2-standards-gap-recovery`) reuses 001/049/061 for 10 events and 28 targets (2023/1623 absolute 2025/2030 targets, 1999-2000 recommendations, super-credits). Verified with `eu-co2-standards/gap-recovery/run_sql_validation_gap_recovery.sh` in a disposable SQL Server 2022 (RTM-CU28) container on 2026-12-03: v1 and additive loaders twice, 27 checks alone and with ev-incentives, environmental-regulations and afir, three negative checks; the v1 S08 check `no_target_attached_to_another_source_event` fails by design with both sources loaded ([log](../policies-and-incentives/eu-co2-standards/gap-recovery/processed/P06_SQL_RUN.log), [additive certificate](../policies-and-incentives/eu-co2-standards/gap-recovery/CERTIFICATION_GAP_RECOVERY.md)). No persistent deployment.

Motus-E post-S09 additive S09: 1,849 facts, 241 sections, 329 snapshots, 1,207 native cells. [Certificate](../electric-mobility/motus-e-charging/gap-recovery/CERTIFICATION_POST_S09.md). No DDL change; integrated build pending.

## ev-incentives gap recovery - no new DDL (2026-12-02)

Companion source `POLICIES_AND_INCENTIVES__EV_INCENTIVES_GAP_RECOVERY` (slug `ev-incentives-gap-recovery`: `wds.data_sources` is unique on category + slug) reuses 048-051 for the 2013-2015 low-emission vehicle scheme: 4 events, 18 grant terms, 9 funding lines. A separate ID is needed because the certified `ev-incentives` loader and S08 script assert exact row counts for their own ID. Verified with `ev-incentives/gap-recovery/run_sql_validation_gap_recovery.sh` in a disposable SQL Server 2025 container: v1 load twice, additive load twice, 22 same-source/regression checks, v1 loader and cross join rerun after the additive load, one negative check. One known interaction: the v1 S08 check `known_before_first_publication` returns 18 once the additive rows exist (views are not filtered by source). [Additive certificate](../policies-and-incentives/ev-incentives/gap-recovery/CERTIFICATION_GAP_RECOVERY.md); no persistent deployment.

MIMIT charging current selected S09: 15 reports, 4,188 facts, four verified views. [Additive certificate](../electric-mobility/public-charging-costs/gap-recovery/CERTIFICATION_POST_S09.md). 001/044 unchanged; integrated build still pending.

| [056](schema/056_electricity_complementary.sql) / [057](schema/057_electricity_complementary_views.sql) | Electricity complementary and historical facts: 287,133 non-household semester, 267,750 annual components, 133,800 legacy positions. **S09; real SQL passed**, see [review](../electric-mobility/electricity-prices/gap-recovery/FINAL_CANDIDATE_20261202.md). |

| [056](schema/056_electricity_complementary.sql) / [057](schema/057_electricity_complementary_views.sql) | **S09 verified**: 688,683 additive cells, 927,768 total, three new fact tables and two exact EUR views; [certificate](../electric-mobility/electricity-prices/gap-recovery/CERTIFICATION_POST_S09.md). Integrated build pending. |

| [062](schema/062_aci_turnover.sql) / [063](schema/063_aci_turnover_views.sql) | ACI turnover source-native rows and typed count facts; **S09; actual SQL passed**. [Scope](../electric-mobility/aci-fleet/gap-recovery/TURNOVER_FINAL_CANDIDATE_20261202.md). Existing 037/038 unchanged. |

| [062](schema/062_aci_turnover.sql) / [063](schema/063_aci_turnover_views.sql) | **S09 verified**: 93,031 typed counts, 28,197 native rows, 49 snapshots; [certificate](../electric-mobility/aci-fleet/gap-recovery/CERTIFICATION_POST_S09.md). Existing 037/038 unchanged. |

## Eurostat regional transport — DDL 064 (2026-12-02)

[064](schema/064_eurostat_regional_transport.sql) adds native regional transport fact and charging/vehicle-stock numeric views; 042 unchanged. S09 596,808 additions, seven total snapshots, 601,078 combined cells; real SQL PASS. [Certificate](../electric-mobility/eurostat-charging/gap-recovery/CERTIFICATION_POST_S09.md). No persistent deployment.

## IEA supplementary trend 065 (2026-12-02)

[065](schema/065_iea_trend_supplement.sql) certified additive: 176 new documents/snapshots, 35,051 positions, five supplementary views. 043/045 unchanged. [Certificate](../electric-mobility/global-ev-trends/gap-recovery/CERTIFICATION_POST_S09.md). Persistent integrated load pending.

## IEA supplementary affordability 066 (2026-12-02)

[066](schema/066_iea_affordability_supplement.sql) certified additive: 20 snapshots/documents, 985 cells, five views including 624 existing 065 references. 043/045/065 unchanged. [Certificate](../electric-mobility/vehicle-affordability/gap-recovery/CERTIFICATION_POST_S09.md). Persistent integration pending.

## Final three mobility scope — 2026-12-03

[067](schema/067_unrae_november_native_tokens.sql) certified: 10,879 separate native PDF tokens, 177,082 combined structured positions across Ember/EAFO/UNRAE, 698 snapshots. Existing 032–036/039–040/046–047 unchanged; 67 canonical migrations. [Certificate](../electric-mobility/gap-recovery/CERTIFICATION_FINAL_THREE.md). Integrated load pending.

## B02 certified — 2026-12-03

[Independent evidence review](b02_schema_review_20261203.json). All 67 migrations / 116 batches executed together on fixed Windows PC, real SQL Server 2022 Developer 16.0.4325.4. 63 tables, 54 views bound, eight inline table-valued functions, 159 trusted CHECKs, 67 trusted FKs, all 57 catalog table targets present. One source and one snapshot seed only; zero source facts. Actual CHAR(2) probe confirms trailing spaces caused R2 metadata error. Disposable container removed. B01 retrieval remains certified; no new downloads. B03 source replay and integrated load, B04 joins, B05/B06 backup/restore remain pending. No DDL change.

## B03A staged — 2026-12-03

[First integrated source-load candidate](B03A_INTEGRATED_LOAD_20261203.md): eight fuel sources, 4,232,015 physical fact/series rows, exact source replay and two loads on a dedicated persistent local candidate instance. Actual SQL pending. B03B+ must add the other certified scopes; do not claim a complete project database. B02 DDL remains unchanged.

## B03A certified — 2026-12-03

[Independent review](b03a_review_20261203.json): R2 evidence ZIP CRC/SHA and all eight duplicate first-result JSONs match; nine snapshot path/hashes match original B01 Git audit; persistent instance identity unchanged from R1. Eight frozen raw replays and source loads PASS, 2,946 earlier facts plus 4,229,069 new facts/series, zero second inserts, 4,232,015 fact/series rows and 4,232,424 total physical rows. All six integrated join/census checks PASS; 32,320,255 Eurostat numeric cells reconstructed. B02 schema before/after equal. Data/log allocated 1,908,736/3,678,208 KiB; not a MIMIT capacity estimate. No new download; no reviewer rerun of SQL. B03A selected subset complete; B03B+ and B04–B06 open. Preserve the instance, named volume, cache and original evidence ZIPs; complete binary evidence publication pending.

## B03B staged — 2026-12-03

[Six-source candidate](B03B_INTEGRATED_LOAD_20261203.md): MIMIT daily, CIF wholesale/margins, Ember, EAFO, UNRAE. 307,914 added analytical rows/cells and 10,879 separate native tokens, expected cumulative 4,539,929 facts/series and 4,576,830 physical rows. Reuse exact B03A container/volume and cached source inputs; no new DDL or downloads. Actual SQL pending. Earlier mobility raw baseline replay and remaining adapters/mass load/B04–B06 open.

## B03B certified — 2026-12-03

[Independent evidence review](b03b_review_20261203.json): actual persistent instance PASS; ZIP SHA/CRC and all nine members verified; eight asset identities and 40 baseline export/source pins matched B01. All 63 table counts match expectation, prior nonzero analytical table counts, six joins and schema preserved, exact same instance. Six further sources integrated; 14/31 primary selected datasets, 4,539,929 analytical facts/series, 4,576,830 total physical rows, 10,879 distinct native UNRAE tokens. Zero second inserts; all reported typed checks zero. Daily and CIF original replay and latest mobility replay PASS. Mobility baseline full raw replay still pending. Data/log allocated 2,170,880/3,678,208 KiB. No new downloads or reviewer SQL rerun. B03C+ and B04–B06 open. Preserve instance, volume, cache and original evidence; binary evidence retention pending.

## B03C staged - 2026-12-03

[Four mobility scopes](B03C_INTEGRATED_LOAD_20261203.md): electricity, Motus-E, MIMIT public charging costs, Eurostat charging/regional transport. 1,534,883 analytical positions and 1,536,712 total physical rows added if the gate passes. Reuse B03B instance; real SQL pending.

## B03C R1 partial / R2 correction — 2026-12-03

[Evidence review](b03c_r1_review_20261203.json): Motus-E, MIMIT charging, Eurostat national/regional committed and exact readback twice with zero repeat inserts and reported CHECK violations; same instance, prior 63-table scope, schema and shared old-scope fingerprints preserved. 17/31 primary selected datasets, 5,185,762 physical rows. Electricity replay and table loads passed but its final MASE join raised SQL 468; transaction rolled back all 927,768 facts and six sources/six snapshots. R2 explicitly uses the existing binary collation on MASE.country_code at the comparison only, validates live collation metadata and binds the join before any load; no DDL/data edits. Reverify all four groups; three committed groups must have zero first and second inserts, then require 6,113,542 total rows. Local compilation/self-test (positive and negative metadata fixtures) PASS; real R2 SQL pending. No new download; preserve cache and instance. R2 runner blob `3ff5669714e1e763b10e0f3940587cbe238da761`.

## B03D policy block staged — 2026-12-03

[build_integrated_d.py](build_integrated_d.py) loads the Fiscal Policies & Incentives block (15 source IDs, 2,008 rows) on the persistent B03 instance after B03C and applies 068 additively. Details and the owner command: [B03D](B03D_INTEGRATED_LOAD_20261203.md). The canonical sequence is now 001-068, contiguous.

## Italian fuel excise rates — DDL 069 (2026-12-04)

[069](schema/069_fuel_excise_rates.sql) adds `wds.fuel_excise_rates`: excise rate phrases exactly as printed in Italian legal provisions, with no unit or lire/euro conversion. Key: source, snapshot SHA-256, event_code, rate_index. It has foreign keys to the setting event in 049 and to `wds.source_snapshots`. Legal events reuse 049 without change. Source: `EVENTS_AND_NEWS__POLICY_TIMELINE`, with 359 snapshots, 290 events and 421 rates (rerun of 2026-12-04, after decision D7; first proof: 340 / 276 / 380). Since S08, 069 also defines `wds.policy_timeline_events_known_at(@as_of)`, `wds.fuel_excise_rates_known_at(@as_of)` and `wds.v_policy_timeline_monthly_excise` (MASE monthly prices joined by publication date only).

Verified with `events-and-news/policy-timeline/run_sql_validation.sh` in a disposable SQL Server 2022 (RTM-CU28) container. Rerun on 2026-12-04:
- all 70 migrations applied in order;
- baseline: the 16 Category 2 loaders and 19 validators, giving exactly the 8 allowed failures listed in B03D, plus the eu-sanctions 070 loader and its 14 S07 checks;
- the policy-timeline loader run twice, the second pass inserting 0 rows;
- 12 S07 checks;
- unchanged after the load: Category 2 and eu-sanctions validator results, row checksums, the 051 views, and the 070 tables, functions and module definitions;
- a 12-row round-trip sample;
- three negative checks.

The loader's row comparison now also compares `DATALENGTH` of text columns. SQL Server ignores trailing spaces in string comparison, a gap in the first proof ([PT-016](../events-and-news/policy-timeline/DISCREPANCIES.md)). A trailing-space negative check confirms the THROW and the rollback.

See the [log](../events-and-news/policy-timeline/processed/S07_SQL_RUN.log). `initialize_schema.py` on a throwaway local clone plans 001-070: PLAN_ONLY, 70 migrations, 130 batches. S08 (`run_sql_validation.sh s08`, rerun on 2026-12-04) passed: no leakage at every publication date, separate times, and the MASE monthly join through an S08-only SQL loader of the certified CSV (740 rows). Category 2 and eu-sanctions were unchanged. See the [S08 log](../events-and-news/policy-timeline/processed/S08_SQL_RUN.log). No persistent deployment, and the B03 integrated load does not include this source.

**S09 (2026-12-04):** both runs were repeated for the certification, with the current eu-sanctions loader (307 / 466 / 310) as baseline; all checks pass and both logs are byte-identical to the rerun after D7. The source is certified as `policy-timeline-S09-v1` for 191 of 290 events and 287 of 421 rates; see the [certificate](../events-and-news/policy-timeline/CERTIFICATION.md). The other 99 events and 134 rates stay loaded but are excluded: Normattiva serves the current consolidated article, and for them that version starts after the act's entry into force, so the as-of objects would show later wording on the publication date ([PT-017](../events-and-news/policy-timeline/DISCREPANCIES.md)). The certified rows are listed in `processed/s09_certified_rows.csv`; no database column marks them. The database objects are unchanged (069 `60cd440e…c47`).

**Post-S09 (2026-12-05):** companion source `EVENTS_AND_NEWS__POLICY_TIMELINE_GAP_RECOVERY` (slug `policy-timeline-gap-recovery`) reuses 049 and 069 without new DDL for 94 additive events and 144 rate phrases (original article versions read on the Normattiva website, PT-017/PT-013). Loaded and verified in P06 (see the post-S09 section below); 57 events / 88 rates certified as `policy-timeline-S09-v1+post-s09-r1` ([post-S09 certificate](../events-and-news/policy-timeline/gap-recovery/CERTIFICATION_POST_S09.md)). [Workspace](../events-and-news/policy-timeline/gap-recovery/README.md).

## EU energy-sanctions provisions and act regimes — DDL 070 (2026-12-04)

[070](schema/070_sanction_energy_provisions.sql) adds two tables for `EVENTS_AND_NEWS__EU_SANCTIONS`. Both have foreign keys to the act event in 049; legal acts reuse `wds.policy_events` (049) without change.
- `wds.sanction_energy_provisions`: energy-trade provisions of EU sanctions acts, with the text, product terms, CN codes and dated phrases as printed (`quoted_text nvarchar(max)`). `application_date` and `transition_end_date` are each stored only with the verbatim phrase they come from (CHECK). Key: source, snapshot SHA-256, event_code, provision_ref.
- `wds.sanction_act_regimes`: one row per act event and sanctions regime (EUS-008, owner decision 2026-12-04). A filtered unique index allows one principal regime per event.

Source: 307 snapshots, 307 events, 466 provisions, 310 regime rows.

Verified with `events-and-news/eu-sanctions/run_sql_validation.sh` in a disposable SQL Server 2022 (RTM-CU28) container on 2026-12-04:
- all 70 migrations applied in order;
- the baseline was the 16 Category 2 loaders and 19 validators (exactly the 8 allowed B03D failures), plus the policy-timeline 069 loader and its 12 S07 checks;
- 0 acts shared with the 487 events of other sources, checked before loading;
- the eu-sanctions loader run twice, the second pass inserting 0 rows;
- 14 S07 checks;
- Category 2 and policy-timeline validator results, row checksums, the 051 views and `policy_timeline_events_known_at` unchanged after the load;
- the eu-sanctions rows unchanged when the Category 2 loaders run again (B03D fingerprint);
- a 12-row round-trip sample;
- four negative checks.

See the [log](../events-and-news/eu-sanctions/processed/S07_SQL_RUN.log). `initialize_schema.py` plans 001-070: PLAN_ONLY, 70 migrations, 130 batches (after the S08 objects; S07 re-proven), on a throwaway local clone. Since S08, 070 (SHA-256 `b422a8c1…8318`) also defines `wds.sanction_events_known_at(@as_of)`, `wds.sanction_energy_provisions_known_at(@as_of)`, `wds.sanction_act_regimes_known_at(@as_of)` (visibility by OJ publication date only, never `effective_date`), `wds.v_sanction_events_brent` (EIA Brent quotes before and on or after each OJ date, descriptive) and `wds.v_sanction_monthly_mase` (MASE monthly join by publication date). S08 (`run_sql_validation.sh s08`) passed: no leakage at all 179 publication dates for events, provisions and regimes, separate times, and both join views equal to values computed from the certified Brent and MASE CSVs, loaded by an S08-only SQL loader (9,132 and 740 rows). Category 2 and policy-timeline were unchanged. See the [S08 log](../events-and-news/eu-sanctions/processed/S08_SQL_RUN.log). **The canonical sequence is now 001-070, contiguous.** No persistent deployment, and the B03 integrated load does not include this source.

**S09 (2026-12-04):** both runs were repeated for the certification, with the current policy-timeline loader (290 events) as baseline and 0 acts shared with 501 other-source events; all checks pass. The source is certified as `eu-sanctions-S09-v1`; see the [certificate](../events-and-news/eu-sanctions/CERTIFICATION.md). The database objects are unchanged (070 `b422a8c1…8318`).

## MIMIT press items — DDL 071 (2026-12-04)

[071](schema/071_news_events.sql) (SHA-256 `858d78d6…cc73e`) adds four tables for `EVENTS_AND_NEWS__OFFICIAL_PRESS`. It depends on 001 and 049 and changes neither; nothing is written to `wds.policy_events`. Owner decision [D16](../events-and-news/S06_OFFICIAL_PRESS_DECISIONS_20261204.md).
- `wds.news_events`: one row per MIMIT press item, text and dates as published. PK `(source_id, source_snapshot_sha256, item_url)`, unique natural key `(source_id, publisher, item_url, published_date)`, FKs to the item and listing snapshots. CHECKs: precision `day`, `available_from_date = published_date + 1 day`, `event_date` only when extracted and not after publication.
- `wds.news_event_act_links`: confirmed links from a press item to an act in 049, with an FK to the 049 key `(source_id, source_snapshot_sha256, event_code)`.
- `wds.news_event_relevance`: keyword relevance class per `rule_version`; a filtered unique index allows one adopted rule per item.
- `wds.news_snapshot_lineage`: companion of `wds.source_snapshots` with URL, kind, bytes, raw manifest and GitHub Release asset of each snapshot (D16).
- `wds.news_events_known_at(@as_of)`, `wds.news_event_relevance_known_at(@as_of)` and `wds.news_event_act_links_known_at(@as_of)`: visibility by `available_from_date` only (links also need the act's `public_known_date`).

`item_url` is `nvarchar(400)`, not the S06 proposal `nvarchar(1024)`, which exceeds the 1,700-byte index key limit ([OP-013](../events-and-news/official-press/DISCREPANCIES.md)); the keys that contain it are `NONCLUSTERED`.

Verified with `events-and-news/official-press/run_sql_validation.sh` in a disposable SQL Server 2022 (RTM-CU28) container on 2026-12-04:
- all 71 migrations applied in order, and 071 a second time without change;
- the baseline was the 16 Category 2 loaders and 19 validators (exactly the 8 allowed B03D failures), plus the certified policy-timeline and eu-sanctions loaders (checked by SHA-256) and their 12 and 14 S07 checks;
- every one of the 7 linked acts found exactly once in `wds.policy_events` before loading (policy-timeline 1, ev-incentives 5, charging-grants 1); 0 official-press rows there;
- the loader run twice (1,889 snapshots and lineage rows, 1,799 events, 7 links, 3,598 relevance rows; second pass 0);
- 13 S07 checks, including visibility on every publication date;
- other sources' validator results, row checksums, all 808 `policy_events` rows and the 051/069/070 modules unchanged; official-press rows unchanged after the 18 baseline loaders ran again;
- full round trip of all 1,799 titles and bodies;
- 11 negative checks (trailing space, duplicate primary and natural key, FKs, CHECKs, second adopted rule).

See the [log](../events-and-news/official-press/processed/S07_SQL_RUN.log). `initialize_schema.py` on a throwaway local clone plans 001-071: PLAN_ONLY, 71 migrations, 138 batches. **The canonical sequence is now 001-071, contiguous.** No persistent deployment, and the B03 integrated load does not include this source.

## MIMIT press items monthly view — DDL 072 (2026-12-04)

[072](schema/072_official_press_monthly_view.sql) (SHA-256 `565e4d5d…fe84`) adds one view for `EVENTS_AND_NEWS__OFFICIAL_PRESS` S08 and changes no table, row or earlier object (071 stays `858d78d6…cc73e`):
- `wds.v_official_press_monthly_mase`: one row per MASE monthly price row; adopted fuel/energy press items published in the previous calendar month, counted by `available_from_date` only (usable on the month's first day), NULL where that month is outside the acquired press range (2022-10-22..2026-12-04).

Verified with `events-and-news/official-press/run_sql_validation.sh s08` in a disposable SQL Server 2022 (RTM-CU28) container on 2026-12-04: all 72 migrations, 072 a second time without change; the full S07 proof again (13/13); MASE monthly and Brent loaded by the certified eu-sanctions S08 loader and cross-checked by the policy-timeline MASE loader (0 inserts); 15/15 S08 checks (no leakage of the three 071 as-of functions on every day 2022-10-21..2026-12-06, four negative leakage checks detected, view NULL outside coverage); the view equal to values computed from the CSVs for all 740 rows; policy-timeline 8/8 and eu-sanctions 10/10 S08 checks; other sources and official-press rows unchanged. See the [S08 log](../events-and-news/official-press/processed/S08_SQL_RUN.log). `initialize_schema.py` on a throwaway local clone plans 001-072: PLAN_ONLY, 72 migrations, 139 batches. **The canonical sequence is now 001-072, contiguous.** No persistent deployment, and the B03 integrated load does not include this source.

**S09 (2026-12-04):** both runs were repeated for the certification in fresh disposable containers; all checks pass (13/13 S07, 15/15 S08). The S07 run now applies all 72 migrations, because 072 exists since S08: its log differs from the S07-stage log only in the migration count and in the module-definition state row, which now also counts the 072 view. The S08 log is byte-identical. The source is certified as `official-press-S09-v1` for 1,769 of 1,799 items, 3 of 7 links and 1,769 adopted relevance rows; see the [certificate](../events-and-news/official-press/CERTIFICATION.md). The 30 items updated after publication (OP-015) and the `DD_20240612` link (OP-014) stay loaded but are excluded, listed in `processed/s09_certified_rows.csv`; 072 counts the 5 excluded fuel/energy items in 10 of its rows. The database objects are unchanged (071 `858d78d6…cc73e`, 072 `565e4d5d…fe84`).

**Post-S09 P02-P05 (2026-12-05), not loaded:** companion source `EVENTS_AND_NEWS__OFFICIAL_PRESS_GAP_RECOVERY` (slug `official-press-gap-recovery`) reuses 071 without new DDL for 1 item published after the v1 listing read (relevance v2 `not_relevant`, no act link). P06 decision (2026-12-05): **not loaded** (not relevant; raw upload declined, D24); official-press post-S09 reviewed with no additions ([post-S09 certificate](../events-and-news/official-press/gap-recovery/CERTIFICATION_POST_S09.md)). [Workspace](../events-and-news/official-press/gap-recovery/README.md).

## OPEC releases, decisions and production tables — DDL 073 (2026-12-05)

[073](schema/073_market_events.sql) (SHA-256 `190960e1…2b617b`) adds four tables and three as-of functions for `EVENTS_AND_NEWS__OPEC_DECISIONS`. It depends only on 001 and changes nothing there; `wds.policy_events` is not used. Number 073 was the next free one: it had been reserved for the local-emission-zones gap recovery, which wrote no DDL (see above). Decisions [D19](../events-and-news/S02_OPEC_TERMS_DECISION_20261204.md) (minimal attributed facts, OPEC files local only), [D21](../events-and-news/S06_OPEC_DECISIONS_20261205.md) (availability) and [D22](../events-and-news/S06_OPEC_DECISIONS_20261205.md).
- `wds.market_events`: one row per OPEC release, PK `(source_id, release_key)`, one release per page snapshot, FK to the release page; CHECK `available_from_date = published_date + 1 day`, event date only with its phrase and not after publication, attribution "Source: OPEC. © OPEC" on every row.
- `wds.market_event_decisions`: one row per decision clause (rules v2), PK `+ decision_index`; `certifiable = 1` only for `owner_review` `sample_checked_ok` / `accepted_by_sample` (OD-020).
- `wds.market_event_quantities`: one row per production-table cell, PK `+ table_ref, row, col`, FK to the file it was read from; values and units as printed (inferred unit only `tb/d`), `certifiable = 0` exactly where flagged (OD-013, OD-018).
- `wds.market_event_snapshot_lineage`: companion of `wds.source_snapshots` with URL, kind, size, raw manifest and `storage = owner_local_only (D19)` (no Release asset).
- `wds.market_events_known_at(@as_of)`, `wds.market_event_decisions_known_at(@as_of)`, `wds.market_event_quantities_known_at(@as_of)`: visibility by `available_from_date` only.

Verified with `events-and-news/opec-decisions/run_sql_validation.sh` in a disposable SQL Server 2022 (RTM-CU28) container on 2026-12-05: all 73 migrations in order, 073 a second time without change; loader twice (296 snapshots, 296 lineage, 240 releases, 142 decisions, 2,250 cells; second pass 0); 14/14 S07 checks; every stored row equal to the CSVs and manifests; 14 negative checks; rows of other sources and modules outside 073 unchanged. The Category 2, policy-timeline, eu-sanctions and official-press loaders were not run in that database (073 does not depend on them). See the [log](../events-and-news/opec-decisions/processed/S07_SQL_RUN.log). `initialize_schema.py` on a throwaway local clone plans 001-073: PLAN_ONLY, 73 migrations, 146 batches. **The canonical sequence is now 001-073, contiguous.** No persistent deployment, and the B03 integrated load does not include this source.

## OPEC decision analysis views — DDL 074 (2026-12-05)

[074](schema/074_opec_decisions_analysis_views.sql) (SHA-256 `87227ae9…1dec`) adds one function and four views for `EVENTS_AND_NEWS__OPEC_DECISIONS` S08. It reads 073 and 020 and changes no table, row or earlier object (073 stays `190960e1…2b617b`). Number 074 was the next free one (001-073 contiguous, no collision). Names start with `opec_` / `v_opec_`, so they never match the 073 name patterns used by the S07 checks.
- `wds.opec_decisions_first_publication_known_at(@as_of)` and `wds.v_opec_decisions_first_publication`: every decision row with `repeat_rule_v1` (same type, available the same day or the day before, identical clause or same quantity, unit and effective date) and `is_first_publication`; only rows available on `@as_of` are compared; nothing is deleted. 3 repeats, 139 first publications.
- `wds.v_opec_decisions_monthly`: one row per month of `available_from_date` (2002-03..2026-11, 297 rows): releases, certifiable decisions, first publications by type, signed changes summed only within one printed unit (`mb/d`, `thousand barrels per day`; no conversion), certifiable and restricted table cells.
- `wds.v_opec_target_production_country_month`: certifiable country cells (ISO 3166-1 alpha-3) of `required_production` / `production_level`, unit exactly `tb/d`, one stated month (732 cells, 2021-11..2026-08), with `known_at_month_start` and `latest_known_at_month_start` (no later release used).
- `wds.v_opec_target_vs_eia_country_month`: the same rows next to EIA monthly production of the same country and month (020; crude incl. lease condensate, thousand barrels per day) and `ratio_eia_to_target`; descriptive, not a forecasting feature (EIA rows carry no release date).

Verified with `events-and-news/opec-decisions/run_sql_validation.sh s08` in a disposable SQL Server 2022 (RTM-CU28) container on 2026-12-05: all 74 migrations in order, 073 and 074 a second time without change; the full S07 proof again (14/14, round trip, 14 negative checks); Brent (9,132) and MASE monthly (740) loaded by the certified eu-sanctions S08 loader and EIA production (522 series, 117,527 facts) by an S08-only loader generated from the certified Category 1 files, each twice (second pass 0); 22/22 S08 checks (leakage at every month boundary and publication date, month-end publications in the next month, geography, month grain, scale, restricted rows); both main views equal to values computed from the CSVs; opec-decisions and partner rows unchanged. See the [S08 log](../events-and-news/opec-decisions/processed/S08_SQL_RUN.log). `initialize_schema.py` on a throwaway local clone plans 001-074: PLAN_ONLY, 74 migrations, 151 batches (074: 5). **The canonical sequence is now 001-074, contiguous.** No persistent deployment, and the B03 integrated load does not include this source.

## OPEC target views v2 — DDL 075 (2026-12-05)

[075](schema/075_opec_target_views_v2.sql) (SHA-256 `905aeeca…94b20c`) applies owner decision [D23](../events-and-news/S08_OPEC_DECISIONS_20261205.md) item 2 for `EVENTS_AND_NEWS__OPEC_DECISIONS`: the printed unit `kbd` is another spelling of `tb/d`, with no numeric conversion. It adds two views and changes no table, row or earlier object (073 `190960e1…2b617b`, 074 `87227ae9…1dec` unchanged; the 074 views stay `tb/d` only). Number 075 was the next free one (001-074 contiguous, no collision); `-text` in `schema/.gitattributes`.
- `wds.v_opec_target_production_country_month_v2`: as the 074 target view, with unit `tb/d` or `kbd` and a column `unit_as_printed` (the facts keep `kbd`); `t/b`, `b/d`, ranges and headers without one stated month stay out (D23 item 3). 796 cells (732 `tb/d` + 64 `kbd`), `latest_known_at_month_start` over both spellings.
- `wds.v_opec_target_vs_eia_country_month_v2`: the same rows next to EIA monthly production (020), descriptive only.

D23 items 1 and 4 need no object: `wds.v_opec_decisions_monthly` (074) already counts first publications only and sums signed changes per printed unit. Verified with `events-and-news/opec-decisions/run_sql_validation.sh s08` in a disposable SQL Server 2022 (RTM-CU28) container on 2026-12-05: all 75 migrations, 074 and 075 a second time unchanged; 28/28 S08 checks (6 for 075: v2 = v1 + 64 `kbd` cells with value and unit as stored, excluded kinds absent, as-of equality at 689 boundaries, latest-known rule, EIA join and scale); all 796 v2 cells equal to values computed from the CSVs. See the [S08 log](../events-and-news/opec-decisions/processed/S08_SQL_RUN.log). `initialize_schema.py` was not rerun for 075. **The canonical sequence is now 001-075, contiguous.** No persistent deployment.

**S09 · Analysis Ready (2026-12-05, human review approved by the owner 2026-12-05):** the S07 run was repeated (75 migrations, 14/14, ALL CHECKS PASSED) and the S08 run above is the regression run; certificate `opec-decisions-S09-v1` prepared for 240 releases, 142 decisions and 2,175 of 2,250 cells, with the 75 OD-013/OD-018 cells excluded ([certificate](../events-and-news/opec-decisions/CERTIFICATION.md)). Its human-review section is empty: the source is not yet S09 · Analysis Ready. Database objects unchanged by S09.

## Category 5 post-S09 — DDL 076 and 077, P06 SQL gates (2026-12-05)

Numbers 076 and 077 were the next free ones (001-075 contiguous, no collision); both `-text` in `schema/.gitattributes`.

- [076](schema/076_sanction_provisions_by_reference.sql) (SHA-256 `946be031…5c7004`) adds `wds.sanction_energy_provisions_by_reference` and `wds.sanction_energy_provisions_by_reference_known_at(@as_of)` for the 7 EUS-005 rows of `EVENTS_AND_NEWS__EU_SANCTIONS` whose product terms come from the provision the act amends or renews (rule `by_reference_v1`, CK on `product_terms_basis`). Not 070: 070 keeps terms printed in the provision and the certified v1 loader asserts 466 rows. Changes no earlier object; 049 is only referenced by FK.
- [077](schema/077_policy_timeline_monthly_view_act_key.sql) (SHA-256 `cb0cf860…bc5e20`) redefines `wds.v_policy_timeline_monthly_excise` (069) with an act key that is never negative (PT-018: the 069 expression raised Msg 537 in a cumulative database holding eu-sanctions codes). Same columns and, for policy-timeline codes, the same results (checked on all 740 MASE rows); no table, row or function changed; the 069 file is unchanged.

P06 gates, each in a disposable SQL Server 2022 (RTM-CU28) 16.0.4325.4 container from the local image (no published port, removed afterwards), on a fresh database with Category 2 (16 loaders) and the certified Category 5 loaders as baseline:

| Dataset | Run | Result |
| --- | --- | --- |
| policy-timeline | `events-and-news/gap-recovery/run_p06_sql.sh policy-timeline`, 77 migrations | companion loader 144 / 94 / 144, second pass 0; 16/16 checks; exact readback 94 + 144 rows; MASE join 740 rows; 6 negative checks; every other source unchanged; [log](../events-and-news/policy-timeline/gap-recovery/P06_SQL_RUN.log) |
| eu-sanctions | `… run_p06_sql.sh eu-sanctions`, 77 migrations | 076 loader 7, second pass 0; 11/11 checks; exact readback; EUS-G6 join 1,228 rows in SQL; 5 negative checks; every other source unchanged; [log](../events-and-news/eu-sanctions/gap-recovery/P06_SQL_RUN.log) |
| official-press | v1 `run_sql_validation.sh s08`, 76 migrations | bounded regression of the certified scope, ALL CHECKS PASSED; [log](../events-and-news/official-press/gap-recovery/P06_SQL_RUN.log) |
| opec-decisions | v1 `run_sql_validation.sh s08`, 76 migrations | bounded regression of the certified scope, ALL CHECKS PASSED; [log](../events-and-news/opec-decisions/gap-recovery/P06_SQL_RUN.log) |

Effect on a v1 validator: once the policy-timeline companion is loaded, `validate_policy_timeline_s07.sql` `no_act_urn_shared_with_another_source` returns FAIL (the companion shares v1 URNs by design); the post-S09 check `v1_no_act_urn_shared_except_with_gr_companion` replaces it. Category close (2026-12-05): B01-B06 PASS from GitHub for the Category 5 integrated scope (77 migrations, 76 tables, 145,195 rows; backup asset `WDS_cat5_close_7647e288d100_20261205T174319Z.bak`, SHA-256 `02198d80…3fed`, private Release `events-and-news-category-close-20261205`, restored independently); opec-decisions originals stay local (D19). [CATEGORY_CLOSE_20261205.md](../events-and-news/gap-recovery/CATEGORY_CLOSE_20261205.md). This is a Category 5 release, not the project-wide integrated database; no persistent deployment.

## B03C certified — 2026-12-05

[Independent evidence review](b03c_review_20261205.json): B03C R2 actual SQL PASS on the same persistent instance. ZIP SHA/CRC and ten members verified; eight asset identities match B01; previous B03B counts, joins, schema, shared fingerprints and R1 input evidence reconciled. All four original replays, exact readbacks twice and 29 reported CHECK predicate evaluations PASS; all repeated inserts zero, and Motus-E, MIMIT charging and Eurostat first inserts on R2 also zero. Electricity 927,768 positions and 12 provenance rows added, actual binary-collation join 444 pairs. All 63 table counts equal expected, 6,113,542 physical rows, 18/31 originally selected primary datasets. 23 source IDs / 1,268 snapshots. Data/log allocated 2,760,704/3,678,208 KiB. No new release downloads or reviewer SQL rerun. B03D policy additive block, remaining mobility and MIMIT historical scopes, full baseline replay, B04–B06 and binary evidence publication remain open.

## B03D R2 guarded — 2026-12-05

[Execution contract](B03D_INTEGRATED_LOAD_20261203.md#b03d-r2-guarded-execution--2026-12-05): exact certified B03C prerequisite; audit updated 1,284-file policy subtree and 268 snapshot references, checksum-protected local checkpoint before 068, fresh isolated SQL sessions for pinned loaders and validators, full additive schema delta and content fingerprints. No policy data or DDL changes. Actual persistent SQL pending; full raw replay and B04-B06 open.

## B03E1 certified / B03E2 staged — 2026-12-05

[IEA evidence](b03e1_review_20261205.json) confirms both frozen baseline and supplement scopes, all 17 views and exact second readbacks. [ACI streaming candidate](B03E2_INTEGRATED_LOAD_20261205.md) uses existing 037/038/062/063 without DDL. Final release/restore remain pending.

## B03E2 certified / B03F0 staged — 2026-12-05

**Persistent build checkpoint (2026-12-05):** B03E2 PASS, 29/31 frozen primary datasets, 13,748,528 physical rows, 64 tables, migrations 001–068, 44 source IDs and 1,885 snapshots. [Independent evidence review](b03e2_review_20261205.json). [B03F0 capacity trial](b03f0_review_20261208.json) PASS; [B03F1 first persistent quarter](B03F1_INTEGRATED_LOAD_20261208.md) staged. Residual raw replay and B04–B06 remain open. Later categories and migrations 069+ are separate from this frozen build. No published final database/restore claim.
ACI existing 037/038/062/063 populated; no logical DDL changes. B03F0 measures PAGE compression of existing MIMIT indexes in a temporary database, leaving the persistent instance unchanged.

Current routing: [63 catalog records mapped to the 42 active datasets and one exclusion](audit/DATASET_SOURCE_ROUTING_20261208.json). This is a static routing census, not proof of actual complete loader coverage.

## B03F0 PASS / B03F1 candidate — 2026-12-08

**Capacity checkpoint (2026-12-08):** [B03F0 PASS](b03f0_review_20261208.json), 10,408,803 original rows, six PAGE indexes, measured 7.747 GB to 0.868 GB, no change to B03E2. Estimated 40.43 GB additional full-history indexes/data, 178.41 GB host free after trial; one-quarter extrapolation only. [B03F1 first persistent quarter](B03F1_INTEGRATED_LOAD_20261208.md) staged, real SQL pending. Persistent census remains 29/31, 13,748,528 rows; remaining categories and final restore open.

## DB01 / DB02 receiving workstream — 2026-12-09

[Static final reconciliation PASS](db01_static_reconciliation_20261209.json): 1,392/1,392 path/blob references, 1,025 distinct paths, 81 migrations with prior 001–068 identical; all 94 MIMIT original manifest bindings match. [Global implementation and execution contract](GLOBAL_DB_IMPLEMENTATION_20261209.md). The [cumulative loader](db02_mimit_cumulative.py) replaces manual B03F1 execution; first 2019Q1 capacity gate then all remaining 46 pairs automatically, with restart-safe daily transactions and durable quarter evidence. Real DB01 live check, compile/self-test, incremental PAGE and SQL proof pending; no new persistent data claim. C4/C5 and final B04–B06 open.
