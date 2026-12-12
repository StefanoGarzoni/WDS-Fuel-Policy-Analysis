SELECT source_id,source_snapshot_sha256,dataset_code,original_series_key,period_start,
 geo_code,product_code,unit_code,stock_flow_code,partner_code,
 quantity_thousand_tonnes,original_flag,storage_kind
FROM wds.v_oil_supply_all_observed
WHERE geo_code='IT' AND unit_code='THS_T' AND period_start >= '20180101' AND period_start < '20261101'
 AND ((dataset_code='nrg_ti_oilm' AND product_code='O4100_TOT' AND partner_code IN ('TOTAL','RU'))
 OR (dataset_code='nrg_stk_oilm' AND product_code='O4000' AND stock_flow_code='STKCL_EUE'))
ORDER BY dataset_code,original_series_key,period_start
