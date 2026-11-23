-- Original observed national/area annual capacities and ONLY a consecutive-year
-- within-source YoY metric, no missing-year interpolation or site-count claims.
CREATE OR ALTER VIEW wds.v_refinery_capacity_observed AS
WITH original_history AS (
 SELECT source_id,source_snapshot_sha256,original_member_sha256,
        country_or_area_original,[year],unit_original,quantity_original_text,
        capacity_thousand_metric_tonnes_derived,estimated_source_flag,
        quantity_footnote_1,quantity_footnote_2,
        LAG([year]) OVER (PARTITION BY source_id,source_snapshot_sha256,country_or_area_original ORDER BY [year]) AS previous_year,
        LAG(capacity_thousand_metric_tonnes_derived)
         OVER (PARTITION BY source_id,source_snapshot_sha256,country_or_area_original ORDER BY [year]) AS previous_capacity
 FROM wds.refinery_capacity
 WHERE source_id='FUEL_MARKET__REFINERY_CAPACITY'
)
SELECT source_id,source_snapshot_sha256,original_member_sha256,country_or_area_original,
       [year],unit_original,quantity_original_text,capacity_thousand_metric_tonnes_derived,
       estimated_source_flag,quantity_footnote_1,quantity_footnote_2,
       CASE WHEN previous_year=[year]-1 THEN
            capacity_thousand_metric_tonnes_derived-previous_capacity
            ELSE NULL END AS annual_capacity_change_thousand_tonnes,
       CASE WHEN previous_year=[year]-1 AND previous_capacity>0 THEN
            CAST(100*(capacity_thousand_metric_tonnes_derived-previous_capacity)
               /previous_capacity AS DECIMAL(24,10))
            ELSE NULL END AS annual_capacity_pct_change
FROM original_history;
