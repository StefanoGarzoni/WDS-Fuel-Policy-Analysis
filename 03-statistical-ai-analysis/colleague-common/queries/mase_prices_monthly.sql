-- MASE national monthly self-service prices and fiscal components. Expected 168 rows.
SELECT period_start, fuel_type, retail_price_eur_l, net_price_eur_l, vat_eur_l, excise_eur_l,
       source_id, source_snapshot_sha256
FROM wds.fuel_prices
WHERE period_start >= '20190101' AND period_start < '20260101'
  AND country_code='IT' AND frequency='month'
  AND source_id='MASE_MONTHLY_FUEL_PRICES'
  AND service_mode='self_service' AND fuel_grade='source_defined'
  AND fuel_type IN ('petrol','diesel');
