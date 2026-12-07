-- P06 checks for the eu-co2-standards gap recovery. Every check must pass; a failure raises and stops sqlcmd (-b).
SET NOCOUNT ON;
DECLARE @g varchar(64) = 'POLICIES_AND_INCENTIVES__EU_CO2_STANDARDS_GAP_RECOVERY';
DECLARE @s varchar(64) = 'POLICIES_AND_INCENTIVES__EU_CO2_STANDARDS';
DECLARE @r TABLE (check_name varchar(80), ok bit);

INSERT @r SELECT 'row_counts_additive_10_28',
 IIF((SELECT COUNT(*) FROM wds.policy_events WHERE source_id=@g)=10 AND (SELECT COUNT(*) FROM wds.fleet_co2_targets WHERE source_id=@g)=28,1,0);
INSERT @r SELECT 'row_counts_v1_unchanged_23_27',
 IIF((SELECT COUNT(*) FROM wds.policy_events WHERE source_id=@s)=23 AND (SELECT COUNT(*) FROM wds.fleet_co2_targets WHERE source_id=@s)=27,1,0);
INSERT @r SELECT 'every_target_joins_its_setting_event',
 IIF((SELECT COUNT(*) FROM wds.fleet_co2_targets t JOIN wds.policy_events e ON e.source_id=t.source_id
      AND e.source_snapshot_sha256=t.event_snapshot_sha256 AND e.event_code=t.event_code WHERE t.source_id=@g)=28,1,0);
INSERT @r SELECT 'every_row_has_a_registered_snapshot',
 IIF(NOT EXISTS (SELECT 1 FROM wds.fleet_co2_targets t WHERE t.source_id=@g AND NOT EXISTS (SELECT 1 FROM wds.source_snapshots s
      WHERE s.source_id=t.source_id AND s.snapshot_sha256=t.source_snapshot_sha256))
 AND NOT EXISTS (SELECT 1 FROM wds.policy_events e WHERE e.source_id=@g AND e.date_evidence_sha256 IS NOT NULL
      AND NOT EXISTS (SELECT 1 FROM wds.source_snapshots s WHERE s.source_id=@g AND s.snapshot_sha256=e.date_evidence_sha256)),1,0);
INSERT @r SELECT 'foreign_keys_and_checks_trusted',
 IIF(NOT EXISTS (SELECT 1 FROM sys.foreign_keys WHERE is_disabled=1 OR is_not_trusted=1)
 AND NOT EXISTS (SELECT 1 FROM sys.check_constraints WHERE is_disabled=1 OR is_not_trusted=1),1,0);
-- copied acts: identical dates in both sources
INSERT @r SELECT 'copied_events_equal_v1_dates',
 IIF((SELECT COUNT(*) FROM wds.policy_events a JOIN wds.policy_events b ON a.event_code=b.event_code AND a.source_snapshot_sha256=b.source_snapshot_sha256
      WHERE a.source_id=@g AND b.source_id=@s AND a.enacted_date=b.enacted_date AND a.effective_date=b.effective_date
        AND a.gazette_publication_date=b.gazette_publication_date AND a.public_known_date=b.public_known_date
        AND a.announced_date IS NULL AND b.announced_date IS NULL)=4,1,0);
INSERT @r SELECT 'new_acts_without_entry_into_force_rule_have_null_effective',
 IIF((SELECT COUNT(*) FROM wds.policy_events WHERE source_id=@g AND effective_date IS NULL)=6,1,0);
INSERT @r SELECT 'pending_proposal_is_announcement_only',
 IIF(EXISTS (SELECT 1 FROM wds.policy_events WHERE source_id=@g AND event_code='COM_2025_0995' AND announced_date='2025-12-16'
      AND enacted_date IS NULL AND effective_date IS NULL AND public_known_date IS NULL)
 AND NOT EXISTS (SELECT 1 FROM wds.fleet_co2_targets WHERE event_code='COM_2025_0995'),1,0);
-- values as printed
INSERT @r SELECT 'absolute_2025_2030_targets_2023_1623',
 IIF((SELECT COUNT(*) FROM wds.fleet_co2_targets WHERE source_id=@g AND event_code='CELEX_32023D1623' AND metric_code='FLEET_WIDE_TARGET'
      AND ((vehicle_category='M1' AND period_code='Y2025' AND target_value=93.6) OR (vehicle_category='M1' AND period_code='Y2030' AND target_value=49.5)
        OR (vehicle_category='N1' AND period_code='Y2025' AND target_value=153.9) OR (vehicle_category='N1' AND period_code='Y2030' AND target_value=90.6)))=4,1,0);
INSERT @r SELECT 'super_credit_rows_18_2_1',
 IIF((SELECT COUNT(*) FROM wds.fleet_co2_targets WHERE source_id=@g AND metric_code='SUPER_CREDIT_MULTIPLIER')=18
 AND (SELECT COUNT(*) FROM wds.fleet_co2_targets WHERE source_id=@g AND metric_code='SUPER_CREDIT_CAP' AND target_value=7.5)=2
 AND (SELECT COUNT(*) FROM wds.fleet_co2_targets WHERE source_id=@g AND metric_code='SUPER_CREDIT_VEHICLE_CAP' AND target_value=25000)=1,1,0);
-- forecast safety
INSERT @r SELECT CONCAT('known_rows_at_',d.as_of),
 IIF((SELECT COUNT(*) FROM wds.fleet_co2_targets_known_at(d.as_of) WHERE source_id=@g)=d.expected,1,0)
FROM (VALUES (CAST('1999-02-12' AS date),0),('1999-02-13',1),('2000-04-20',3),('2009-06-05',8),('2011-05-31',14),
             ('2014-04-05',19),('2019-04-24',19),('2019-04-25',8),('2023-08-09',8),('2023-08-10',12),('2026-12-03',12)) d(as_of,expected);
INSERT @r SELECT 'known_at_never_leaks_future_publication',
 IIF(NOT EXISTS (SELECT 1 FROM (VALUES (CAST('1999-02-13' AS date)),('2009-06-05'),('2014-04-05'),('2019-04-25'),('2023-08-10')) d(x)
      CROSS APPLY wds.fleet_co2_targets_known_at(d.x) k WHERE k.source_id=@g AND k.public_known_date > d.x),1,0);
INSERT @r SELECT 'repealed_443_510_super_credits_end_2019_12_31',
 IIF(NOT EXISTS (SELECT 1 FROM wds.fleet_co2_targets WHERE source_id=@g AND act_code IN ('CELEX_32009R0443','CELEX_32011R0510')
      AND (wording_valid_to IS NULL OR wording_valid_to<>'2019-12-31' OR wording_ended_known_date<>'2019-04-25')),1,0);
-- shared table: no mixing with v1 or other sources
INSERT @r SELECT 'v1_known_at_unchanged_with_additive_rows',
 IIF((SELECT COUNT(*) FROM wds.fleet_co2_targets_known_at('2026-12-02') WHERE source_id=@s)=14,1,0);
INSERT @r SELECT 'no_target_attached_to_another_source_event',
 IIF(NOT EXISTS (SELECT 1 FROM wds.fleet_co2_targets t JOIN wds.policy_events e ON e.event_code=t.event_code
      AND e.source_snapshot_sha256=t.event_snapshot_sha256 AND e.source_id<>t.source_id AND t.source_id=@g
      WHERE NOT EXISTS (SELECT 1 FROM wds.policy_events x WHERE x.source_id=t.source_id AND x.event_code=t.event_code
                        AND x.source_snapshot_sha256=t.event_snapshot_sha256)),1,0);
INSERT @r SELECT 'shared_celex_codes_have_equal_dates_across_sources',
 IIF(NOT EXISTS (SELECT 1 FROM wds.policy_events a JOIN wds.policy_events b ON a.event_code=b.event_code AND a.source_id<>b.source_id
      WHERE b.source_id=@g AND a.event_code LIKE 'CELEX[_]%'
        AND (a.enacted_date<>b.enacted_date OR ISNULL(a.effective_date,'19000101')<>ISNULL(b.effective_date,'19000101'))),1,0);
INSERT @r SELECT 'asof_join_other_source_events_no_fanout',
 IIF(NOT EXISTS (SELECT 1 FROM wds.policy_events e CROSS APPLY wds.fleet_co2_targets_known_at(e.public_known_date) k
      WHERE e.source_id<>@g AND k.source_id=@g AND e.public_known_date IS NOT NULL
      GROUP BY e.source_id,e.event_code,k.act_code,k.provision,k.vehicle_category,k.metric_code,k.period_code HAVING COUNT(*)>1),1,0);

SELECT check_name, IIF(ok=1,'PASS','FAIL') AS result FROM @r ORDER BY check_name;
SELECT vehicle_category, metric_code, COUNT(*) AS rows_loaded, MIN(public_known_date) AS first_published, MAX(public_known_date) AS last_published
FROM wds.fleet_co2_targets WHERE source_id=@g GROUP BY vehicle_category, metric_code ORDER BY vehicle_category, metric_code;
SELECT e.source_id, COUNT(DISTINCT e.event_code) AS events_joined_asof, COUNT(*) AS event_target_pairs
FROM wds.policy_events e CROSS APPLY wds.fleet_co2_targets_known_at(e.public_known_date) k
WHERE e.source_id<>@g AND k.source_id=@g GROUP BY e.source_id ORDER BY e.source_id;
SELECT source_id, COUNT(*) AS policy_events_rows FROM wds.policy_events GROUP BY source_id ORDER BY source_id;
IF EXISTS (SELECT 1 FROM @r WHERE ok=0) THROW 52000,'P06 check failed',1;
DECLARE @n int = (SELECT COUNT(*) FROM @r);
PRINT CONCAT('P06 checks passed: ',@n);
