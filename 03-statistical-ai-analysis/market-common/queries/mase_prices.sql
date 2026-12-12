SELECT source_id,source_snapshot_sha256,period_start,frequency,fuel_type,
       retail_price_eur_l,net_price_eur_l,vat_eur_l,excise_eur_l,source_report_date
FROM wds.fuel_prices
WHERE country_code='IT' AND service_mode='self_service' AND fuel_grade='source_defined'
  AND fuel_type IN ('petrol','diesel') AND period_start >= '19990101' AND period_start < '20270101'
  AND ((source_id='MASE_MONTHLY_FUEL_PRICES' AND frequency='month') OR
       (source_id='FUEL_MARKET__MASE_WEEKLY_PRICES' AND frequency='week'))
ORDER BY frequency,period_start,fuel_type
