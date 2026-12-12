-- National definitive monthly consumption (tonnes). Expected 168 rows.
SELECT [month], product, value_tonnes, source_id, series_role, fact_value_id
FROM wds.v_fuel_demand_core_monthly
WHERE [month] >= '20190101' AND [month] < '20260101'
  AND source_id = 'SOCIOECONOMIC_DEMAND__FUEL_CONSUMPTION'
  AND family = 'annual_consumption'
  AND product IN ('petrol_auto_total','diesel_motors');
