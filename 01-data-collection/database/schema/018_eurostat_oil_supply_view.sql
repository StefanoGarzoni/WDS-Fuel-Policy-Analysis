-- Reconstruct every OBSERVED original Eurostat monthly numeric source
-- value. Zero runs expand only onto months actually present in the official
-- source date columns. Official missing ':' cells never become synthetic 0.
-- No aggregation across different partners, flows or product units.
CREATE OR ALTER VIEW wds.v_oil_supply_all_observed AS
SELECT n.source_id,n.source_snapshot_sha256,n.dataset_code,
       n.original_series_key,n.period_start,n.geo_code,n.product_code,
       n.unit_code,n.stock_flow_code,n.partner_code,
       n.quantity_thousand_tonnes,n.original_numeric_text,n.original_flag,
       n.original_tsv_row,
       CAST('original_nonzero' AS VARCHAR(20)) AS storage_kind
FROM wds.oil_supply_nonzero AS n
UNION ALL
SELECT z.source_id,z.source_snapshot_sha256,z.dataset_code,
       z.original_series_key,m.period_start,z.geo_code,z.product_code,
       z.unit_code,z.stock_flow_code,z.partner_code,
       CAST(0 AS DECIMAL(30,6)) AS quantity_thousand_tonnes,
       z.original_numeric_text,z.original_flag,z.original_tsv_row,
       CAST('original_zero_run' AS VARCHAR(20)) AS storage_kind
FROM wds.oil_supply_zero_runs AS z
JOIN wds.oil_supply_month_calendar AS m
  ON m.dataset_code=z.dataset_code
 AND m.period_start>=z.first_period
 AND m.period_start<=z.last_period;
