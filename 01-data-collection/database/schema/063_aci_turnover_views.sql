-- No latest-vintage selector or sum of overlapping tables.
CREATE OR ALTER VIEW wds.v_aci_autotrend_national AS
SELECT source_id,source_snapshot_sha256,edition_year,period_year,period_month,metric,vehicle_category,value,quality_flag,fact_id
FROM wds.aci_turnover_observations WHERE family='autotrend';
GO
CREATE OR ALTER VIEW wds.v_aci_turnover_counts AS
SELECT * FROM wds.aci_turnover_observations
WHERE quality_flag IS NULL OR quality_flag NOT LIKE '%printed_total_residual%';
GO
