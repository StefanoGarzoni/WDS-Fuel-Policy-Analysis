-- Gap recovery S08 checks. Needs ev-incentives, v1 and gap-recovery loaded. Any failed check raises an error.
SET NOCOUNT ON;
DECLARE @s varchar(64)='POLICIES_AND_INCENTIVES__ECOBONUS_BOOKINGS';
DECLARE @e varchar(64)='POLICIES_AND_INCENTIVES__EV_INCENTIVES';
DECLARE @r1 char(64)='ba02000f3758542af8ccfae581da750fc6ea7d501ea7f5bda090f3c98f7395b6';
DECLARE @r2 char(64)='b7b3d102325e213b9420f006d355ba4d6382c12334dcaf3866396c6516286da5';
DECLARE @p1 char(64)='d7653c60a1c944f81f168e6109f5e2ee17185bb357fb69c3dc45755e896458b1';
DECLARE @r TABLE(check_name varchar(80), actual decimal(19,4), expected decimal(19,4));
DECLARE @g TABLE(v decimal(19,4));

INSERT @r SELECT 'rows', COUNT(*), 34 FROM wds.incentive_utilization_reported WHERE source_id=@s;
INSERT @r SELECT 'rows_r1', COUNT(*), 25 FROM wds.incentive_utilization_reported WHERE source_id=@s AND source_snapshot_sha256=@r1;
INSERT @r SELECT 'rows_r2', COUNT(*), 9 FROM wds.incentive_utilization_reported WHERE source_id=@s AND source_snapshot_sha256=@r2;
INSERT @r SELECT 'rows_with_snapshot', COUNT(*), 34 FROM wds.incentive_utilization_reported u JOIN wds.source_snapshots x
 ON x.source_id=u.source_id AND x.snapshot_sha256=u.source_snapshot_sha256 WHERE u.source_id=@s;
INSERT @r SELECT 'rows_with_reference_date', COUNT(*), 9 FROM wds.incentive_utilization_reported WHERE source_id=@s AND reference_date IS NOT NULL;
-- v1 scope untouched by the additive load
INSERT @r SELECT 'v1_rows_unchanged', COUNT(*), 79 FROM wds.incentive_utilization WHERE source_id=@s;
-- P1 is archived but not loaded (EBB-010): no snapshot row, no funding row from this source
INSERT @r SELECT 'p1_not_registered', COUNT(*), 0 FROM wds.source_snapshots WHERE source_id=@s AND snapshot_sha256=@p1;
INSERT @r SELECT 'no_funding_rows_from_bookings', COUNT(*), 0 FROM wds.incentive_funding WHERE source_id=@s;
-- R1 retrofit arithmetic in SQL
INSERT @r SELECT 'retrofit_bookings_parts', SUM(CASE WHEN segment=N'prenotazioni attive' THEN -value ELSE value END), 0
 FROM wds.incentive_utilization_reported WHERE source_id=@s AND scope='RETROFIT' AND measure_code='active_bookings';
INSERT @r SELECT 'retrofit_value_parts', SUM(CASE WHEN segment=N'prenotazioni attive' THEN -value ELSE value END), 0
 FROM wds.incentive_utilization_reported WHERE source_id=@s AND scope='RETROFIT' AND measure_code='active_booked_value';
-- cross-dataset: booked retrofit value = bookings x legal grant of DPCM 20 May 2024 (ev-incentives T089/T090)
INSERT @r SELECT 'retrofit_value_equals_count_x_grant', COUNT(*), 2
 FROM wds.incentive_utilization_reported c
 JOIN wds.incentive_utilization_reported a ON a.source_id=c.source_id AND a.source_snapshot_sha256=c.source_snapshot_sha256
  AND a.scope=c.scope AND a.segment=c.segment AND a.measure_code='active_booked_value'
 JOIN wds.incentive_grant_terms t ON t.source_id=@e AND t.measure_code='DPCM_20240520' AND t.vehicle_category=N'M1 retrofit'
  AND t.vehicle_condition LIKE CASE c.segment WHEN N'prenotazioni attive: impianti a GPL' THEN N'LPG system%'
                                              WHEN N'prenotazioni attive: impianti a metano' THEN N'methane system%' END
 WHERE c.source_id=@s AND c.scope='RETROFIT' AND c.measure_code='active_bookings' AND c.value*t.amount_eur=a.value;
-- program label joins to ev-incentives without fan-out
INSERT @r SELECT 'program_join_keeps_grain', COUNT(*), 34 FROM wds.incentive_utilization_reported u
 JOIN (SELECT DISTINCT program_code FROM wds.incentive_programs WHERE source_id=@e) p ON p.program_code=u.program_code WHERE u.source_id=@s;
-- leakage: R1 public from the end of 2024-07-05, R2 from the end of 2024-08-07
INSERT @r SELECT 'known_before_r1_day_end', COUNT(*), 0 FROM wds.incentive_utilization_reported_known_at('2024-07-05 23:59:59') WHERE source_id=@s;
INSERT @r SELECT 'known_after_r1_day', COUNT(*), 25 FROM wds.incentive_utilization_reported_known_at('2024-07-06 00:00:00') WHERE source_id=@s;
INSERT @r SELECT 'known_after_r2_day', COUNT(*), 34 FROM wds.incentive_utilization_reported_known_at('2024-08-08 00:00:00') WHERE source_id=@s;
INSERT @r SELECT 'reference_not_after_publication', COUNT(*), 0 FROM wds.incentive_utilization_reported
 WHERE source_id=@s AND reference_date > published_date;

SELECT check_name, actual, expected, CASE WHEN actual=expected THEN 'PASS' ELSE 'FAIL' END AS result FROM @r;
IF EXISTS(SELECT 1 FROM @r WHERE actual<>expected OR actual IS NULL) THROW 51210, 'gap-recovery S08 check failed', 1;
IF (SELECT COUNT(*) FROM @r)<>16 THROW 51211, 'gap-recovery S08: unexpected number of checks', 1;
PRINT 'gap-recovery S08: 16 of 16 checks PASS';
