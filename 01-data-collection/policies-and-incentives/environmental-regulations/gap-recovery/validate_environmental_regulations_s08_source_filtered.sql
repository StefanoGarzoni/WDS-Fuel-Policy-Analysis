-- Source-filtered copy of ../validate_environmental_regulations_s08.sql for a database that also holds the
-- companion source ENVIRONMENTAL_REGULATIONS_GAP_RECOVERY (post-S09 P06). Only the three unfiltered checks differ.
-- S08 checks. Every check must pass; a failure raises and stops sqlcmd (-b).
SET NOCOUNT ON;
DECLARE @s varchar(64) = 'POLICIES_AND_INCENTIVES__ENVIRONMENTAL_REGULATIONS';
DECLARE @r TABLE (check_name varchar(80), ok bit);

INSERT @r SELECT 'row_counts',
 IIF((SELECT COUNT(*) FROM wds.policy_events WHERE source_id=@s)=35
 AND (SELECT COUNT(*) FROM wds.vehicle_regulation_obligations WHERE source_id=@s)=65,1,0);
INSERT @r SELECT 'every_obligation_joins_setting_event_and_act',
 IIF((SELECT COUNT(*) FROM wds.vehicle_regulation_obligations o
      JOIN wds.policy_events e ON e.source_id=o.source_id AND e.source_snapshot_sha256=o.event_snapshot_sha256 AND e.event_code=o.event_code
      JOIN wds.policy_events a ON a.source_id=o.source_id AND a.event_code=o.act_code
      WHERE o.source_id=@s)=65,1,0);
INSERT @r SELECT 'no_wording_known_before_its_setting_event',
 IIF(NOT EXISTS (SELECT 1 FROM wds.vehicle_regulation_obligations o
      JOIN wds.policy_events e ON e.source_id=o.source_id AND e.source_snapshot_sha256=o.event_snapshot_sha256 AND e.event_code=o.event_code
      WHERE o.public_known_date < e.gazette_publication_date),1,0);
INSERT @r SELECT 'foreign_keys_and_checks_trusted',
 IIF(NOT EXISTS (SELECT 1 FROM sys.foreign_keys WHERE is_disabled=1 OR is_not_trusted=1)
 AND NOT EXISTS (SELECT 1 FROM sys.check_constraints WHERE is_disabled=1 OR is_not_trusted=1),1,0);

-- Forecast safety: the Euro 5 regional-plan date as publicly known on each side of every postponement.
INSERT @r SELECT CONCAT('euro5_plan_known_at_',d.as_of),
 IIF((SELECT COUNT(*) FROM wds.vehicle_regulation_obligations_known_at(d.as_of)
      WHERE source_id=@s AND obligation_type='REGIONAL_PLAN_LIMIT_REQUIRED')=IIF(d.expected IS NULL,0,1)
 AND ISNULL((SELECT application_date FROM wds.vehicle_regulation_obligations_known_at(d.as_of)
      WHERE source_id=@s AND obligation_type='REGIONAL_PLAN_LIMIT_REQUIRED'),'19000101')=ISNULL(d.expected,'19000101'),1,0)
FROM (VALUES (CAST('2023-09-11' AS date),CAST(NULL AS date)),('2023-09-12','2025-10-01'),('2025-07-18','2025-10-01'),
             ('2025-07-19','2026-10-01'),('2026-09-27','2026-10-01'),('2026-09-28','2027-10-01'),('2026-12-01','2027-10-01')) d(as_of,expected);
INSERT @r SELECT CONCAT('bus_euro2_known_at_',d.as_of),
 IIF((SELECT application_date FROM wds.vehicle_regulation_obligations_known_at(d.as_of)
      WHERE source_id=@s AND act_code='IT_DL_121_2021' AND emission_class=N'Euro 2')=d.expected,1,0)
FROM (VALUES (CAST('2022-12-28' AS date),CAST('2023-01-01' AS date)),('2022-12-29','2024-01-01'),
             ('2023-12-29','2024-01-01'),('2023-12-30','2024-01-31')) d(as_of,expected);
INSERT @r SELECT 'known_at_never_leaks_future_publication',
 IIF(NOT EXISTS (SELECT 1 FROM (VALUES (CAST('1991-08-29' AS date)),('2007-06-28'),('2019-12-23'),('2021-11-09'),('2025-07-18')) d(x)
      CROSS APPLY wds.vehicle_regulation_obligations_known_at(d.x) k WHERE k.public_known_date > d.x),1,0);
INSERT @r SELECT 'nothing_known_before_first_publication',
 IIF((SELECT COUNT(*) FROM wds.vehicle_regulation_obligations_known_at('1991-08-29') WHERE source_id=@s)=0
 AND (SELECT COUNT(*) FROM wds.vehicle_regulation_obligations_known_at('1991-08-30') WHERE source_id=@s)=2,1,0);
-- superseded wordings drop out: one row per distinct obligation key
INSERT @r SELECT 'latest_view_one_row_per_obligation',
 IIF((SELECT COUNT(*) FROM wds.vehicle_regulation_obligations_known_at('2026-12-01') WHERE source_id=@s)
   = (SELECT COUNT(*) FROM (SELECT DISTINCT act_code,provision,obligation_type,scope_code,emission_class,period_code
                            FROM wds.vehicle_regulation_obligations WHERE source_id=@s) k),1,0);
INSERT @r SELECT 'wording_intervals_do_not_overlap',
 IIF(NOT EXISTS (SELECT 1 FROM wds.vehicle_regulation_obligations a JOIN wds.vehicle_regulation_obligations b
      ON a.source_id=b.source_id AND a.act_code=b.act_code AND a.provision=b.provision AND a.obligation_type=b.obligation_type
     AND a.scope_code=b.scope_code AND ISNULL(a.emission_class,N'')=ISNULL(b.emission_class,N'') AND a.period_code=b.period_code
     AND a.obligation_id<b.obligation_id
     AND a.wording_valid_from<=ISNULL(b.wording_valid_to,'99991231') AND b.wording_valid_from<=ISNULL(a.wording_valid_to,'99991231')),1,0);

-- Shared table: ev-incentives events live in wds.policy_events without collision or source mixing.
INSERT @r SELECT 'shared_policy_events_sources_isolated',
 IIF((SELECT COUNT(*) FROM wds.policy_events WHERE source_id='POLICIES_AND_INCENTIVES__EV_INCENTIVES')=28
 AND (SELECT COUNT(*) FROM wds.policy_events WHERE source_id=@s)=35,1,0);
INSERT @r SELECT 'no_obligation_attached_to_another_source',
 IIF(NOT EXISTS (SELECT 1 FROM wds.vehicle_regulation_obligations WHERE source_id NOT IN (@s, @s+'_GAP_RECOVERY')),1,0);

SELECT check_name, IIF(ok=1,'PASS','FAIL') AS result FROM @r ORDER BY check_name;
SELECT jurisdiction, COUNT(*) AS rows_loaded, MIN(application_date) AS first_application, MAX(application_date) AS last_application
FROM wds.vehicle_regulation_obligations WHERE source_id=@s GROUP BY jurisdiction ORDER BY jurisdiction;
IF EXISTS (SELECT 1 FROM @r WHERE ok=0) THROW 52000,'S08 check failed',1;
DECLARE @n int = (SELECT COUNT(*) FROM @r);
PRINT CONCAT('S08 checks passed: ',@n);
