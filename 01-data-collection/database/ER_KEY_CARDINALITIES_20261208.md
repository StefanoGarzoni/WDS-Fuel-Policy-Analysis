# SQL key, index and relationship constraints — static audit

81 migrations; 19 explicit indexes (15 nonunique, 4 filtered unique), 35 UNIQUE constraints, 95 PKs, 113 FK clauses. All explicit index columns and referenced FK candidate keys resolved. No DDL change. Actual SQL metadata validation is receiving-team work.

## Explicit indexes

| Index | Table | Key | Filter |
| --- | --- | --- | --- |
| IX_wds_fuel_prices_country_period | wds.fuel_prices | country_code, period_start, frequency, fuel_type | — |
| IX_wds_station_price_date_fuel | wds.station_fuel_prices | snapshot_date, fuel_type, is_self | — |
| IX_wds_station_price_station_date | wds.station_fuel_prices | station_id, snapshot_date | — |
| IX_wds_station_registry_station_date | wds.station_registry_snapshots | station_id, snapshot_date | — |
| IX_wds_station_registry_province_date | wds.station_registry_snapshots | source_province, snapshot_date, station_id | — |
| IX_wds_exchange_rates_date | wds.exchange_rates | quote_date | — |
| IX_wds_oil_market_date | wds.oil_market_prices | observation_date, commodity_code, source_id | — |
| IX_wds_eu_oil_country_week | wds.eu_oil_bulletin_prices | geography_code, period_start, product_code, tax_status | — |
| IX_wds_oil_supply_nz_geo_month | wds.oil_supply_nonzero | geo_code, period_start, dataset_code, product_code | — |
| IX_wds_oil_supply_zero_geo_month | wds.oil_supply_zero_runs | geo_code, dataset_code, first_period, last_period | — |
| IX_oil_production_geo_time | wds.oil_production | geo_code, frequency, period_start | — |
| IX_wds_refinery_capacity_time | wds.refinery_capacity | year, country_or_area_original | — |
| IX_wds_reported_fuel_series | wds.reported_fuel_market_observations | source_id, series, product, period_start, period_end, unit | — |
| IX_wds_recovery_series | wds.reported_fuel_market_recovery_observations | source_id, series, product, period_start, period_end, unit | — |
| UX_sanction_act_regimes_principal | wds.sanction_act_regimes | source_id, source_snapshot_sha256, event_code | is_principal = 1 |
| UX_news_event_relevance_adopted | wds.news_event_relevance | source_id, source_snapshot_sha256, item_url | is_adopted_rule = 1 |
| UX_wds_fuel_demand_evidence_matrix | wds.fuel_demand_evidence | source_id, snapshot_sha256, locator_kind, sheet_index, row_no, column_no | page IS NULL |
| UX_wds_fuel_demand_evidence_pdf | wds.fuel_demand_evidence | source_id, snapshot_sha256, page, bbox | page IS NOT NULL |
| IX_wds_fuel_demand_evidence_fact | wds.fuel_demand_evidence | source_id, fact_value_id | — |

## Declared relationship multiplicity

Child → parent is 1 unless a nullable FK allows 0..1. Parent → child is 0..1 only when the child FK contains an unfiltered candidate key, otherwise 0..N. Filtered indexes do not establish global one-to-one constraints. Actual business rules may be narrower.

| Child | Parent | Child → parent | Parent → children | Child columns |
| --- | --- | --- | --- | --- |
| wds.source_snapshots | wds.data_sources | 1 | 0..N | source_id |
| wds.fuel_prices | wds.source_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.station_fuel_prices | wds.source_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.station_registry_snapshots | wds.source_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.station_registry_snapshots | wds.stations | 1 | 0..N | station_id |
| wds.exchange_rates | wds.source_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.oil_market_prices | wds.source_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.eu_oil_bulletin_fx_references | wds.source_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.eu_oil_bulletin_prices | wds.source_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.oil_supply_nonzero | wds.source_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.oil_supply_zero_runs | wds.source_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.oil_production | wds.oil_production_series | 1 | 0..N | source_id, original_series_id |
| wds.oil_production | wds.source_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.oil_production_series | wds.source_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.refinery_capacity | wds.source_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.reported_fuel_market_observations | wds.source_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.reported_fuel_market_recovery_observations | wds.source_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.electricity_prices | wds.source_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.ev_registrations | wds.source_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.ev_fleet_impact | wds.source_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.unrae_registration_observations | wds.unrae_report_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.unrae_report_snapshots | wds.source_snapshots | 1 | 0..1 | source_id, snapshot_sha256 |
| wds.aci_snapshot_metadata | wds.source_snapshots | 1 | 0..1 | source_id, snapshot_sha256 |
| wds.aci_source_rows | wds.aci_source_sheets | 1 | 0..N | sheet_id |
| wds.aci_source_sheets | wds.source_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.aci_stock_matrix_rows | wds.aci_source_rows | 1 | 0..1 | sheet_id, row_no |
| wds.vehicle_fleet | wds.source_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.vehicle_fleet | wds.aci_source_rows | 0..1 | 0..N | source_sheet_id, source_row_no |
| wds.charging_infrastructure | wds.charging_source_documents | 1 | 0..N | source_id, document_id, source_snapshot_sha256 |
| wds.charging_source_documents | wds.source_snapshots | 1 | 0..N | source_id, snapshot_sha256 |
| wds.eafo_companion_observations | wds.charging_source_documents | 1 | 0..N | source_id, document_id, source_snapshot_sha256 |
| wds.motus_workbook_cells | wds.charging_source_documents | 1 | 0..N | source_id, document_id, source_snapshot_sha256 |
| wds.eurostat_charging_observations | wds.source_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.iea_ev_observations | wds.source_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.mimit_charging_observations | wds.mimit_charging_reports | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.mimit_charging_reports | wds.source_snapshots | 1 | 0..1 | source_id, source_snapshot_sha256 |
| wds.iea_chart_documents | wds.source_snapshots | 1 | 0..1 | source_id, source_snapshot_sha256 |
| wds.iea_chart_observations | wds.iea_chart_documents | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.unrae_european_market_observations | wds.unrae_report_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.incentive_programs | wds.source_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.policy_events | wds.source_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.incentive_funding | wds.policy_events | 1 | 0..N | source_id, source_snapshot_sha256, measure_code |
| wds.incentive_grant_terms | wds.policy_events | 1 | 0..N | source_id, source_snapshot_sha256, measure_code |
| wds.incentive_utilization | wds.source_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.vehicle_regulation_obligations | wds.source_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.vehicle_regulation_obligations | wds.policy_events | 1 | 0..N | source_id, event_snapshot_sha256, event_code |
| wds.access_restriction_conditions | wds.source_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.access_restriction_zone_municipalities | wds.source_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.access_restrictions | wds.source_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.access_restrictions | wds.source_snapshots | 0..1 | 0..N | source_id, supporting_snapshot_sha256 |
| wds.charging_obligations | wds.source_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.charging_obligations | wds.policy_events | 1 | 0..N | source_id, event_snapshot_sha256, event_code |
| wds.electricity_historical_annex | wds.source_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.electricity_nonhousehold_prices | wds.source_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.electricity_price_components | wds.source_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.policy_benefits | wds.source_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.incentive_application_windows | wds.policy_events | 1 | 0..N | source_id, source_snapshot_sha256, measure_code |
| wds.fleet_co2_targets | wds.source_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.fleet_co2_targets | wds.policy_events | 1 | 0..N | source_id, event_snapshot_sha256, event_code |
| wds.aci_turnover_observations | wds.source_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.aci_turnover_source_rows | wds.source_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.eurostat_regional_transport | wds.source_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.iea_trend_supplement_cells | wds.iea_trend_supplement_documents | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.iea_trend_supplement_documents | wds.source_snapshots | 1 | 0..1 | source_id, source_snapshot_sha256 |
| wds.iea_affordability_supplement_cells | wds.iea_affordability_supplement_documents | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.iea_affordability_supplement_documents | wds.source_snapshots | 1 | 0..1 | source_id, source_snapshot_sha256 |
| wds.unrae_november_native_tokens | wds.unrae_report_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.incentive_utilization_reported | wds.source_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.fuel_excise_rates | wds.source_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.fuel_excise_rates | wds.policy_events | 1 | 0..N | source_id, source_snapshot_sha256, event_code |
| wds.sanction_act_regimes | wds.policy_events | 1 | 0..N | source_id, source_snapshot_sha256, event_code |
| wds.sanction_energy_provisions | wds.source_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.sanction_energy_provisions | wds.policy_events | 1 | 0..N | source_id, source_snapshot_sha256, event_code |
| wds.news_event_act_links | wds.news_events | 1 | 0..N | source_id, source_snapshot_sha256, item_url |
| wds.news_event_act_links | wds.policy_events | 1 | 0..N | linked_source_id, linked_source_snapshot_sha256, linked_event_code |
| wds.news_event_relevance | wds.news_events | 1 | 0..N | source_id, source_snapshot_sha256, item_url |
| wds.news_events | wds.source_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.news_events | wds.source_snapshots | 1 | 0..N | source_id, listing_snapshot_sha256 |
| wds.news_snapshot_lineage | wds.source_snapshots | 1 | 0..1 | source_id, snapshot_sha256 |
| wds.market_event_decisions | wds.market_events | 1 | 0..N | source_id, release_key |
| wds.market_event_decisions | wds.source_snapshots | 1 | 0..N | source_id, source_snapshot_sha256 |
| wds.market_event_quantities | wds.market_events | 1 | 0..N | source_id, release_key |
| wds.market_event_quantities | wds.source_snapshots | 1 | 0..N | source_id, file_sha256 |
| wds.market_event_snapshot_lineage | wds.source_snapshots | 1 | 0..1 | source_id, snapshot_sha256 |
| wds.market_events | wds.source_snapshots | 1 | 0..1 | source_id, source_snapshot_sha256 |
| wds.sanction_energy_provisions_by_reference | wds.policy_events | 1 | 0..N | source_id, source_snapshot_sha256, event_code |
| wds.fuel_demand | wds.data_sources | 1 | 0..N | source_id |
| wds.fuel_demand_core_map | wds.fuel_demand | 1 | 0..1 | source_id, fact_value_id |
| wds.fuel_demand_decisions | wds.data_sources | 1 | 0..N | source_id |
| wds.fuel_demand_decisions | wds.fuel_demand | 0..1 | 0..1 | source_id, observation_key, selected_fact_id |
| wds.fuel_demand_evidence | wds.fuel_demand | 1 | 0..N | source_id, fact_value_id |
| wds.fuel_demand_evidence | wds.source_snapshots | 1 | 0..N | source_id, snapshot_sha256 |
| wds.cat4_document_cells | wds.cat4_document_objects | 1 | 0..N | object_key |
| wds.cat4_document_objects | wds.source_snapshots | 1 | 0..N | source_id, parent_sha |
| wds.cat4_euro_axis | wds.cat4_native_batches | 1 | 0..N | scope_id, batch_no |
| wds.cat4_euro_missing | wds.cat4_euro_series | 1 | 0..N | scope_id, batch_no, row_id |
| wds.cat4_euro_missing | wds.cat4_euro_axis | 1 | 0..N | scope_id, batch_no, first_pos |
| wds.cat4_euro_missing | wds.cat4_euro_axis | 1 | 0..N | scope_id, batch_no, last_pos |
| wds.cat4_euro_numeric | wds.cat4_euro_series | 1 | 0..N | scope_id, batch_no, row_id |
| wds.cat4_euro_numeric | wds.cat4_euro_axis | 1 | 0..N | scope_id, batch_no, pos |
| wds.cat4_euro_series | wds.cat4_native_batches | 1 | 0..N | scope_id, batch_no |
| wds.cat4_istat_binding | wds.cat4_istat_series | 1 | 0..N | scope_id, batch_no, sid |
| wds.cat4_istat_binding | wds.cat4_istat_response | 1 | 0..N | scope_id, batch_no, response_sha |
| wds.cat4_istat_obs | wds.cat4_istat_series | 1 | 0..N | scope_id, batch_no, sid |
| wds.cat4_istat_response | wds.cat4_native_batches | 1 | 0..N | scope_id, batch_no |
| wds.cat4_istat_series | wds.cat4_native_batches | 1 | 0..N | scope_id, batch_no |
| wds.cat4_native_batches | wds.cat4_native_scopes | 1 | 0..N | scope_id |
| wds.cat4_native_originals | wds.cat4_native_scopes | 1 | 0..N | scope_id, source_id |
| wds.cat4_native_originals | wds.source_snapshots | 1 | 0..N | source_id, original_sha |
| wds.cat4_native_scopes | wds.data_sources | 1 | 0..N | source_id |
| wds.cat4_oil_revision_pairs | wds.source_snapshots | 1 | 0..N | source_id, old_sha |
| wds.cat4_oil_revision_pairs | wds.source_snapshots | 1 | 0..N | source_id, new_sha |
| wds.cat4_oil_revisions | wds.cat4_oil_revision_pairs | 1 | 0..N | pair_key |

[Machine-readable index and cardinality audit](audit/INDEX_AND_CARDINALITY_20261208.json).
