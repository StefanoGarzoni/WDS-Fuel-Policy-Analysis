-- Only verified quarterly AC/DC totals; annual legacy, maps, targets and class breakdowns are not added.
CREATE OR ALTER VIEW wds.v_eafo_quarterly_public_points AS
SELECT i.source_id,i.document_id,i.source_snapshot_sha256,i.geography,i.period_label,
 TRY_CONVERT(int,LEFT(i.period_label,4)) AS observation_year,
 TRY_CONVERT(int,RIGHT(i.period_label,1)) AS observation_quarter,
 SUM(CASE WHEN i.series_label='AC' THEN i.value END) AS ac_points,
 SUM(CASE WHEN i.series_label='DC' THEN i.value END) AS dc_points,
 CASE WHEN COUNT(i.value)=2 THEN SUM(i.value) END AS total_points,
 MAX(i.quality_flag) AS quality_flag
FROM wds.charging_infrastructure i
JOIN wds.charging_source_documents d ON d.source_id=i.source_id AND d.document_id=i.document_id
WHERE i.source_id='ELECTRIC_MOBILITY__CHARGING_INFRASTRUCTURE' AND d.family='recharging_points_afir'
 AND i.metric='recharging_points' AND i.frequency='quarter' AND i.series_label IN ('AC','DC')
GROUP BY i.source_id,i.document_id,i.source_snapshot_sha256,i.geography,i.period_label
HAVING COUNT_BIG(*)=2 AND COUNT(DISTINCT i.series_label)=2;
GO
