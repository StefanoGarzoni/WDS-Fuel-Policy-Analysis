-- EIA's source-defined OPEC aggregate vs WORLD for SAME month/year.
-- Not OPEC-published crude-only output, no historical membership inference.
-- Never mix monthly and annual observations, nor infer unpublished months.
CREATE OR ALTER VIEW wds.v_eia_opec_world_production AS
SELECT o.frequency,o.period_start,
       o.source_id,o.source_snapshot_sha256 AS original_eia_sha256,
       o.original_series_id AS opec_original_series_id,
       o.original_value_text AS opec_original_value_text,
       o.quantity_thousand_bpd_derived AS opec_thousand_bpd,
       w.original_series_id AS world_original_series_id,
       w.original_value_text AS world_original_value_text,
       w.quantity_thousand_bpd_derived AS world_thousand_bpd,
       CASE
         WHEN o.source_is_numeric=1 AND w.source_is_numeric=1
           AND w.quantity_thousand_bpd_derived>0
         THEN CAST(o.quantity_thousand_bpd_derived/w.quantity_thousand_bpd_derived AS DECIMAL(25,12))
         ELSE NULL
       END AS eia_opec_share_of_world
FROM wds.oil_production AS o
LEFT JOIN wds.oil_production AS w
  ON w.source_id=o.source_id
 AND w.source_snapshot_sha256=o.source_snapshot_sha256
 AND w.frequency=o.frequency
 AND w.period_start=o.period_start
 AND w.geo_code='WORL'
WHERE o.source_id='FUEL_MARKET__OPEC_PRODUCTION'
  AND o.geo_code='OPEC';
