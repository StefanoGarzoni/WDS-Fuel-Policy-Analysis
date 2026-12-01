-- S08 same-source and cross-dataset checks. Needs ev-incentives loaded. Any failed check raises an error.
SET NOCOUNT ON;
DECLARE @s varchar(64)='POLICIES_AND_INCENTIVES__ECOBONUS_BOOKINGS';
DECLARE @e varchar(64)='POLICIES_AND_INCENTIVES__EV_INCENTIVES';
DECLARE @r TABLE(check_name varchar(80), actual bigint, expected bigint);

INSERT @r SELECT 'rows', COUNT(*), 79 FROM wds.incentive_utilization WHERE source_id=@s;
INSERT @r SELECT 'rows_with_snapshot', COUNT(*), 79 FROM wds.incentive_utilization u JOIN wds.source_snapshots x
 ON x.source_id=u.source_id AND x.snapshot_sha256=u.source_snapshot_sha256 WHERE u.source_id=@s;
INSERT @r SELECT 'headline_total', SUM(value_count), 19567 FROM wds.incentive_utilization WHERE source_id=@s
 AND report_scope='VEHICLES' AND geography_level='country' AND dimension='total' AND booking_status='all';
INSERT @r SELECT 'region_total_'+booking_status, SUM(value_count),
 CASE booking_status WHEN 'all' THEN 19567 WHEN 'active' THEN 9314 ELSE 10253 END
 FROM wds.incentive_utilization WHERE source_id=@s AND geography_level='region' GROUP BY booking_status;
INSERT @r SELECT dimension+'_total', SUM(value_count), 19567 FROM wds.incentive_utilization WHERE source_id=@s
 AND dimension IN('vehicle_group','vehicle_subcategory') GROUP BY dimension;
INSERT @r SELECT 'retrofit_fuel_total', SUM(value_count), 9637 FROM wds.incentive_utilization WHERE source_id=@s AND dimension='fuel';
INSERT @r SELECT 'certified_rows', COUNT(*), 74 FROM wds.incentive_utilization WHERE source_id=@s AND report_scope='VEHICLES';
-- leakage
INSERT @r SELECT 'known_before_retrieval', COUNT(*), 0 FROM wds.incentive_utilization_known_at('2026-12-01 16:28:07') WHERE source_id=@s;
INSERT @r SELECT 'known_after_last_retrieval', COUNT(*), 79 FROM wds.incentive_utilization_known_at('2026-12-01 16:29:30') WHERE source_id=@s;
-- cross-dataset: the program label joins to ev-incentives without changing the grain
INSERT @r SELECT 'program_join_keeps_grain', COUNT(*), 79 FROM wds.incentive_utilization u
 JOIN (SELECT DISTINCT program_code FROM wds.incentive_programs WHERE source_id=@e) p ON p.program_code=u.program_code WHERE u.source_id=@s;
-- cross-dataset plausibility bound, assuming retrofit bookings draw on the 2026 allocation (the capture does not say so):
-- bookings x legal grant by fuel must not exceed that allocation. Nothing derived is stored.
DECLARE @bound decimal(18,2)=(SELECT SUM(u.value_count*t.amount_eur) FROM wds.incentive_utilization u
 JOIN wds.incentive_grant_terms t ON t.source_id=@e AND t.measure_code='DPCM_20260610' AND t.vehicle_category=N'M1 retrofit'
  AND t.vehicle_condition LIKE CASE u.entity_label WHEN N'Gpl' THEN N'LPG system%' WHEN N'Metano' THEN N'methane system%' END
 WHERE u.source_id=@s AND u.dimension='fuel');
DECLARE @alloc decimal(18,2)=(SELECT SUM(amount_eur) FROM wds.incentive_funding WHERE source_id=@e
 AND measure_code='DPCM_20260610' AND measure_item=N'retrofit' AND fiscal_year=2026);
PRINT CONCAT('retrofit_bound_eur=',@bound,' allocation_2026_eur=',@alloc);
INSERT @r SELECT 'retrofit_bound_within_allocation', IIF(@bound>0 AND @bound<=@alloc,1,0), 1;

SELECT check_name, actual, expected, IIF(actual=expected,'PASS','FAIL') AS result FROM @r;
IF (SELECT COUNT(*) FROM @r)<>14 OR EXISTS(SELECT 1 FROM @r WHERE actual<>expected OR actual IS NULL)
 THROW 51210, 'S08 validation failed', 1;
