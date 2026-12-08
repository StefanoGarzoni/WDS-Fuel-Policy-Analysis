# Current SQL architecture — static inventory (2026-12-08)

**Review checkpoint, not final M3/M4 approval.** All 81 numbered migration blobs read; 1261 column definitions, 95 tables, 70 views, 22 functions, 113 declared foreign-key relationships after applying 11 ALTER TABLE operations. Schema files remain authoritative. No new SQL execution or integrated database census.

[Machine-readable table dictionary](audit/SQL_TABLE_DICTIONARY_20261208.json) · [DDL census and catalog associations](audit/DDL_STATIC_CENSUS_20261208.json) · [Historical design/evidence ER](ER.md)

## Table registry

| Table (wds schema) | Creation | Final primary key | FK parent tables | Role |
| --- | --- | --- | --- | --- |
| `data_sources` | [001](schema/001_provenance.sql) | `source_id` | — | SHARED_SOURCE_REGISTRY |
| `source_snapshots` | [001](schema/001_provenance.sql) | `source_id, snapshot_sha256` | `data_sources` | SHARED_PROVENANCE_REGISTRY |
| `fuel_prices` | [002](schema/002_fuel_prices.sql) | `source_id, country_code, period_start, frequency, fuel_type, fuel_grade, service_mode` | `source_snapshots` | Shared source-aware table |
| `station_fuel_prices` | [007](schema/007_station_fuel_prices.sql) | `source_id, snapshot_date, station_id, source_fuel_label_sha256, is_self` | `source_snapshots` | Shared source-aware table |
| `station_registry_snapshots` | [008](schema/008_station_registry_snapshots.sql) | `source_id, snapshot_date, station_id` | `source_snapshots`, `stations` | Shared source-aware table |
| `stations` | [008](schema/008_station_registry_snapshots.sql) | `station_id` | — | Catalogued source table |
| `exchange_rates` | [010](schema/010_exchange_rates.sql) | `source_id, quote_date, base_currency, quote_currency` | `source_snapshots` | Catalogued source table |
| `oil_market_prices` | [012](schema/012_oil_market_prices.sql) | `source_id, observation_date, commodity_code, quote_currency, quote_unit` | `source_snapshots` | Catalogued source table |
| `eu_oil_bulletin_fx_references` | [015](schema/015_eu_oil_bulletin_prices.sql) | `source_id, period_start, geography_code, source_price_sheet` | `source_snapshots` | SOURCE_SPECIFIC_FX_REFERENCE |
| `eu_oil_bulletin_prices` | [015](schema/015_eu_oil_bulletin_prices.sql) | `source_id, period_start, geography_code, product_code, tax_status` | `source_snapshots` | Catalogued source table |
| `oil_supply_month_calendar` | [017](schema/017_eurostat_oil_supply.sql) | `dataset_code, period_start` | — | DERIVED_CALENDAR |
| `oil_supply_nonzero` | [017](schema/017_eurostat_oil_supply.sql) | `dataset_code, original_series_key, period_start` | `source_snapshots` | Catalogued source table |
| `oil_supply_zero_runs` | [017](schema/017_eurostat_oil_supply.sql) | `dataset_code, original_series_key, first_period` | `source_snapshots` | Catalogued source table |
| `oil_production` | [020](schema/020_eia_opec_crude_production.sql) | `source_id, original_series_id, period_start` | `oil_production_series`, `source_snapshots` | Catalogued source table |
| `oil_production_series` | [020](schema/020_eia_opec_crude_production.sql) | `source_id, original_series_id` | `source_snapshots` | Catalogued source table |
| `refinery_capacity` | [022](schema/022_undata_refinery_capacity.sql) | `source_id, country_or_area_original, year` | `source_snapshots` | Catalogued source table |
| `reported_fuel_market_observations` | [026](schema/026_reported_fuel_market_observations.sql) | `observation_id` | `source_snapshots` | Shared source-aware table |
| `reported_fuel_market_recovery_observations` | [028](schema/028_reported_fuel_market_recovery.sql) | `observation_id` | `source_snapshots` | Shared source-aware table |
| `electricity_prices` | [030](schema/030_electricity_prices.sql) | `source_id, source_snapshot_sha256, frequency, siec, consumption, unit, tax, currency, geo, period` | `source_snapshots` | Catalogued source table |
| `ev_registrations` | [032](schema/032_ev_registrations.sql) | `source_id, source_snapshot_sha256, area, area_type, frequency, source_date, drivetrain` | `source_snapshots` | Catalogued source table |
| `ev_fleet_impact` | [033](schema/033_ev_fleet_impact.sql) | `source_id, source_snapshot_sha256, area, area_type, latest_date` | `source_snapshots` | Catalogued source table |
| `unrae_registration_observations` | [035](schema/035_unrae_registration_observations.sql) | `source_id, cell_id` | `unrae_report_snapshots` | Catalogued source table |
| `unrae_report_snapshots` | [035](schema/035_unrae_registration_observations.sql) | `source_id, snapshot_sha256` | `source_snapshots` | Catalogued source table |
| `aci_snapshot_metadata` | [037](schema/037_aci_vehicle_fleet.sql) | `source_id, snapshot_sha256` | `source_snapshots` | Catalogued source table |
| `aci_source_rows` | [037](schema/037_aci_vehicle_fleet.sql) | `sheet_id, row_no` | `aci_source_sheets` | Catalogued source table |
| `aci_source_sheets` | [037](schema/037_aci_vehicle_fleet.sql) | `sheet_id` | `source_snapshots` | Catalogued source table |
| `aci_stock_matrix_rows` | [037](schema/037_aci_vehicle_fleet.sql) | `sheet_id, row_no` | `aci_source_rows` | Catalogued source table |
| `vehicle_fleet` | [037](schema/037_aci_vehicle_fleet.sql) | `source_id, fact_id` | `source_snapshots`, `aci_source_rows` | Shared source-aware table |
| `charging_infrastructure` | [039](schema/039_charging_infrastructure.sql) | `source_id, document_id, row_no, column_no` | `charging_source_documents` | Shared source-aware table |
| `charging_source_documents` | [039](schema/039_charging_infrastructure.sql) | `source_id, document_id` | `source_snapshots` | Shared source-aware table |
| `eafo_companion_observations` | [039](schema/039_charging_infrastructure.sql) | `source_id, document_id, row_no, column_no` | `charging_source_documents` | Catalogued source table |
| `motus_workbook_cells` | [041](schema/041_motus_workbook_native.sql) | `source_id, document_id, row_no, column_no` | `charging_source_documents` | Catalogued source table |
| `eurostat_charging_observations` | [042](schema/042_eurostat_charging.sql) | `source_id, source_snapshot_sha256, dataset_code, frequency, dimension_code, member_code, geo, observation_year, unit` | `source_snapshots` | Catalogued source table |
| `iea_ev_observations` | [043](schema/043_iea_ev_observations.sql) | `source_id, source_snapshot_sha256, locator` | `source_snapshots` | Shared source-aware table |
| `mimit_charging_observations` | [044](schema/044_mimit_charging.sql) | `source_id, source_snapshot_sha256, locator` | `mimit_charging_reports` | Catalogued source table |
| `mimit_charging_reports` | [044](schema/044_mimit_charging.sql) | `source_id, source_snapshot_sha256` | `source_snapshots` | Catalogued source table |
| `iea_chart_documents` | [045](schema/045_iea_affordability.sql) | `source_id, source_snapshot_sha256` | `source_snapshots` | Catalogued source table |
| `iea_chart_observations` | [045](schema/045_iea_affordability.sql) | `source_id, source_snapshot_sha256, representation, source_row, source_column, component` | `iea_chart_documents` | Catalogued source table |
| `unrae_european_market_observations` | [047](schema/047_unrae_european_market_observations.sql) | `source_id, cell_id` | `unrae_report_snapshots` | Catalogued source table |
| `incentive_programs` | [048](schema/048_incentive_programs.sql) | `source_id, source_snapshot_sha256, program_code` | `source_snapshots` | Shared source-aware table |
| `policy_events` | [049](schema/049_policy_events.sql) | `source_id, source_snapshot_sha256, event_code` | `source_snapshots` | Shared source-aware table |
| `incentive_funding` | [050](schema/050_incentive_grant_terms.sql) | `source_id, source_snapshot_sha256, funding_id` | `policy_events` | Shared source-aware table |
| `incentive_grant_terms` | [050](schema/050_incentive_grant_terms.sql) | `source_id, source_snapshot_sha256, term_id` | `policy_events` | Shared source-aware table |
| `incentive_utilization` | [052](schema/052_incentive_utilization.sql) | `source_id, source_snapshot_sha256, observation_id` | `source_snapshots` | Catalogued source table |
| `vehicle_regulation_obligations` | [053](schema/053_vehicle_regulation_obligations.sql) | `source_id, source_snapshot_sha256, obligation_id` | `source_snapshots`, `policy_events` | Shared source-aware table |
| `access_restriction_conditions` | [054](schema/054_access_restrictions.sql) | `source_id, source_snapshot_sha256, act_code, condition_type` | `source_snapshots` | Catalogued source table |
| `access_restriction_zone_municipalities` | [054](schema/054_access_restrictions.sql) | `source_id, source_snapshot_sha256, zone_code, list_position` | `source_snapshots` | AUXILIARY_POLICY_GEOGRAPHY |
| `access_restrictions` | [054](schema/054_access_restrictions.sql) | `source_id, source_snapshot_sha256, restriction_id` | `source_snapshots` | Shared source-aware table |
| `charging_obligations` | [055](schema/055_charging_obligations.sql) | `source_id, source_snapshot_sha256, obligation_id` | `source_snapshots`, `policy_events` | Shared source-aware table |
| `electricity_historical_annex` | [056](schema/056_electricity_complementary.sql) | `source_id, source_snapshot_sha256, frequency, product, consom, unit, tax, currency, geo, period` | `source_snapshots` | Shared source-aware table |
| `electricity_nonhousehold_prices` | [056](schema/056_electricity_complementary.sql) | `source_id, source_snapshot_sha256, frequency, siec, consumption, unit, tax, currency, geo, period` | `source_snapshots` | Catalogued source table |
| `electricity_price_components` | [056](schema/056_electricity_complementary.sql) | `source_id, source_snapshot_sha256, frequency, consumption, component, currency, geo, period` | `source_snapshots` | Shared source-aware table |
| `policy_benefits` | [058](schema/058_policy_benefits.sql) | `source_id, source_snapshot_sha256, benefit_code` | `source_snapshots` | Shared source-aware table |
| `incentive_application_windows` | [059](schema/059_incentive_application_windows.sql) | `source_id, source_snapshot_sha256, window_id` | `policy_events` | Shared source-aware table |
| `fleet_co2_targets` | [061](schema/061_fleet_co2_targets.sql) | `source_id, source_snapshot_sha256, target_id` | `source_snapshots`, `policy_events` | Shared source-aware table |
| `aci_turnover_observations` | [062](schema/062_aci_turnover.sql) | `source_id, fact_id` | `source_snapshots` | Shared source-aware table |
| `aci_turnover_source_rows` | [062](schema/062_aci_turnover.sql) | `source_id, source_snapshot_sha256, member_sha256, sheet, row_no` | `source_snapshots` | Shared source-aware table |
| `eurostat_regional_transport` | [064](schema/064_eurostat_regional_transport.sql) | `source_id, source_snapshot_sha256, dataset_code, flat_index` | `source_snapshots` | Catalogued source table |
| `iea_trend_supplement_cells` | [065](schema/065_iea_trend_supplement.sql) | `source_id, source_snapshot_sha256, locator` | `iea_trend_supplement_documents` | Catalogued source table |
| `iea_trend_supplement_documents` | [065](schema/065_iea_trend_supplement.sql) | `source_id, source_snapshot_sha256` | `source_snapshots` | Catalogued source table |
| `iea_affordability_supplement_cells` | [066](schema/066_iea_affordability_supplement.sql) | `source_id, source_snapshot_sha256, locator` | `iea_affordability_supplement_documents` | Catalogued source table |
| `iea_affordability_supplement_documents` | [066](schema/066_iea_affordability_supplement.sql) | `source_id, source_snapshot_sha256` | `source_snapshots` | Catalogued source table |
| `unrae_november_native_tokens` | [067](schema/067_unrae_november_native_tokens.sql) | `source_id, source_snapshot_sha256, page, line_no, token_no` | `unrae_report_snapshots` | Catalogued source table |
| `incentive_utilization_reported` | [068](schema/068_incentive_utilization_reported.sql) | `source_id, source_snapshot_sha256, observation_id` | `source_snapshots` | Catalogued source table |
| `fuel_excise_rates` | [069](schema/069_fuel_excise_rates.sql) | `source_id, source_snapshot_sha256, event_code, rate_index` | `source_snapshots`, `policy_events` | Shared source-aware table |
| `sanction_act_regimes` | [070](schema/070_sanction_energy_provisions.sql) | `source_id, source_snapshot_sha256, event_code, regime` | `policy_events` | Catalogued source table |
| `sanction_energy_provisions` | [070](schema/070_sanction_energy_provisions.sql) | `source_id, source_snapshot_sha256, event_code, provision_ref` | `source_snapshots`, `policy_events` | Catalogued source table |
| `news_event_act_links` | [071](schema/071_news_events.sql) | `source_id, source_snapshot_sha256, item_url, act_key, linked_source_id, linked_event_code` | `news_events`, `policy_events` | Catalogued source table |
| `news_event_relevance` | [071](schema/071_news_events.sql) | `source_id, source_snapshot_sha256, item_url, rule_version` | `news_events` | Shared source-aware table |
| `news_events` | [071](schema/071_news_events.sql) | `source_id, source_snapshot_sha256, item_url` | `source_snapshots` | Shared source-aware table |
| `news_snapshot_lineage` | [071](schema/071_news_events.sql) | `source_id, snapshot_sha256` | `source_snapshots` | Catalogued source table |
| `market_event_decisions` | [073](schema/073_market_events.sql) | `source_id, release_key, decision_index` | `market_events`, `source_snapshots` | Catalogued source table |
| `market_event_quantities` | [073](schema/073_market_events.sql) | `source_id, release_key, table_ref, row, col` | `market_events`, `source_snapshots` | Catalogued source table |
| `market_event_snapshot_lineage` | [073](schema/073_market_events.sql) | `source_id, snapshot_sha256` | `source_snapshots` | Catalogued source table |
| `market_events` | [073](schema/073_market_events.sql) | `source_id, release_key` | `source_snapshots` | Catalogued source table |
| `sanction_energy_provisions_by_reference` | [076](schema/076_sanction_provisions_by_reference.sql) | `source_id, source_snapshot_sha256, event_code, provision_ref` | `policy_events` | Catalogued source table |
| `fuel_demand` | [078](schema/078_fuel_demand.sql) | `source_id, fact_value_id` | `data_sources` | Shared source-aware table |
| `fuel_demand_core_map` | [078](schema/078_fuel_demand.sql) | `source_id, month, product, family` | `fuel_demand` | MASE_CORE_REFERENCE_MAP |
| `fuel_demand_decisions` | [078](schema/078_fuel_demand.sql) | `source_id, observation_key` | `data_sources`, `fuel_demand` | RESOLUTION_DECISIONS |
| `fuel_demand_evidence` | [078](schema/078_fuel_demand.sql) | `evidence_id` | `fuel_demand`, `source_snapshots` | Shared source-aware table |
| `cat4_document_cells` | [079](schema/079_cat4_document_native.sql) | `cell_key` | `cat4_document_objects` | Shared source-aware table |
| `cat4_document_objects` | [079](schema/079_cat4_document_native.sql) | `object_key` | `source_snapshots` | DOCUMENT_PROVENANCE |
| `cat4_euro_axis` | [080](schema/080_cat4_native_scopes.sql) | `scope_id, batch_no, pos` | `cat4_native_batches` | Shared source-aware table |
| `cat4_euro_missing` | [080](schema/080_cat4_native_scopes.sql) | `scope_id, batch_no, row_id, first_pos` | `cat4_euro_series`, `cat4_euro_axis` | Shared source-aware table |
| `cat4_euro_numeric` | [080](schema/080_cat4_native_scopes.sql) | `scope_id, batch_no, row_id, pos` | `cat4_euro_series`, `cat4_euro_axis` | Shared source-aware table |
| `cat4_euro_series` | [080](schema/080_cat4_native_scopes.sql) | `scope_id, batch_no, row_id` | `cat4_native_batches` | Shared source-aware table |
| `cat4_istat_binding` | [080](schema/080_cat4_native_scopes.sql) | `scope_id, batch_no, response_sha, ordinal` | `cat4_istat_series`, `cat4_istat_response` | Shared source-aware table |
| `cat4_istat_obs` | [080](schema/080_cat4_native_scopes.sql) | `scope_id, batch_no, sid, period` | `cat4_istat_series` | Shared source-aware table |
| `cat4_istat_response` | [080](schema/080_cat4_native_scopes.sql) | `scope_id, batch_no, response_sha` | `cat4_native_batches` | Shared source-aware table |
| `cat4_istat_series` | [080](schema/080_cat4_native_scopes.sql) | `scope_id, batch_no, sid` | `cat4_native_batches` | Shared source-aware table |
| `cat4_native_batches` | [080](schema/080_cat4_native_scopes.sql) | `scope_id, batch_no` | `cat4_native_scopes` | NATIVE_SCOPE_REGISTRY |
| `cat4_native_originals` | [080](schema/080_cat4_native_scopes.sql) | `scope_id, original_sha, role` | `cat4_native_scopes`, `source_snapshots` | NATIVE_SCOPE_REGISTRY |
| `cat4_native_scopes` | [080](schema/080_cat4_native_scopes.sql) | `scope_id` | `data_sources` | NATIVE_SCOPE_REGISTRY |
| `cat4_oil_revision_pairs` | [081](schema/081_cat4_oil_revision_overlay.sql) | `pair_key` | `source_snapshots` | CANDIDATE_OIL_OVERLAY |
| `cat4_oil_revisions` | [081](schema/081_cat4_oil_revision_overlay.sql) | `revision_key` | `cat4_oil_revision_pairs` | CANDIDATE_OIL_OVERLAY |

## Auxiliary and shared roles

The source catalog's `sql_target` is a compact routing description, not a complete list of all physical tables written by loaders. These 13 additional roles are documented without altering source IDs or inventing a physical feed:

| Table | Role | Association / restriction |
| --- | --- | --- |
| `wds.data_sources` | SHARED_SOURCE_REGISTRY | Physical source identities only; excluded GDELT and logical oil consumer not automatically seeded. |
| `wds.source_snapshots` | SHARED_PROVENANCE_REGISTRY | All physical-source snapshots, immutable hash. Do not equate retrieval with publication. |
| `wds.access_restriction_zone_municipalities` | AUXILIARY_POLICY_GEOGRAPHY | LEZ baseline/companion scope; exact source rows and active mapping require loader evidence. |
| `wds.eu_oil_bulletin_fx_references` | SOURCE_SPECIFIC_FX_REFERENCE | EC Bulletin FX reference, not ECB FX or independently harmonized currency series. |
| `wds.oil_supply_month_calendar` | DERIVED_CALENDAR | Helper for the frozen Category 1 oil zero-run expansion; not a new source fact. |
| `wds.fuel_demand_decisions` | RESOLUTION_DECISIONS | Source-specific decisions, not independent observations; exact source scopes follow loader. |
| `wds.fuel_demand_core_map` | MASE_CORE_REFERENCE_MAP | References selected source facts; never load map as a duplicate amount table. |
| `wds.cat4_document_objects` | DOCUMENT_PROVENANCE | Shared parent objects for document cells, not duplicate facts. |
| `wds.cat4_oil_revision_pairs` | CANDIDATE_OIL_OVERLAY | Uses Category 1 source ID; no additional physical consumer ID; no auto activation. |
| `wds.cat4_oil_revisions` | CANDIDATE_OIL_OVERLAY | Sparse revision facts under existing source identity, not a second oil feed. |
| `wds.cat4_native_scopes` | NATIVE_SCOPE_REGISTRY | Scope/version and original/batch bindings; not separate numeric facts. FULL complete required for native numeric views. |
| `wds.cat4_native_originals` | NATIVE_SCOPE_REGISTRY | Scope/version and original/batch bindings; not separate numeric facts. FULL complete required for native numeric views. |
| `wds.cat4_native_batches` | NATIVE_SCOPE_REGISTRY | Scope/version and original/batch bindings; not separate numeric facts. FULL complete required for native numeric views. |

## Final ALTER reconciliation

### wds.fuel_prices
- [005](schema/005_weekly_source_report_date.sql): `ALTER TABLE wds.fuel_prices ADD source_report_date DATE NULL`

### wds.station_fuel_prices
- [025](schema/025_mimit_price_original_fuel_binary_key.sql): `ALTER TABLE wds.station_fuel_prices ADD source_fuel_label_sha256 AS ISNULL(CONVERT(BINARY(32),HASHBYTES('SHA2_256',CONVERT(VARBINARY(200),source_fuel_label))), CONVERT(BINARY(32),0x00)) PERSISTED`
- [025](schema/025_mimit_price_original_fuel_binary_key.sql): `ALTER TABLE wds.station_fuel_prices DROP CONSTRAINT PK_wds_station_fuel_prices`
- [025](schema/025_mimit_price_original_fuel_binary_key.sql): `ALTER TABLE wds.station_fuel_prices ADD CONSTRAINT PK_wds_station_fuel_prices_source_binary PRIMARY KEY (source_id,snapshot_date,station_id,source_fuel_label_sha256,is_self)`

### wds.station_registry_snapshots
- [024](schema/024_mimit_registry_original_manager_unbounded.sql): `ALTER TABLE wds.station_registry_snapshots ALTER COLUMN source_manager NVARCHAR(MAX) NULL`

### wds.eafo_companion_observations
- [046](schema/046_eafo_companion_precision.sql): `ALTER TABLE wds.eafo_companion_observations DROP CONSTRAINT CK_eafo_companion_cell`
- [046](schema/046_eafo_companion_precision.sql): `ALTER TABLE wds.eafo_companion_observations ALTER COLUMN value decimal(38,20) NULL`
- [046](schema/046_eafo_companion_precision.sql): `ALTER TABLE wds.eafo_companion_observations WITH CHECK ADD CONSTRAINT CK_eafo_companion_cell CHECK(row_no>0 AND column_no>0 AND ((cell_state='numeric' AND value IS NOT NULL AND value>=0) OR (cell_state='blank' AND value IS NULL AND DATALENGTH(original_value)=0)))`
- [046](schema/046_eafo_companion_precision.sql): `ALTER TABLE wds.eafo_companion_observations WITH CHECK ADD CONSTRAINT CK_eafo_companion_share_fraction CHECK(metric<>'companion_fleet_share_fraction' OR value IS NULL OR value<=1)`

### wds.policy_benefits
- [060](schema/060_policy_benefits_validity_basis.sql): `ALTER TABLE wds.policy_benefits DROP CONSTRAINT CK_policy_benefits_basis`
- [060](schema/060_policy_benefits_validity_basis.sql): `ALTER TABLE wds.policy_benefits WITH CHECK ADD CONSTRAINT CK_policy_benefits_basis CHECK( (validity_basis='CONSOLIDATED_CURRENT_AT_RETRIEVAL' AND valid_from IS NULL AND valid_to IS NULL) OR (validity_basis IN('NORMATTIVA_VERSION_INTERVAL','STATED_EFFECTIVE_DATE','BOE_FECHA_VIGENCIA', 'ARIANNA_VERSION_INTERVAL','STATED_ENTRY_INTO_FORCE_RULE') AND valid_from IS NOT NULL))`

## Views and functions

Later definitions override earlier ones in numbered order. No view is a separate fact table. `known_at` functions preserve source-specific timing contracts; candidate and legacy views must not be blindly combined.

| Object | Kind | Latest definition |
| --- | --- | --- |
| `wds.access_restrictions_known_at` | FUNCTION | [054](schema/054_access_restrictions.sql) |
| `wds.charging_obligations_known_at` | FUNCTION | [055](schema/055_charging_obligations.sql) |
| `wds.fleet_co2_targets_known_at` | FUNCTION | [061](schema/061_fleet_co2_targets.sql) |
| `wds.fuel_excise_rates_known_at` | FUNCTION | [069](schema/069_fuel_excise_rates.sql) |
| `wds.incentive_terms_known_at` | FUNCTION | [051](schema/051_incentive_views.sql) |
| `wds.incentive_utilization_known_at` | FUNCTION | [052](schema/052_incentive_utilization.sql) |
| `wds.incentive_utilization_reported_known_at` | FUNCTION | [068](schema/068_incentive_utilization_reported.sql) |
| `wds.market_event_decisions_known_at` | FUNCTION | [073](schema/073_market_events.sql) |
| `wds.market_event_quantities_known_at` | FUNCTION | [073](schema/073_market_events.sql) |
| `wds.market_events_known_at` | FUNCTION | [073](schema/073_market_events.sql) |
| `wds.news_event_act_links_known_at` | FUNCTION | [071](schema/071_news_events.sql) |
| `wds.news_event_relevance_known_at` | FUNCTION | [071](schema/071_news_events.sql) |
| `wds.news_events_known_at` | FUNCTION | [071](schema/071_news_events.sql) |
| `wds.opec_decisions_first_publication_known_at` | FUNCTION | [074](schema/074_opec_decisions_analysis_views.sql) |
| `wds.policy_benefits_in_force_on` | FUNCTION | [058](schema/058_policy_benefits.sql) |
| `wds.policy_benefits_known_at` | FUNCTION | [058](schema/058_policy_benefits.sql) |
| `wds.policy_timeline_events_known_at` | FUNCTION | [069](schema/069_fuel_excise_rates.sql) |
| `wds.sanction_act_regimes_known_at` | FUNCTION | [070](schema/070_sanction_energy_provisions.sql) |
| `wds.sanction_energy_provisions_by_reference_known_at` | FUNCTION | [076](schema/076_sanction_provisions_by_reference.sql) |
| `wds.sanction_energy_provisions_known_at` | FUNCTION | [070](schema/070_sanction_energy_provisions.sql) |
| `wds.sanction_events_known_at` | FUNCTION | [070](schema/070_sanction_energy_provisions.sql) |
| `wds.vehicle_regulation_obligations_known_at` | FUNCTION | [053](schema/053_vehicle_regulation_obligations.sql) |
| `wds.v_access_restriction_euro5_schedule` | VIEW | [054](schema/054_access_restrictions.sql) |
| `wds.v_aci_autotrend_national` | VIEW | [063](schema/063_aci_turnover_views.sql) |
| `wds.v_aci_fleet_matrix_cells` | VIEW | [038](schema/038_aci_vehicle_fleet_views.sql) |
| `wds.v_aci_national_passenger_stock` | VIEW | [038](schema/038_aci_vehicle_fleet_views.sql) |
| `wds.v_aci_source_cells` | VIEW | [038](schema/038_aci_vehicle_fleet_views.sql) |
| `wds.v_aci_turnover_counts` | VIEW | [063](schema/063_aci_turnover_views.sql) |
| `wds.v_brent_eur_daily` | VIEW | [013](schema/013_brent_fx_daily_view.sql) |
| `wds.v_brent_monthly` | VIEW | [014](schema/014_brent_monthly_view.sql) |
| `wds.v_cat4_document_numeric_candidates` | VIEW | [079](schema/079_cat4_document_native.sql) |
| `wds.v_cat4_euro_numeric_native` | VIEW | [080](schema/080_cat4_native_scopes.sql) |
| `wds.v_cat4_istat_numeric_native` | VIEW | [080](schema/080_cat4_native_scopes.sql) |
| `wds.v_cat4_oil_supply_candidate` | VIEW | [081](schema/081_cat4_oil_revision_overlay.sql) |
| `wds.v_eafo_quarterly_public_points` | VIEW | [040](schema/040_charging_infrastructure_views.sql) |
| `wds.v_eia_opec_world_production` | VIEW | [021](schema/021_eia_opec_crude_production_view.sql) |
| `wds.v_electricity_components_eur` | VIEW | [057](schema/057_electricity_complementary_views.sql) |
| `wds.v_ember_monthly_ev_share` | VIEW | [034](schema/034_ev_registrations_view.sql) |
| `wds.v_eu_oil_bulletin_road_fuels` | VIEW | [016](schema/016_eu_oil_bulletin_road_fuels_view.sql) |
| `wds.v_eurostat_charging_annual_points` | VIEW | [042](schema/042_eurostat_charging.sql) |
| `wds.v_eurostat_regional_charging` | VIEW | [064](schema/064_eurostat_regional_transport.sql) |
| `wds.v_eurostat_regional_vehicle_stock` | VIEW | [064](schema/064_eurostat_regional_transport.sql) |
| `wds.v_exchange_rates_monthly` | VIEW | [011](schema/011_exchange_rates_monthly_view.sql) |
| `wds.v_fuel_demand_core_monthly` | VIEW | [078](schema/078_fuel_demand.sql) |
| `wds.v_fuel_demand_native_resolved` | VIEW | [078](schema/078_fuel_demand.sql) |
| `wds.v_fuel_market_all_reported` | VIEW | [029](schema/029_reported_fuel_market_recovery_views.sql) |
| `wds.v_fuel_market_all_series` | VIEW | [029](schema/029_reported_fuel_market_recovery_views.sql) |
| `wds.v_fuel_prices_monthly` | VIEW | [004](schema/004_monthly_view.sql) |
| `wds.v_fuel_prices_weekly` | VIEW | [006](schema/006_weekly_view.sql) |
| `wds.v_household_electricity_eur_kwh` | VIEW | [031](schema/031_electricity_prices_view.sql) |
| `wds.v_iea_affordability_annual` | VIEW | [045](schema/045_iea_affordability.sql) |
| `wds.v_iea_affordability_corrigendum_values` | VIEW | [066](schema/066_iea_affordability_supplement.sql) |
| `wds.v_iea_affordability_price_means` | VIEW | [045](schema/045_iea_affordability.sql) |
| `wds.v_iea_affordability_printed_claims` | VIEW | [066](schema/066_iea_affordability_supplement.sql) |
| `wds.v_iea_affordability_supplement_native_chart_positions` | VIEW | [066](schema/066_iea_affordability_supplement.sql) |
| `wds.v_iea_affordability_tco_country` | VIEW | [066](schema/066_iea_affordability_supplement.sql) |
| `wds.v_iea_affordability_trend_chart_references` | VIEW | [066](schema/066_iea_affordability_supplement.sql) |
| `wds.v_iea_chart_numeric_positions` | VIEW | [045](schema/045_iea_affordability.sql) |
| `wds.v_iea_ev_2025_vintage` | VIEW | [065](schema/065_iea_trend_supplement.sql) |
| `wds.v_iea_ev_2026_canonical` | VIEW | [045](schema/045_iea_affordability.sql) |
| `wds.v_iea_ev_historical` | VIEW | [043](schema/043_iea_ev_observations.sql) |
| `wds.v_iea_ev_legacy` | VIEW | [045](schema/045_iea_affordability.sql) |
| `wds.v_iea_ev_legacy_supplement` | VIEW | [065](schema/065_iea_trend_supplement.sql) |
| `wds.v_iea_ev_model_assumptions` | VIEW | [065](schema/065_iea_trend_supplement.sql) |
| `wds.v_iea_ev_periodic_supplement` | VIEW | [065](schema/065_iea_trend_supplement.sql) |
| `wds.v_iea_ev_projections` | VIEW | [043](schema/043_iea_ev_observations.sql) |
| `wds.v_iea_trend_chart_native_positions` | VIEW | [065](schema/065_iea_trend_supplement.sql) |
| `wds.v_incentive_terms` | VIEW | [051](schema/051_incentive_views.sql) |
| `wds.v_mimit_charging_estimates` | VIEW | [044](schema/044_mimit_charging.sql) |
| `wds.v_mimit_charging_exact_prices` | VIEW | [044](schema/044_mimit_charging.sql) |
| `wds.v_mimit_charging_headlines` | VIEW | [044](schema/044_mimit_charging.sql) |
| `wds.v_mimit_charging_survey` | VIEW | [044](schema/044_mimit_charging.sql) |
| `wds.v_mimit_current_daily_price_registry` | VIEW | [019](schema/019_mimit_current_daily_join_view.sql) |
| `wds.v_mimit_report_components` | VIEW | [027](schema/027_reported_fuel_market_views.sql) |
| `wds.v_motus_charging_observations_exact` | VIEW | [041](schema/041_motus_workbook_native.sql) |
| `wds.v_nonhousehold_electricity_eur_kwh` | VIEW | [057](schema/057_electricity_complementary_views.sql) |
| `wds.v_official_press_monthly_mase` | VIEW | [072](schema/072_official_press_monthly_view.sql) |
| `wds.v_oil_supply_all_observed` | VIEW | [018](schema/018_eurostat_oil_supply_view.sql) |
| `wds.v_opec_decisions_first_publication` | VIEW | [074](schema/074_opec_decisions_analysis_views.sql) |
| `wds.v_opec_decisions_monthly` | VIEW | [074](schema/074_opec_decisions_analysis_views.sql) |
| `wds.v_opec_target_production_country_month` | VIEW | [074](schema/074_opec_decisions_analysis_views.sql) |
| `wds.v_opec_target_production_country_month_v2` | VIEW | [075](schema/075_opec_target_views_v2.sql) |
| `wds.v_opec_target_vs_eia_country_month` | VIEW | [074](schema/074_opec_decisions_analysis_views.sql) |
| `wds.v_opec_target_vs_eia_country_month_v2` | VIEW | [075](schema/075_opec_target_views_v2.sql) |
| `wds.v_policy_timeline_monthly_excise` | VIEW | [077](schema/077_policy_timeline_monthly_view_act_key.sql) |
| `wds.v_recovery_report_components` | VIEW | [029](schema/029_reported_fuel_market_recovery_views.sql) |
| `wds.v_refinery_capacity_observed` | VIEW | [023](schema/023_undata_refinery_capacity_view.sql) |
| `wds.v_reported_fuel_market_series` | VIEW | [027](schema/027_reported_fuel_market_views.sql) |
| `wds.v_sanction_events_brent` | VIEW | [070](schema/070_sanction_energy_provisions.sql) |
| `wds.v_sanction_monthly_mase` | VIEW | [070](schema/070_sanction_energy_provisions.sql) |
| `wds.v_station_prices_with_registry` | VIEW | [009](schema/009_station_price_registry_view.sql) |
| `wds.v_unrae_monthly_ev_counts` | VIEW | [036](schema/036_unrae_registration_views.sql) |

## Remaining before final ER freeze

Review source-to-table loader coverage and the exact 42 active dataset mappings, including companion identities and derived/helper roles; check actual unique/filtered indexes and constraints against all DDL; produce readable relationship diagrams by domain and reconcile main's independent work. Compare semantic grains/units and analytical view eligibility; no assertion that static extraction replaces the receiving team's integrated SQL validation. The 15 tables previously represented only by grouped names are now individually enumerated above. No new source or schema modifications in this checkpoint.

## Pending M2 companion source

[ISTAT mileage recovery](../gap-audit/M2_MILEAGE_REVIEW_20261208.md) proposes one additional source identity routed to existing 001/079 registries and document cells, with annual reference month 0 and edition/physical coordinate in the payload. No new table, no change to 81 migrations. Current 62 catalog entries stay until owner SQL/publication PASS; after that reconcile 63 and regenerate source mapping in final audit. Do not equate PRA fleet, circulating stock, annual mean and vehicle-km.

## Current mileage companion (owner PASS)

The companion source is now registered and SQL-tested under existing document objects/cells. 63 catalog records; table/DDL counts unchanged. [Current routing](audit/DATASET_SOURCE_ROUTING_20261208.json). Earlier pending checkpoint superseded; original census JSON is historical (62 records).

## Current domain relationship and shared-key review

[Source-aware diagrams](ER_DOMAIN_RELATIONSHIPS_20261208.md) cover all 95 table definitions and 113 FK clauses. [Shared table review](audit/SHARED_TABLE_SEMANTIC_REVIEW_20261208.json) enumerates keys, exact sources and nonadditivity rules. Actual loader dispatch and index/cardinality review remain pending.

## Static index and relationship constraint review

[Index and cardinality audit](ER_KEY_CARDINALITIES_20261208.md) enumerates 19 explicit indexes, all declared PK/UNIQUE keys and FK multiplicities. Filtered uniqueness not generalized. Runtime metadata validation remains separate.
