-- S08 same-source and cross-dataset checks. Needs ev-incentives and ecobonus-bookings loaded.
-- Any failed check raises an error. Constraint probes run inside rolled-back statements.
SET NOCOUNT ON;
DECLARE @s varchar(64)='POLICIES_AND_INCENTIVES__LOCAL_EMISSION_ZONES';
DECLARE @b varchar(64)='POLICIES_AND_INCENTIVES__ECOBONUS_BOOKINGS';
DECLARE @r TABLE(check_name varchar(80), actual bigint, expected bigint);

INSERT @r SELECT 'rule_rows', COUNT(*), 67 FROM wds.access_restrictions WHERE source_id=@s;
INSERT @r SELECT 'condition_rows', COUNT(*), 23 FROM wds.access_restriction_conditions WHERE source_id=@s;
INSERT @r SELECT 'zone_rows', COUNT(*), 560 FROM wds.access_restriction_zone_municipalities WHERE source_id=@s;
INSERT @r SELECT 'rules_'+act_code, COUNT(*), CASE act_code WHEN 'DGR_3606_2020' THEN 12 WHEN 'DGR_1008_2023' THEN 16
 WHEN 'DGR_2634_2024' THEN 19 WHEN 'DGR_4843_2025' THEN 3 WHEN 'DGR_6846_2026' THEN 17 END
 FROM wds.access_restrictions WHERE source_id=@s GROUP BY act_code;
INSERT @r SELECT 'untrusted_or_disabled_constraints', COUNT(*), 0 FROM (
 SELECT is_not_trusted, is_disabled, parent_object_id FROM sys.foreign_keys
 UNION ALL SELECT is_not_trusted, is_disabled, parent_object_id FROM sys.check_constraints) c
 WHERE OBJECT_NAME(parent_object_id) LIKE 'access[_]restriction%' AND (is_not_trusted=1 OR is_disabled=1);
INSERT @r SELECT 'announced_dates_stored', COUNT(announced_date), 0 FROM wds.access_restrictions WHERE source_id=@s;
INSERT @r SELECT 'rules_with_unknown_effective_date', COUNT(*), 16 FROM wds.access_restrictions
 WHERE source_id=@s AND effective_date IS NULL;
INSERT @r SELECT 'replacement_enacted_before_replaced_act', COUNT(*), 0 FROM wds.access_restrictions n
 WHERE n.source_id=@s AND EXISTS(SELECT 1 FROM wds.access_restrictions x WHERE x.source_id=@s
  AND x.act_code=n.replaced_by_act AND x.enacted_date<n.enacted_date);
INSERT @r SELECT 'euro5_schedule_rows', COUNT(*), 7 FROM wds.v_access_restriction_euro5_schedule WHERE source_id=@s;
INSERT @r SELECT 'municipality_in_both_zones', COUNT(*), 0 FROM (
 SELECT province_code, municipality_name_original FROM wds.access_restriction_zone_municipalities WHERE source_id=@s
 GROUP BY province_code, municipality_name_original HAVING COUNT(DISTINCT zone_code)>1) x;
-- leakage: nothing is visible before retrieval, whatever the enacted date
INSERT @r SELECT 'known_before_first_retrieval', COUNT(*), 0 FROM wds.access_restrictions_known_at('2026-12-01 17:00:00') WHERE source_id=@s;
INSERT @r SELECT 'known_after_retrieval', COUNT(*), 67 FROM wds.access_restrictions_known_at('2026-12-01 23:59:59') WHERE source_id=@s;
INSERT @r SELECT 'old_act_not_backdated_to_enactment', COUNT(*), 0 FROM wds.access_restrictions_known_at('2021-12-31') WHERE source_id=@s;

-- cross-dataset: ecobonus Lombardy booking counts (one dashboard snapshot) against regional rules (act versions).
-- Grains are incompatible: reduce rules to one row per region before joining. The name mapping is explicit here.
DECLARE @lomb bigint=(SELECT COUNT(*) FROM wds.incentive_utilization WHERE source_id=@b AND geography_name=N'Lombardia');
INSERT @r SELECT 'ecobonus_lombardy_rows_present', IIF(@lomb>0,1,0), 1;
INSERT @r SELECT 'region_join_no_fanout', COUNT(*), @lomb FROM wds.incentive_utilization u
 JOIN (SELECT jurisdiction_code FROM wds.access_restrictions WHERE source_id=@s GROUP BY jurisdiction_code) j
  ON j.jurisdiction_code='IT-25'
 WHERE u.source_id=@b AND u.geography_name=N'Lombardia';
INSERT @r SELECT 'naive_join_fans_out_by_67', COUNT(*), @lomb*67 FROM wds.incentive_utilization u
 JOIN wds.access_restrictions a ON a.source_id=@s AND a.jurisdiction_code='IT-25'
 WHERE u.source_id=@b AND u.geography_name=N'Lombardia';
INSERT @r SELECT 'no_rules_leak_into_earlier_booking_snapshot', COUNT(*), 0 FROM wds.incentive_utilization u
 CROSS APPLY wds.access_restrictions_known_at(u.retrieved_at_utc) a
 WHERE u.source_id=@b AND u.geography_name=N'Lombardia' AND a.source_id=@s;

-- constraints must reject bad rows (a probe that succeeds would corrupt the counts and be reported here)
DECLARE @rejected int=0;
BEGIN TRY UPDATE wds.access_restrictions SET effective_date=NULL WHERE source_id=@s AND restriction_id='R001';
END TRY BEGIN CATCH IF ERROR_NUMBER()=547 SET @rejected+=1; END CATCH;
BEGIN TRY UPDATE wds.access_restrictions SET time_from='07:30' WHERE source_id=@s AND restriction_id='R008';
END TRY BEGIN CATCH IF ERROR_NUMBER()=547 SET @rejected+=1; END CATCH;
BEGIN TRY UPDATE wds.access_restriction_conditions SET condition_type='OTHER' WHERE source_id=@s;
END TRY BEGIN CATCH IF ERROR_NUMBER()=547 SET @rejected+=1; END CATCH;
BEGIN TRY UPDATE wds.access_restriction_zone_municipalities SET source_snapshot_sha256=REPLICATE('0',64) WHERE source_id=@s;
END TRY BEGIN CATCH IF ERROR_NUMBER()=547 SET @rejected+=1; END CATCH;
INSERT @r SELECT 'bad_updates_rejected', @rejected, 4;

-- S09: the filters printed in CERTIFICATION.md select the certified rows.
INSERT @r SELECT 'certified_rules', COUNT(*), 48 FROM wds.access_restrictions WHERE source_id=@s
 AND NOT (act_code='DGR_6846_2026' AND record_type<>'POSTPONEMENT')
  AND record_type<>'SCHEDULE_RESTATED_BY_LATER_ACT';
INSERT @r SELECT 'certified_conditions', COUNT(*), 17 FROM wds.access_restriction_conditions
 WHERE source_id=@s AND act_code<>'DGR_6846_2026';
INSERT @r SELECT 'certified_rules_without_effective_date', COUNT(*), 0 FROM wds.access_restrictions WHERE source_id=@s
 AND NOT (act_code='DGR_6846_2026' AND record_type<>'POSTPONEMENT')
  AND record_type<>'SCHEDULE_RESTATED_BY_LATER_ACT' AND effective_date IS NULL;

SELECT check_name, actual, expected, IIF(actual=expected,'PASS','FAIL') AS result FROM @r;
DECLARE @failed int=(SELECT COUNT(*) FROM @r WHERE actual IS NULL OR expected IS NULL OR actual<>expected);
DECLARE @total int=(SELECT COUNT(*) FROM @r);
PRINT CONCAT('checks=',@total,' failed=',@failed);
IF @failed>0 THROW 51410, 'local-emission-zones S08 failed', 1;
