-- Post-S09 P06 checks for the companion source. Every check must pass; a failure raises and stops sqlcmd (-b).
SET NOCOUNT ON;
DECLARE @g varchar(64) = 'POLICIES_AND_INCENTIVES__AFIR_CHARGING_MANDATES_GAP_RECOVERY';
DECLARE @v varchar(64) = 'POLICIES_AND_INCENTIVES__AFIR_CHARGING_MANDATES';
DECLARE @sha char(64) = '2ab32d2c3b2ce9956894d494a46ce5558a9781e9bcec102146b381790166f4bd';
DECLARE @r TABLE (check_name varchar(80), ok bit);

INSERT @r SELECT 'additive_row_counts',
 IIF((SELECT COUNT(*) FROM wds.data_sources WHERE source_id=@g)=1
 AND (SELECT COUNT(*) FROM wds.source_snapshots WHERE source_id=@g)=1
 AND (SELECT COUNT(*) FROM wds.policy_events WHERE source_id=@g)=1
 AND (SELECT COUNT(*) FROM wds.charging_obligations WHERE source_id=@g)=4,1,0);
INSERT @r SELECT 'v1_and_other_sources_counts_unchanged',
 IIF((SELECT COUNT(*) FROM wds.policy_events WHERE source_id=@v)=17
 AND (SELECT COUNT(*) FROM wds.charging_obligations WHERE source_id=@v)=87
 AND (SELECT COUNT(*) FROM wds.policy_events WHERE source_id='POLICIES_AND_INCENTIVES__EV_INCENTIVES')=28
 AND (SELECT COUNT(*) FROM wds.policy_events WHERE source_id='POLICIES_AND_INCENTIVES__ENVIRONMENTAL_REGULATIONS')=35
 AND (SELECT COUNT(*) FROM wds.policy_events)=81
 AND (SELECT COUNT(*) FROM wds.charging_obligations)=91,1,0);
INSERT @r SELECT 'lineage_every_additive_row_on_its_snapshot',
 IIF(NOT EXISTS (SELECT 1 FROM wds.charging_obligations WHERE source_id=@g AND (source_snapshot_sha256<>@sha OR event_snapshot_sha256<>@sha))
 AND NOT EXISTS (SELECT 1 FROM wds.policy_events WHERE source_id=@g AND (source_snapshot_sha256<>@sha OR date_evidence_sha256<>@sha OR effective_evidence_sha256<>@sha))
 AND EXISTS (SELECT 1 FROM wds.source_snapshots WHERE source_id=@g AND snapshot_sha256=@sha
             AND raw_file_path LIKE N'%/gap-recovery/raw/20261203T161704Z/011_eu_32024R1679_eng.xhtml'),1,0);
INSERT @r SELECT 'every_additive_obligation_joins_its_setting_event',
 IIF((SELECT COUNT(*) FROM wds.charging_obligations o
      JOIN wds.policy_events e ON e.source_id=o.source_id AND e.source_snapshot_sha256=o.event_snapshot_sha256 AND e.event_code=o.event_code
      WHERE o.source_id=@g AND o.public_known_date=e.gazette_publication_date)=4,1,0);
INSERT @r SELECT 'tent_event_dates_separate_and_ordered',
 IIF(EXISTS (SELECT 1 FROM wds.policy_events WHERE source_id=@g AND event_code='CELEX_32024R1679' AND announced_date IS NULL
      AND enacted_date='20240613' AND gazette_publication_date='20240628' AND effective_date='20240718' AND public_known_date='20240628'),1,0);
INSERT @r SELECT 'tent_targets_original_units',
 IIF((SELECT COUNT(*) FROM wds.charging_obligations WHERE source_id=@g AND deadline_date='20301231' AND application_date IS NULL AND (
       (provision='Art. 38(1)(b)' AND metric_code='STATIONS_PER_TERMINAL' AND comparator='MIN' AND target_value=1)
    OR (provision='Art. 38(1)(b)' AND metric_code='MAX_DISTANCE_FROM_TERMINAL' AND comparator='MAX' AND target_value=3 AND target_unit=N'km')
    OR (provision='Art. 41(1)(c)' AND metric_code='STATIONS_PER_HUB' AND comparator='MIN' AND target_value=1)))=3
 AND EXISTS (SELECT 1 FROM wds.charging_obligations WHERE source_id=@g AND metric_code='NONE' AND target_value IS NULL AND deadline_date IS NULL
             AND quality_flag LIKE '%NO_NUMERIC_TARGET%'),1,0);
INSERT @r SELECT 'best_efforts_flag_on_art_38_only',
 IIF((SELECT COUNT(*) FROM wds.charging_obligations WHERE source_id=@g AND quality_flag LIKE '%BEST_EFFORTS_DUTY%')=2
 AND NOT EXISTS (SELECT 1 FROM wds.charging_obligations WHERE source_id=@g AND quality_flag LIKE '%BEST_EFFORTS_DUTY%' AND provision<>'Art. 38(1)(b)'),1,0);
-- Cross-source: the redefined AFIR network references point at an act loaded by the v1 source, known earlier.
INSERT @r SELECT 'cross_source_afir_event_precedes_tent_redefinition',
 IIF(EXISTS (SELECT 1 FROM wds.policy_events a JOIN wds.policy_events t ON t.source_id=@g AND t.event_code='CELEX_32024R1679'
      WHERE a.source_id=@v AND a.event_code='CELEX_32023R1804' AND a.public_known_date < t.public_known_date),1,0);
INSERT @r SELECT 'no_key_collision_with_v1',
 IIF(NOT EXISTS (SELECT 1 FROM wds.charging_obligations g JOIN wds.charging_obligations v ON v.source_id=@v
      AND v.act_code=g.act_code AND v.provision=g.provision AND v.obligation_type=g.obligation_type AND v.scope_code=g.scope_code AND v.metric_code=g.metric_code
      WHERE g.source_id=@g)
 AND NOT EXISTS (SELECT 1 FROM wds.policy_events WHERE source_id=@v AND event_code='CELEX_32024R1679'),1,0);
-- AFIR-006: the date resolution is a condition of use, not applied in SQL.
INSERT @r SELECT 'afir_006_resolution_not_applied_to_v1_row',
 IIF(EXISTS (SELECT 1 FROM wds.charging_obligations WHERE source_id=@v AND obligation_id='OBL_2fa424a04e7ee6f39189'
      AND application_date IS NULL AND quality_flag LIKE '%NO_DATE_STATED%'),1,0);
-- Publication safety of the additive rows.
INSERT @r SELECT CONCAT('additive_known_at_',d.as_of),
 IIF((SELECT COUNT(*) FROM wds.charging_obligations_known_at(d.as_of) WHERE source_id=@g)=d.expected,1,0)
FROM (VALUES (CAST('2024-06-27' AS date),0),('2024-06-28',4),('2026-12-03',4)) d(as_of,expected);
INSERT @r SELECT 'additive_known_at_never_leaks_future_publication',
 IIF(NOT EXISTS (SELECT 1 FROM (VALUES (CAST('2024-06-27' AS date)),('2024-06-28'),('2024-07-18'),('2030-12-31')) d(x)
      CROSS APPLY wds.charging_obligations_known_at(d.x) k WHERE k.public_known_date > d.x),1,0);
INSERT @r SELECT 'v1_latest_view_unchanged_by_companion',
 IIF((SELECT COUNT(*) FROM wds.charging_obligations_known_at('2026-12-03') WHERE source_id=@v)
   = (SELECT COUNT(*) FROM (SELECT DISTINCT act_code,provision,obligation_type,scope_code,metric_code
                            FROM wds.charging_obligations WHERE source_id=@v) k),1,0);
INSERT @r SELECT 'foreign_keys_and_checks_trusted',
 IIF(NOT EXISTS (SELECT 1 FROM sys.foreign_keys WHERE is_disabled=1 OR is_not_trusted=1)
 AND NOT EXISTS (SELECT 1 FROM sys.check_constraints WHERE is_disabled=1 OR is_not_trusted=1),1,0);

SELECT check_name, IIF(ok=1,'PASS','FAIL') AS result FROM @r ORDER BY check_name;
SELECT provision, metric_code, comparator, target_value, target_unit, deadline_date
FROM wds.charging_obligations WHERE source_id=@g ORDER BY provision, metric_code;
IF EXISTS (SELECT 1 FROM @r WHERE ok=0) THROW 52000,'Gap-recovery check failed',1;
DECLARE @n int = (SELECT COUNT(*) FROM @r);
PRINT CONCAT('Gap-recovery checks passed: ',@n);
