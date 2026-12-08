# Source-aware ER — domain relationship diagrams (2026-12-08)

**Static structural checkpoint.** 95 table definitions and 113 declared FK clauses after all 11 ALTER operations, each assigned to a domain once. Arrows run child → referenced parent; repeated parent nodes across diagrams are references, not duplicate tables. Parallel edges represent distinct FK clauses. For exact column pairs and PKs use [table dictionary](audit/SQL_TABLE_DICTIONARY_20261208.json). This view intentionally does not claim cardinality from an incomplete unique/filtered-index audit or actual populated DB.

## fuel-market — 18 owned tables, 19 outgoing FK clauses

```mermaid
flowchart LR
  wds_fuel_prices["fuel_prices"]
  wds_station_fuel_prices["station_fuel_prices"]
  wds_station_registry_snapshots["station_registry_snapshots"]
  wds_stations["stations"]
  wds_exchange_rates["exchange_rates"]
  wds_oil_market_prices["oil_market_prices"]
  wds_eu_oil_bulletin_fx_references["eu_oil_bulletin_fx_references"]
  wds_eu_oil_bulletin_prices["eu_oil_bulletin_prices"]
  wds_oil_supply_month_calendar["oil_supply_month_calendar"]
  wds_oil_supply_nonzero["oil_supply_nonzero"]
  wds_oil_supply_zero_runs["oil_supply_zero_runs"]
  wds_oil_production["oil_production"]
  wds_oil_production_series["oil_production_series"]
  wds_refinery_capacity["refinery_capacity"]
  wds_reported_fuel_market_observations["reported_fuel_market_observations"]
  wds_reported_fuel_market_recovery_observations["reported_fuel_market_recovery_observations"]
  wds_cat4_oil_revision_pairs["cat4_oil_revision_pairs"]
  wds_cat4_oil_revisions["cat4_oil_revisions"]
  wds_source_snapshots["source_snapshots (shared reference)"]
  wds_fuel_prices --> wds_source_snapshots
  wds_station_fuel_prices --> wds_source_snapshots
  wds_station_registry_snapshots --> wds_source_snapshots
  wds_station_registry_snapshots --> wds_stations
  wds_exchange_rates --> wds_source_snapshots
  wds_oil_market_prices --> wds_source_snapshots
  wds_eu_oil_bulletin_fx_references --> wds_source_snapshots
  wds_eu_oil_bulletin_prices --> wds_source_snapshots
  wds_oil_supply_nonzero --> wds_source_snapshots
  wds_oil_supply_zero_runs --> wds_source_snapshots
  wds_oil_production --> wds_oil_production_series
  wds_oil_production --> wds_source_snapshots
  wds_oil_production_series --> wds_source_snapshots
  wds_refinery_capacity --> wds_source_snapshots
  wds_reported_fuel_market_observations --> wds_source_snapshots
  wds_reported_fuel_market_recovery_observations --> wds_source_snapshots
  wds_cat4_oil_revision_pairs --> wds_source_snapshots
  wds_cat4_oil_revision_pairs --> wds_source_snapshots
  wds_cat4_oil_revisions --> wds_cat4_oil_revision_pairs
```

## policies-and-incentives — 13 owned tables, 17 outgoing FK clauses

```mermaid
flowchart LR
  wds_incentive_programs["incentive_programs"]
  wds_incentive_funding["incentive_funding"]
  wds_incentive_grant_terms["incentive_grant_terms"]
  wds_incentive_utilization["incentive_utilization"]
  wds_vehicle_regulation_obligations["vehicle_regulation_obligations"]
  wds_access_restriction_conditions["access_restriction_conditions"]
  wds_access_restriction_zone_municipalities["access_restriction_zone_municipalities"]
  wds_access_restrictions["access_restrictions"]
  wds_charging_obligations["charging_obligations"]
  wds_policy_benefits["policy_benefits"]
  wds_incentive_application_windows["incentive_application_windows"]
  wds_fleet_co2_targets["fleet_co2_targets"]
  wds_incentive_utilization_reported["incentive_utilization_reported"]
  wds_source_snapshots["source_snapshots (shared reference)"]
  wds_policy_events["policy_events (shared reference)"]
  wds_incentive_programs --> wds_source_snapshots
  wds_incentive_funding --> wds_policy_events
  wds_incentive_grant_terms --> wds_policy_events
  wds_incentive_utilization --> wds_source_snapshots
  wds_vehicle_regulation_obligations --> wds_source_snapshots
  wds_vehicle_regulation_obligations --> wds_policy_events
  wds_access_restriction_conditions --> wds_source_snapshots
  wds_access_restriction_zone_municipalities --> wds_source_snapshots
  wds_access_restrictions --> wds_source_snapshots
  wds_access_restrictions --> wds_source_snapshots
  wds_charging_obligations --> wds_source_snapshots
  wds_charging_obligations --> wds_policy_events
  wds_policy_benefits --> wds_source_snapshots
  wds_incentive_application_windows --> wds_policy_events
  wds_fleet_co2_targets --> wds_source_snapshots
  wds_fleet_co2_targets --> wds_policy_events
  wds_incentive_utilization_reported --> wds_source_snapshots
```

## electric-mobility — 32 owned tables, 33 outgoing FK clauses

```mermaid
flowchart LR
  wds_electricity_prices["electricity_prices"]
  wds_ev_registrations["ev_registrations"]
  wds_ev_fleet_impact["ev_fleet_impact"]
  wds_unrae_registration_observations["unrae_registration_observations"]
  wds_unrae_report_snapshots["unrae_report_snapshots"]
  wds_aci_snapshot_metadata["aci_snapshot_metadata"]
  wds_aci_source_rows["aci_source_rows"]
  wds_aci_source_sheets["aci_source_sheets"]
  wds_aci_stock_matrix_rows["aci_stock_matrix_rows"]
  wds_vehicle_fleet["vehicle_fleet"]
  wds_charging_infrastructure["charging_infrastructure"]
  wds_charging_source_documents["charging_source_documents"]
  wds_eafo_companion_observations["eafo_companion_observations"]
  wds_motus_workbook_cells["motus_workbook_cells"]
  wds_eurostat_charging_observations["eurostat_charging_observations"]
  wds_iea_ev_observations["iea_ev_observations"]
  wds_mimit_charging_observations["mimit_charging_observations"]
  wds_mimit_charging_reports["mimit_charging_reports"]
  wds_iea_chart_documents["iea_chart_documents"]
  wds_iea_chart_observations["iea_chart_observations"]
  wds_unrae_european_market_observations["unrae_european_market_observations"]
  wds_electricity_historical_annex["electricity_historical_annex"]
  wds_electricity_nonhousehold_prices["electricity_nonhousehold_prices"]
  wds_electricity_price_components["electricity_price_components"]
  wds_aci_turnover_observations["aci_turnover_observations"]
  wds_aci_turnover_source_rows["aci_turnover_source_rows"]
  wds_eurostat_regional_transport["eurostat_regional_transport"]
  wds_iea_trend_supplement_cells["iea_trend_supplement_cells"]
  wds_iea_trend_supplement_documents["iea_trend_supplement_documents"]
  wds_iea_affordability_supplement_cells["iea_affordability_supplement_cells"]
  wds_iea_affordability_supplement_documents["iea_affordability_supplement_documents"]
  wds_unrae_november_native_tokens["unrae_november_native_tokens"]
  wds_source_snapshots["source_snapshots (shared reference)"]
  wds_electricity_prices --> wds_source_snapshots
  wds_ev_registrations --> wds_source_snapshots
  wds_ev_fleet_impact --> wds_source_snapshots
  wds_unrae_registration_observations --> wds_unrae_report_snapshots
  wds_unrae_report_snapshots --> wds_source_snapshots
  wds_aci_snapshot_metadata --> wds_source_snapshots
  wds_aci_source_rows --> wds_aci_source_sheets
  wds_aci_source_sheets --> wds_source_snapshots
  wds_aci_stock_matrix_rows --> wds_aci_source_rows
  wds_vehicle_fleet --> wds_source_snapshots
  wds_vehicle_fleet --> wds_aci_source_rows
  wds_charging_infrastructure --> wds_charging_source_documents
  wds_charging_source_documents --> wds_source_snapshots
  wds_eafo_companion_observations --> wds_charging_source_documents
  wds_motus_workbook_cells --> wds_charging_source_documents
  wds_eurostat_charging_observations --> wds_source_snapshots
  wds_iea_ev_observations --> wds_source_snapshots
  wds_mimit_charging_observations --> wds_mimit_charging_reports
  wds_mimit_charging_reports --> wds_source_snapshots
  wds_iea_chart_documents --> wds_source_snapshots
  wds_iea_chart_observations --> wds_iea_chart_documents
  wds_unrae_european_market_observations --> wds_unrae_report_snapshots
  wds_electricity_historical_annex --> wds_source_snapshots
  wds_electricity_nonhousehold_prices --> wds_source_snapshots
  wds_electricity_price_components --> wds_source_snapshots
  wds_aci_turnover_observations --> wds_source_snapshots
  wds_aci_turnover_source_rows --> wds_source_snapshots
  wds_eurostat_regional_transport --> wds_source_snapshots
  wds_iea_trend_supplement_cells --> wds_iea_trend_supplement_documents
  wds_iea_trend_supplement_documents --> wds_source_snapshots
  wds_iea_affordability_supplement_cells --> wds_iea_affordability_supplement_documents
  wds_iea_affordability_supplement_documents --> wds_source_snapshots
  wds_unrae_november_native_tokens --> wds_unrae_report_snapshots
```

## socioeconomic-demand — 17 owned tables, 24 outgoing FK clauses

```mermaid
flowchart LR
  wds_fuel_demand["fuel_demand"]
  wds_fuel_demand_core_map["fuel_demand_core_map"]
  wds_fuel_demand_decisions["fuel_demand_decisions"]
  wds_fuel_demand_evidence["fuel_demand_evidence"]
  wds_cat4_document_cells["cat4_document_cells"]
  wds_cat4_document_objects["cat4_document_objects"]
  wds_cat4_euro_axis["cat4_euro_axis"]
  wds_cat4_euro_missing["cat4_euro_missing"]
  wds_cat4_euro_numeric["cat4_euro_numeric"]
  wds_cat4_euro_series["cat4_euro_series"]
  wds_cat4_istat_binding["cat4_istat_binding"]
  wds_cat4_istat_obs["cat4_istat_obs"]
  wds_cat4_istat_response["cat4_istat_response"]
  wds_cat4_istat_series["cat4_istat_series"]
  wds_cat4_native_batches["cat4_native_batches"]
  wds_cat4_native_originals["cat4_native_originals"]
  wds_cat4_native_scopes["cat4_native_scopes"]
  wds_data_sources["data_sources (shared reference)"]
  wds_source_snapshots["source_snapshots (shared reference)"]
  wds_fuel_demand --> wds_data_sources
  wds_fuel_demand_core_map --> wds_fuel_demand
  wds_fuel_demand_decisions --> wds_data_sources
  wds_fuel_demand_decisions --> wds_fuel_demand
  wds_fuel_demand_evidence --> wds_fuel_demand
  wds_fuel_demand_evidence --> wds_source_snapshots
  wds_cat4_document_cells --> wds_cat4_document_objects
  wds_cat4_document_objects --> wds_source_snapshots
  wds_cat4_euro_axis --> wds_cat4_native_batches
  wds_cat4_euro_missing --> wds_cat4_euro_series
  wds_cat4_euro_missing --> wds_cat4_euro_axis
  wds_cat4_euro_missing --> wds_cat4_euro_axis
  wds_cat4_euro_numeric --> wds_cat4_euro_series
  wds_cat4_euro_numeric --> wds_cat4_euro_axis
  wds_cat4_euro_series --> wds_cat4_native_batches
  wds_cat4_istat_binding --> wds_cat4_istat_series
  wds_cat4_istat_binding --> wds_cat4_istat_response
  wds_cat4_istat_obs --> wds_cat4_istat_series
  wds_cat4_istat_response --> wds_cat4_native_batches
  wds_cat4_istat_series --> wds_cat4_native_batches
  wds_cat4_native_batches --> wds_cat4_native_scopes
  wds_cat4_native_originals --> wds_cat4_native_scopes
  wds_cat4_native_originals --> wds_source_snapshots
  wds_cat4_native_scopes --> wds_data_sources
```

## events-and-news — 12 owned tables, 18 outgoing FK clauses

```mermaid
flowchart LR
  wds_fuel_excise_rates["fuel_excise_rates"]
  wds_sanction_act_regimes["sanction_act_regimes"]
  wds_sanction_energy_provisions["sanction_energy_provisions"]
  wds_news_event_act_links["news_event_act_links"]
  wds_news_event_relevance["news_event_relevance"]
  wds_news_events["news_events"]
  wds_news_snapshot_lineage["news_snapshot_lineage"]
  wds_market_event_decisions["market_event_decisions"]
  wds_market_event_quantities["market_event_quantities"]
  wds_market_event_snapshot_lineage["market_event_snapshot_lineage"]
  wds_market_events["market_events"]
  wds_sanction_energy_provisions_by_reference["sanction_energy_provisions_by_reference"]
  wds_source_snapshots["source_snapshots (shared reference)"]
  wds_policy_events["policy_events (shared reference)"]
  wds_fuel_excise_rates --> wds_source_snapshots
  wds_fuel_excise_rates --> wds_policy_events
  wds_sanction_act_regimes --> wds_policy_events
  wds_sanction_energy_provisions --> wds_source_snapshots
  wds_sanction_energy_provisions --> wds_policy_events
  wds_news_event_act_links --> wds_news_events
  wds_news_event_act_links --> wds_policy_events
  wds_news_event_relevance --> wds_news_events
  wds_news_events --> wds_source_snapshots
  wds_news_events --> wds_source_snapshots
  wds_news_snapshot_lineage --> wds_source_snapshots
  wds_market_event_decisions --> wds_market_events
  wds_market_event_decisions --> wds_source_snapshots
  wds_market_event_quantities --> wds_market_events
  wds_market_event_quantities --> wds_source_snapshots
  wds_market_event_snapshot_lineage --> wds_source_snapshots
  wds_market_events --> wds_source_snapshots
  wds_sanction_energy_provisions_by_reference --> wds_policy_events
```

## shared — 3 owned tables, 2 outgoing FK clauses

```mermaid
flowchart LR
  wds_data_sources["data_sources"]
  wds_source_snapshots["source_snapshots"]
  wds_policy_events["policy_events"]
  wds_source_snapshots --> wds_data_sources
  wds_policy_events --> wds_source_snapshots
```

## Cross-source semantic controls

[Shared table identity review](audit/SHARED_TABLE_SEMANTIC_REVIEW_20261208.json) documents routing and nonadditivity rules. Table count is not dataset count. Keep shared registry, auxiliary tables and logical oil overlay separate from source facts. These diagrams do not add DDL or replace the historical source ER. Final index, cardinality and loader execution contracts remain pending.
