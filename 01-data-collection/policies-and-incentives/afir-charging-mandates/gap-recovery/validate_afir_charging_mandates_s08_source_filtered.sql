-- Source-filtered copy of ../validate_afir_charging_mandates_s08.sql for a database that also holds the
-- companion source AFIR_CHARGING_MANDATES_GAP_RECOVERY (post-S09 P06). Only the unfiltered source check differs.
-- S08 checks. Every check must pass; a failure raises and stops sqlcmd (-b).
SET NOCOUNT ON;
DECLARE @s varchar(64) = 'POLICIES_AND_INCENTIVES__AFIR_CHARGING_MANDATES';
DECLARE @r TABLE (check_name varchar(80), ok bit);

INSERT @r SELECT 'row_counts',
 IIF((SELECT COUNT(*) FROM wds.policy_events WHERE source_id=@s)=17
 AND (SELECT COUNT(*) FROM wds.charging_obligations WHERE source_id=@s)=87,1,0);
INSERT @r SELECT 'every_obligation_joins_setting_event_and_act',
 IIF((SELECT COUNT(*) FROM wds.charging_obligations o
      JOIN wds.policy_events e ON e.source_id=o.source_id AND e.source_snapshot_sha256=o.event_snapshot_sha256 AND e.event_code=o.event_code
      JOIN wds.policy_events a ON a.source_id=o.source_id AND a.event_code=o.act_code
      WHERE o.source_id=@s)=87,1,0);
INSERT @r SELECT 'no_wording_known_before_its_setting_event',
 IIF(NOT EXISTS (SELECT 1 FROM wds.charging_obligations o
      JOIN wds.policy_events e ON e.source_id=o.source_id AND e.source_snapshot_sha256=o.event_snapshot_sha256 AND e.event_code=o.event_code
      WHERE o.public_known_date < e.gazette_publication_date),1,0);
INSERT @r SELECT 'foreign_keys_and_checks_trusted',
 IIF(NOT EXISTS (SELECT 1 FROM sys.foreign_keys WHERE is_disabled=1 OR is_not_trusted=1)
 AND NOT EXISTS (SELECT 1 FROM sys.check_constraints WHERE is_disabled=1 OR is_not_trusted=1),1,0);
INSERT @r SELECT 'deadlines_not_before_enactment_of_the_act',
 IIF(NOT EXISTS (SELECT 1 FROM wds.charging_obligations o JOIN wds.policy_events a ON a.source_id=o.source_id AND a.event_code=o.act_code
      WHERE o.source_id=@s AND o.deadline_date < a.enacted_date),1,0);
INSERT @r SELECT 'one_date_field_per_row_and_value_rows_complete',
 IIF(NOT EXISTS (SELECT 1 FROM wds.charging_obligations WHERE source_id=@s AND deadline_date IS NOT NULL AND application_date IS NOT NULL)
 AND (SELECT COUNT(*) FROM wds.charging_obligations WHERE source_id=@s AND metric_code<>'NONE')=57
 AND NOT EXISTS (SELECT 1 FROM wds.charging_obligations WHERE source_id=@s AND metric_code<>'NONE' AND (target_text IS NULL OR target_unit IS NULL)),1,0);

-- Arithmetic across metrics of one provision: pool power >= individual point power x number of such points (10 provisions).
INSERT @r SELECT 'pool_power_covers_points_times_individual_power',
 IIF((SELECT COUNT(*) FROM wds.charging_obligations p
      JOIN wds.charging_obligations i ON i.source_id=p.source_id AND i.act_code=p.act_code AND i.provision=p.provision AND i.metric_code='INDIVIDUAL_POINT_POWER'
      JOIN wds.charging_obligations c ON c.source_id=p.source_id AND c.act_code=p.act_code AND c.provision=p.provision AND c.metric_code='POINT_COUNT_AT_INDIVIDUAL_POWER'
      WHERE p.source_id=@s AND p.metric_code='POOL_POWER_OUTPUT')=10
 AND NOT EXISTS (SELECT 1 FROM wds.charging_obligations p
      JOIN wds.charging_obligations i ON i.source_id=p.source_id AND i.act_code=p.act_code AND i.provision=p.provision AND i.metric_code='INDIVIDUAL_POINT_POWER'
      JOIN wds.charging_obligations c ON c.source_id=p.source_id AND c.act_code=p.act_code AND c.provision=p.provision AND c.metric_code='POINT_COUNT_AT_INDIVIDUAL_POWER'
      WHERE p.source_id=@s AND p.metric_code='POOL_POWER_OUTPUT' AND p.target_value < i.target_value*c.target_value),1,0);

-- Forecast safety: what was publicly known on each side of every publication that changes the answer.
INSERT @r SELECT CONCAT('known_rows_at_',d.as_of),
 IIF((SELECT COUNT(*) FROM wds.charging_obligations_known_at(d.as_of) WHERE source_id=@s)=d.expected,1,0)
FROM (VALUES (CAST('2012-08-10' AS date),0),('2012-08-11',2),('2014-10-27',2),('2014-10-28',8),('2020-06-18',15),('2020-06-19',15),
             ('2021-11-29',18),('2021-11-30',19),('2023-09-21',21),('2026-12-01',85)) d(as_of,expected);
INSERT @r SELECT 'afir_wording_unknown_until_its_publication',
 IIF((SELECT COUNT(*) FROM wds.charging_obligations_known_at('2023-09-21') WHERE source_id=@s AND event_code='CELEX_32023R1804')=0
 AND (SELECT COUNT(*) FROM wds.charging_obligations_known_at('2023-09-22') WHERE source_id=@s AND event_code='CELEX_32023R1804')=60,1,0);
INSERT @r SELECT 'implementing_regulation_2018_732_application_replaced_on_2020_06_19',
 IIF((SELECT application_date FROM wds.charging_obligations_known_at('2020-06-18') WHERE source_id=@s AND act_code='CELEX_32018R0732') IS NULL
 AND (SELECT application_date FROM wds.charging_obligations_known_at('2020-06-19') WHERE source_id=@s AND act_code='CELEX_32018R0732')='2020-12-07'
 AND (SELECT COUNT(*) FROM wds.charging_obligations_known_at('2020-06-19') WHERE source_id=@s AND act_code='CELEX_32018R0732')=1,1,0);
INSERT @r SELECT 'italian_arera_deadline_wording_replaced_on_2021_11_30',
 IIF((SELECT target_unit FROM wds.charging_obligations_known_at('2021-11-29') WHERE source_id=@s AND act_code='IT_DL_76_2020' AND provision='art. 57 c. 12') LIKE N'%of the decree'
 AND (SELECT target_unit FROM wds.charging_obligations_known_at('2021-11-30') WHERE source_id=@s AND act_code='IT_DL_76_2020' AND provision='art. 57 c. 12') LIKE N'%of the provision',1,0);
INSERT @r SELECT 'known_at_never_leaks_future_publication',
 IIF(NOT EXISTS (SELECT 1 FROM (VALUES (CAST('2012-08-11' AS date)),('2014-10-28'),('2017-01-13'),('2020-06-19'),('2021-11-30'),('2023-09-22'),('2025-06-18')) d(x)
      CROSS APPLY wds.charging_obligations_known_at(d.x) k WHERE k.public_known_date > d.x),1,0);
INSERT @r SELECT 'latest_view_one_row_per_obligation_key',
 IIF((SELECT COUNT(*) FROM wds.charging_obligations_known_at('2026-12-01') WHERE source_id=@s)
   = (SELECT COUNT(*) FROM (SELECT DISTINCT act_code,provision,obligation_type,scope_code,metric_code FROM wds.charging_obligations WHERE source_id=@s) k),1,0);
INSERT @r SELECT 'italian_wording_intervals_do_not_overlap',
 IIF(NOT EXISTS (SELECT 1 FROM wds.charging_obligations a JOIN wds.charging_obligations b
      ON a.source_id=b.source_id AND a.act_code=b.act_code AND a.provision=b.provision AND a.obligation_type=b.obligation_type
     AND a.scope_code=b.scope_code AND a.metric_code=b.metric_code AND a.obligation_id<b.obligation_id
     WHERE a.jurisdiction='IT' AND a.wording_valid_from<=ISNULL(b.wording_valid_to,'99991231') AND b.wording_valid_from<=ISNULL(a.wording_valid_to,'99991231')),1,0);
INSERT @r SELECT 'italian_rows_all_flagged_non_authentic',
 IIF(NOT EXISTS (SELECT 1 FROM wds.charging_obligations WHERE source_id=@s AND jurisdiction='IT' AND quality_flag NOT LIKE '%NON_AUTHENTIC_CONSOLIDATED_TEXT%')
 AND (SELECT COUNT(*) FROM wds.charging_obligations WHERE source_id=@s AND jurisdiction='IT')=11,1,0);
-- Legal events: announced, enacted and effective dates stay separate and are never inferred.
INSERT @r SELECT 'announced_date_null_and_effective_dates_have_evidence',
 IIF(NOT EXISTS (SELECT 1 FROM wds.policy_events WHERE source_id=@s AND announced_date IS NOT NULL)
 AND NOT EXISTS (SELECT 1 FROM wds.policy_events WHERE source_id=@s AND (effective_date IS NULL OR effective_evidence_sha256 IS NULL))
 AND (SELECT effective_date FROM wds.policy_events WHERE source_id=@s AND event_code='CELEX_32023R1804')='2023-10-12'
 AND (SELECT application_date FROM wds.charging_obligations WHERE source_id=@s AND act_code='CELEX_32023R1804' AND obligation_type='ACT_APPLICATION')='2024-04-13',1,0);

-- Shared table: other sources' events (if loaded) coexist with these without collision or mixing.
INSERT @r SELECT 'no_obligation_attached_to_another_source',
 IIF(NOT EXISTS (SELECT 1 FROM wds.charging_obligations WHERE source_id NOT IN (@s, @s+'_GAP_RECOVERY'))
 AND NOT EXISTS (SELECT 1 FROM wds.charging_obligations o JOIN wds.policy_events e ON e.event_code=o.event_code AND e.source_snapshot_sha256=o.event_snapshot_sha256 WHERE e.source_id<>o.source_id),1,0);

SELECT check_name, IIF(ok=1,'PASS','FAIL') AS result FROM @r ORDER BY check_name;
SELECT jurisdiction, COUNT(*) AS rows_loaded, MIN(public_known_date) AS first_published, MAX(public_known_date) AS last_published
FROM wds.charging_obligations WHERE source_id=@s GROUP BY jurisdiction ORDER BY jurisdiction;
SELECT source_id, COUNT(*) AS policy_events_rows FROM wds.policy_events GROUP BY source_id ORDER BY source_id;
IF EXISTS (SELECT 1 FROM @r WHERE ok=0) THROW 52000,'S08 check failed',1;
DECLARE @n int = (SELECT COUNT(*) FROM @r);
PRINT CONCAT('S08 checks passed: ',@n);
