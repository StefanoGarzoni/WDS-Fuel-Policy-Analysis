-- S08 checks. Every check must pass; a failure raises and stops sqlcmd (-b).
SET NOCOUNT ON;
DECLARE @s varchar(64) = 'POLICIES_AND_INCENTIVES__EU_CO2_STANDARDS';
DECLARE @r TABLE (check_name varchar(80), ok bit);

INSERT @r SELECT 'row_counts',
 IIF((SELECT COUNT(*) FROM wds.policy_events WHERE source_id=@s)=23
 AND (SELECT COUNT(*) FROM wds.fleet_co2_targets WHERE source_id=@s)=27,1,0);
INSERT @r SELECT 'every_target_joins_setting_event_and_act',
 IIF((SELECT COUNT(*) FROM wds.fleet_co2_targets t
      JOIN wds.policy_events e ON e.source_id=t.source_id AND e.source_snapshot_sha256=t.event_snapshot_sha256 AND e.event_code=t.event_code
      JOIN wds.policy_events a ON a.source_id=t.source_id AND a.event_code=t.act_code
      WHERE t.source_id=@s)=27,1,0);
INSERT @r SELECT 'wording_starts_at_entry_into_force_and_known_at_publication',
 IIF(NOT EXISTS (SELECT 1 FROM wds.fleet_co2_targets t
      JOIN wds.policy_events e ON e.source_id=t.source_id AND e.source_snapshot_sha256=t.event_snapshot_sha256 AND e.event_code=t.event_code
      WHERE t.source_id=@s AND (t.wording_valid_from<>e.effective_date OR t.public_known_date<>e.gazette_publication_date)),1,0);
INSERT @r SELECT 'foreign_keys_and_checks_trusted',
 IIF(NOT EXISTS (SELECT 1 FROM sys.foreign_keys WHERE is_disabled=1 OR is_not_trusted=1)
 AND NOT EXISTS (SELECT 1 FROM sys.check_constraints WHERE is_disabled=1 OR is_not_trusted=1),1,0);
INSERT @r SELECT 'event_dates_ordered_announced_null',
 IIF(NOT EXISTS (SELECT 1 FROM wds.policy_events WHERE source_id=@s
      AND (announced_date IS NOT NULL OR NOT (enacted_date<=gazette_publication_date AND gazette_publication_date<=effective_date)
           OR effective_evidence_sha256 IS NULL)),1,0);
-- Mixed grain: annual target years against daily legal dates.
INSERT @r SELECT 'no_target_year_before_the_setting_act_year',
 IIF(NOT EXISTS (SELECT 1 FROM wds.fleet_co2_targets t JOIN wds.policy_events e
      ON e.source_id=t.source_id AND e.source_snapshot_sha256=t.event_snapshot_sha256 AND e.event_code=t.event_code
      WHERE t.source_id=@s AND t.applies_from_year < YEAR(e.enacted_date)),1,0);
INSERT @r SELECT 'wording_intervals_do_not_overlap',
 IIF(NOT EXISTS (SELECT 1 FROM wds.fleet_co2_targets a JOIN wds.fleet_co2_targets b
      ON a.source_id=b.source_id AND a.act_code=b.act_code AND a.provision=b.provision AND a.vehicle_category=b.vehicle_category
     AND a.metric_code=b.metric_code AND a.period_code=b.period_code AND a.target_id<b.target_id
     WHERE a.source_id=@s AND a.wording_valid_from<=ISNULL(b.wording_valid_to,'99991231') AND b.wording_valid_from<=ISNULL(a.wording_valid_to,'99991231')),1,0);
INSERT @r SELECT 'repealed_regulations_end_2019_12_31',
 IIF(NOT EXISTS (SELECT 1 FROM wds.fleet_co2_targets WHERE source_id=@s AND act_code IN ('CELEX_32009R0443','CELEX_32011R0510')
      AND (wording_valid_to IS NULL OR wording_valid_to>'2019-12-31')),1,0);

-- Forecast safety: what was publicly known on each side of every publication that changes the answer.
INSERT @r SELECT CONCAT('known_rows_at_',d.as_of),
 IIF((SELECT COUNT(*) FROM wds.fleet_co2_targets_known_at(d.as_of) WHERE source_id=@s)=d.expected,1,0)
FROM (VALUES (CAST('2009-06-04' AS date),0),('2009-06-05',3),('2011-05-31',5),('2019-04-24',5),('2019-04-25',12),
             ('2023-04-24',12),('2023-04-25',12),('2025-06-18',12),('2025-06-19',14),('2026-12-02',14)) d(as_of,expected);
INSERT @r SELECT 'repealed_443_510_wordings_dropped_when_2019_631_published',
 IIF((SELECT COUNT(*) FROM wds.fleet_co2_targets_known_at('2019-04-24') WHERE source_id=@s AND act_code IN ('CELEX_32009R0443','CELEX_32011R0510'))=5
 AND (SELECT COUNT(*) FROM wds.fleet_co2_targets_known_at('2019-04-25') WHERE source_id=@s AND act_code IN ('CELEX_32009R0443','CELEX_32011R0510'))=0,1,0);
INSERT @r SELECT 'deleted_zlev_2030_benchmarks_dropped_when_2023_851_published',
 IIF((SELECT COUNT(*) FROM wds.fleet_co2_targets_known_at('2023-04-24') WHERE source_id=@s AND provision='Art. 1(7)')=2
 AND (SELECT COUNT(*) FROM wds.fleet_co2_targets_known_at('2023-04-25') WHERE source_id=@s AND provision='Art. 1(7)')=0,1,0);
INSERT @r SELECT 'ended_wordings_end_on_publication_of_a_loaded_act',
 IIF(NOT EXISTS (SELECT 1 FROM wds.fleet_co2_targets t WHERE t.source_id=@s AND t.wording_ended_known_date IS NOT NULL
      AND NOT EXISTS (SELECT 1 FROM wds.policy_events e WHERE e.source_id=@s AND e.gazette_publication_date=t.wording_ended_known_date
                      AND (e.effective_date=DATEADD(day,1,t.wording_valid_to)
                           OR (e.event_code='CELEX_32019R0631' AND t.wording_valid_to='2019-12-31')))),1,0);
INSERT @r SELECT 'car_2030_reduction_37_5_until_2023_851_published_then_55',
 IIF((SELECT target_value FROM wds.fleet_co2_targets_known_at('2023-04-24') WHERE source_id=@s AND vehicle_category='M1' AND metric_code='REDUCTION_VS_2021_TARGET' AND period_code='Y2030')=37.5
 AND (SELECT target_value FROM wds.fleet_co2_targets_known_at('2023-04-25') WHERE source_id=@s AND vehicle_category='M1' AND metric_code='REDUCTION_VS_2021_TARGET' AND period_code='Y2030')=55,1,0);
INSERT @r SELECT 'car_95g_wording_switches_to_333_2014_on_publication',
 IIF((SELECT event_code FROM wds.fleet_co2_targets_known_at('2014-04-04') WHERE source_id=@s AND act_code='CELEX_32009R0443' AND period_code='Y2020')='CELEX_32009R0443'
 AND (SELECT event_code FROM wds.fleet_co2_targets_known_at('2014-04-05') WHERE source_id=@s AND act_code='CELEX_32009R0443' AND period_code='Y2020')='CELEX_32014R0333',1,0);
INSERT @r SELECT 'known_at_never_leaks_future_publication',
 IIF(NOT EXISTS (SELECT 1 FROM (VALUES (CAST('2009-06-05' AS date)),('2014-03-20'),('2014-04-05'),('2019-04-25'),('2023-04-25'),('2025-06-19')) d(x)
      CROSS APPLY wds.fleet_co2_targets_known_at(d.x) k WHERE k.public_known_date > d.x),1,0);
INSERT @r SELECT 'latest_view_one_row_per_open_target_key',
 IIF((SELECT COUNT(*) FROM wds.fleet_co2_targets_known_at('2026-12-02') WHERE source_id=@s)
   = (SELECT COUNT(*) FROM wds.fleet_co2_targets WHERE source_id=@s AND wording_valid_to IS NULL),1,0);

-- Shared wds.policy_events: other policy sources coexist without collision, mixing or fan-out.
INSERT @r SELECT 'no_target_attached_to_another_source_event',
 IIF(NOT EXISTS (SELECT 1 FROM wds.fleet_co2_targets WHERE source_id<>@s)
 AND NOT EXISTS (SELECT 1 FROM wds.fleet_co2_targets t JOIN wds.policy_events e ON e.event_code=t.event_code AND e.source_snapshot_sha256=t.event_snapshot_sha256 WHERE e.source_id<>t.source_id),1,0);
INSERT @r SELECT 'shared_celex_codes_have_equal_dates_across_sources',
 IIF(NOT EXISTS (SELECT 1 FROM wds.policy_events a JOIN wds.policy_events b ON a.event_code=b.event_code AND a.source_id<>@s AND b.source_id=@s
      WHERE a.event_code LIKE 'CELEX[_]%' AND (a.enacted_date<>b.enacted_date OR a.effective_date<>b.effective_date)),1,0);
-- As-of join: each other-source event sees at most one known wording per target key (no fan-out).
INSERT @r SELECT 'asof_join_other_source_events_no_fanout',
 IIF(NOT EXISTS (SELECT 1 FROM wds.policy_events e CROSS APPLY wds.fleet_co2_targets_known_at(e.public_known_date) k
      WHERE e.source_id<>@s AND k.source_id=@s
      GROUP BY e.source_id,e.event_code,k.act_code,k.provision,k.vehicle_category,k.metric_code,k.period_code HAVING COUNT(*)>1),1,0);

SELECT check_name, IIF(ok=1,'PASS','FAIL') AS result FROM @r ORDER BY check_name;
SELECT vehicle_category, metric_code, COUNT(*) AS rows_loaded, MIN(public_known_date) AS first_published, MAX(public_known_date) AS last_published
FROM wds.fleet_co2_targets WHERE source_id=@s GROUP BY vehicle_category, metric_code ORDER BY vehicle_category, metric_code;
SELECT e.source_id, COUNT(DISTINCT e.event_code) AS events_joined_asof, COUNT(*) AS event_target_pairs
FROM wds.policy_events e CROSS APPLY wds.fleet_co2_targets_known_at(e.public_known_date) k
WHERE e.source_id<>@s AND k.source_id=@s GROUP BY e.source_id ORDER BY e.source_id;
SELECT source_id, COUNT(*) AS policy_events_rows FROM wds.policy_events GROUP BY source_id ORDER BY source_id;
IF EXISTS (SELECT 1 FROM @r WHERE ok=0) THROW 52000,'S08 check failed',1;
DECLARE @n int = (SELECT COUNT(*) FROM @r);
PRINT CONCAT('S08 checks passed: ',@n);
