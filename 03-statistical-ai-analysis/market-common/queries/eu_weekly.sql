SELECT source_id,source_snapshot_sha256,period_start,geography_code,product_code,
       with_tax_eur_l,without_tax_eur_l,tax_component_eur_l,observed_source_tax_rows
FROM wds.v_eu_oil_bulletin_road_fuels
WHERE source_id='FUEL_MARKET__EU_OIL_BULLETIN' AND geography_code IN ('IT','DE','FR','ES')
  AND period_start >= '20050101' AND period_start < '20270101'
ORDER BY period_start,geography_code,product_code
