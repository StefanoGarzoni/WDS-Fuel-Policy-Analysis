-- Post-S09 P06 checks for the companion source. Every check must pass; a failure raises and stops sqlcmd (-b).
SET NOCOUNT ON;
DECLARE @g varchar(64) = 'POLICIES_AND_INCENTIVES__ENVIRONMENTAL_REGULATIONS_GAP_RECOVERY';
DECLARE @v varchar(64) = 'POLICIES_AND_INCENTIVES__ENVIRONMENTAL_REGULATIONS';
DECLARE @r TABLE (check_name varchar(80), ok bit);

INSERT @r SELECT 'additive_row_counts',
 IIF((SELECT COUNT(*) FROM wds.source_snapshots WHERE source_id=@g)=17
 AND (SELECT COUNT(*) FROM wds.policy_events WHERE source_id=@g)=14
 AND (SELECT COUNT(*) FROM wds.vehicle_regulation_obligations WHERE source_id=@g)=33,1,0);
INSERT @r SELECT 'v1_and_ev_incentives_counts_unchanged',
 IIF((SELECT COUNT(*) FROM wds.policy_events WHERE source_id=@v)=35
 AND (SELECT COUNT(*) FROM wds.vehicle_regulation_obligations WHERE source_id=@v)=65
 AND (SELECT COUNT(*) FROM wds.policy_events WHERE source_id='POLICIES_AND_INCENTIVES__EV_INCENTIVES')=28
 AND (SELECT COUNT(*) FROM wds.policy_events)=77,1,0);
INSERT @r SELECT 'every_additive_obligation_joins_its_setting_event',
 IIF((SELECT COUNT(*) FROM wds.vehicle_regulation_obligations o
      JOIN wds.policy_events e ON e.source_id=o.source_id AND e.source_snapshot_sha256=o.event_snapshot_sha256 AND e.event_code=o.event_code
      WHERE o.source_id=@g AND o.public_known_date=e.gazette_publication_date)=33,1,0);
-- Cross-source: provisions owned by a v1 act (715/2007 art. 10(6); D.Lgs. 187/2021) join the v1 event of that act.
INSERT @r SELECT 'cross_source_owner_act_joins_v1_event',
 IIF((SELECT COUNT(*) FROM wds.vehicle_regulation_obligations o
      JOIN wds.policy_events a ON a.source_id=@v AND a.event_code=o.act_code WHERE o.source_id=@g)=8,1,0);
INSERT @r SELECT 'cross_source_dlgs187_shares_equal_directive_2019_1161',
 IIF((SELECT COUNT(*) FROM wds.vehicle_regulation_obligations i
      JOIN wds.vehicle_regulation_obligations e ON e.source_id=@v AND e.act_code='CELEX_32019L1161'
       AND e.scope_code=i.scope_code AND e.period_code=i.period_code AND e.min_share_pct=i.min_share_pct
       AND e.application_end_date=i.application_end_date
      WHERE i.source_id=@g AND i.act_code='IT_DLGS_187_2021')=6,1,0);
INSERT @r SELECT 'cross_source_dlgs187_event_dates_equal',
 IIF(EXISTS (SELECT 1 FROM wds.policy_events g JOIN wds.policy_events v ON v.event_code=g.event_code
      WHERE g.source_id=@g AND v.source_id=@v AND g.event_code='IT_DLGS_187_2021'
       AND g.enacted_date=v.enacted_date AND g.gazette_publication_date=v.gazette_publication_date),1,0);
INSERT @r SELECT 'repeal_after_application',
 IIF(NOT EXISTS (SELECT 1 FROM wds.vehicle_regulation_obligations
      WHERE source_id=@g AND act_repeal_date IS NOT NULL AND application_date>=act_repeal_date),1,0);
-- Publication safety of the additive rows.
INSERT @r SELECT CONCAT('additive_known_at_',d.as_of),
 IIF((SELECT COUNT(*) FROM wds.vehicle_regulation_obligations_known_at(d.as_of) WHERE source_id=@g)=d.expected,1,0)
FROM (VALUES (CAST('1974-06-14' AS date),0),('1974-06-15',2),('1991-08-29',11),('2021-11-28',27),('2021-11-29',33)) d(as_of,expected);
INSERT @r SELECT 'additive_known_at_never_leaks_future_publication',
 IIF(NOT EXISTS (SELECT 1 FROM (VALUES (CAST('1975-01-01' AS date)),('1988-02-08'),('1996-11-01'),('2008-07-27'),('2021-11-28')) d(x)
      CROSS APPLY wds.vehicle_regulation_obligations_known_at(d.x) k WHERE k.source_id=@g AND k.public_known_date > d.x),1,0);
INSERT @r SELECT 'earliest_additive_application_1975_10_01',
 IIF((SELECT MIN(application_date) FROM wds.vehicle_regulation_obligations WHERE source_id=@g)='19751001',1,0);
INSERT @r SELECT 'v1_latest_view_unchanged_by_companion',
 IIF((SELECT COUNT(*) FROM wds.vehicle_regulation_obligations_known_at('2026-12-03') WHERE source_id=@v)
   = (SELECT COUNT(*) FROM (SELECT DISTINCT act_code,provision,obligation_type,scope_code,emission_class,period_code
                            FROM wds.vehicle_regulation_obligations WHERE source_id=@v) k),1,0);
INSERT @r SELECT 'foreign_keys_and_checks_trusted',
 IIF(NOT EXISTS (SELECT 1 FROM sys.foreign_keys WHERE is_disabled=1 OR is_not_trusted=1)
 AND NOT EXISTS (SELECT 1 FROM sys.check_constraints WHERE is_disabled=1 OR is_not_trusted=1),1,0);

SELECT check_name, IIF(ok=1,'PASS','FAIL') AS result FROM @r ORDER BY check_name;
SELECT jurisdiction, obligation_type, COUNT(*) AS n, MIN(application_date) AS first_application, MAX(application_date) AS last_application
FROM wds.vehicle_regulation_obligations WHERE source_id=@g GROUP BY jurisdiction, obligation_type ORDER BY jurisdiction, obligation_type;
IF EXISTS (SELECT 1 FROM @r WHERE ok=0) THROW 52000,'Gap-recovery check failed',1;
DECLARE @n int = (SELECT COUNT(*) FROM @r);
PRINT CONCAT('Gap-recovery checks passed: ',@n);
