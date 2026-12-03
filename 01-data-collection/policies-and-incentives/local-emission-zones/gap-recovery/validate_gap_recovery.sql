-- Post-S09 P06 checks for the gap-recovery companion source. Needs v1, ev-incentives and ecobonus-bookings loaded.
-- Any failed check raises an error. Constraint probes run inside caught statements and change nothing.
SET NOCOUNT ON;
DECLARE @g varchar(64)='POLICIES_AND_INCENTIVES__LOCAL_EMISSION_ZONES_GAP_RECOVERY';
DECLARE @s varchar(64)='POLICIES_AND_INCENTIVES__LOCAL_EMISSION_ZONES';
DECLARE @b varchar(64)='POLICIES_AND_INCENTIVES__ECOBONUS_BOOKINGS';
DECLARE @r TABLE(check_name varchar(80), actual bigint, expected bigint);

INSERT @r SELECT 'gr_rule_rows', COUNT(*), 19 FROM wds.access_restrictions WHERE source_id=@g;
INSERT @r SELECT 'gr_annex_rules', COUNT(*), 16 FROM wds.access_restrictions WHERE source_id=@g AND record_type='ANNEX_RULE';
INSERT @r SELECT 'gr_scheduled_rules', COUNT(*), 3 FROM wds.access_restrictions WHERE source_id=@g AND record_type='ANNEX_SCHEDULED_RULE';
INSERT @r SELECT 'gr_condition_rows', COUNT(*), 6 FROM wds.access_restriction_conditions WHERE source_id=@g;
INSERT @r SELECT 'gr_zone_rows', COUNT(*), 0 FROM wds.access_restriction_zone_municipalities WHERE source_id=@g;
INSERT @r SELECT 'gr_snapshots', COUNT(*), 2 FROM wds.source_snapshots WHERE source_id=@g;
INSERT @r SELECT 'gr_supporting_is_official_act', COUNT(*), 19 FROM wds.access_restrictions a
 JOIN wds.source_snapshots s ON s.source_id=a.source_id AND s.snapshot_sha256=a.supporting_snapshot_sha256
 WHERE a.source_id=@g AND s.raw_file_path=N'raw/20261201T170940Z/35_2_DGR_4843_del_28-07-2025.pdf';
INSERT @r SELECT 'v1_rule_rows_unchanged', COUNT(*), 67 FROM wds.access_restrictions WHERE source_id=@s;
INSERT @r SELECT 'v1_condition_rows_unchanged', COUNT(*), 23 FROM wds.access_restriction_conditions WHERE source_id=@s;
INSERT @r SELECT 'v1_zone_rows_unchanged', COUNT(*), 560 FROM wds.access_restriction_zone_municipalities WHERE source_id=@s;
INSERT @r SELECT 'untrusted_or_disabled_constraints', COUNT(*), 0 FROM (
 SELECT is_not_trusted, is_disabled, parent_object_id FROM sys.foreign_keys
 UNION ALL SELECT is_not_trusted, is_disabled, parent_object_id FROM sys.check_constraints) c
 WHERE OBJECT_NAME(parent_object_id) LIKE 'access[_]restriction%' AND (is_not_trusted=1 OR is_disabled=1);
INSERT @r SELECT 'gr_null_start_only_for_burl_rows', COUNT(*), 16 FROM wds.access_restrictions
 WHERE source_id=@g AND effective_date IS NULL AND effective_basis='BURL_PUBLICATION_DATE_NOT_ACQUIRED';
INSERT @r SELECT 'gr_announced_dates_stored', COUNT(announced_date), 0 FROM wds.access_restrictions WHERE source_id=@g;

-- Cross-source: the 4843 annex calendar equals the v1 rows restated from the 6846 recitals.
INSERT @r SELECT 'euro5_calendar_matches_v1_restated', COUNT(*), 3 FROM wds.v_access_restriction_euro5_schedule g
 JOIN wds.v_access_restriction_euro5_schedule v ON v.source_id=@s AND v.record_type='SCHEDULE_RESTATED_BY_LATER_ACT'
  AND v.vehicle_category=g.vehicle_category AND v.planned_start_date=g.planned_start_date AND v.area_code=g.area_code
 WHERE g.source_id=@g;
-- The 16 base regimes equal those of DGR 2634 and DGR 6846 (both directions).
DECLARE @diff int=(SELECT COUNT(*) FROM (
 (SELECT vehicle_category,fuel,euro_class,area_code,days_code,all_day,time_from,time_to,season_from_mmdd,season_to_mmdd
  FROM wds.access_restrictions WHERE source_id=@g AND record_type='ANNEX_RULE'
  EXCEPT SELECT vehicle_category,fuel,euro_class,area_code,days_code,all_day,time_from,time_to,season_from_mmdd,season_to_mmdd
  FROM wds.access_restrictions WHERE source_id=@s AND act_code='DGR_2634_2024' AND record_type='ANNEX_RULE')
 UNION ALL
 (SELECT vehicle_category,fuel,euro_class,area_code,days_code,all_day,time_from,time_to,season_from_mmdd,season_to_mmdd
  FROM wds.access_restrictions WHERE source_id=@s AND act_code='DGR_6846_2026' AND record_type='ANNEX_RULE'
  EXCEPT SELECT vehicle_category,fuel,euro_class,area_code,days_code,all_day,time_from,time_to,season_from_mmdd,season_to_mmdd
  FROM wds.access_restrictions WHERE source_id=@g AND record_type='ANNEX_RULE')) d);
INSERT @r SELECT 'base_regime_equal_to_2634_and_6846', @diff, 0;
-- Unchanged condition texts: MoVe-In, derogation, suspension, enforcement equal in 2634, 4843 and 6846.
INSERT @r SELECT 'conditions_equal_across_acts', COUNT(*), 8 FROM wds.access_restriction_conditions g
 JOIN wds.access_restriction_conditions v ON v.source_id=@s AND v.condition_type=g.condition_type
  AND v.act_code IN('DGR_2634_2024','DGR_6846_2026') AND v.text_original=g.text_original
 WHERE g.source_id=@g AND g.condition_type IN('ALTERNATIVE_MOVE_IN','DEROGATION','SUSPENSION','ENFORCEMENT');

-- Leakage: rows are visible only from their own retrieval time.
INSERT @r SELECT 'gr_known_before_retrieval', COUNT(*), 0 FROM wds.access_restrictions_known_at('2026-12-03 16:15:07') WHERE source_id=@g;
INSERT @r SELECT 'gr_known_after_retrieval', COUNT(*), 19 FROM wds.access_restrictions_known_at('2026-12-03 16:15:08') WHERE source_id=@g;

-- Cross-dataset: with both sources present, reduce rules to one row per region before joining bookings.
DECLARE @lomb bigint=(SELECT COUNT(*) FROM wds.incentive_utilization WHERE source_id=@b AND geography_name=N'Lombardia');
INSERT @r SELECT 'ecobonus_lombardy_rows_present', IIF(@lomb>0,1,0), 1;
INSERT @r SELECT 'region_join_no_fanout_both_sources', COUNT(*), @lomb FROM wds.incentive_utilization u
 JOIN (SELECT jurisdiction_code FROM wds.access_restrictions WHERE source_id IN(@s,@g) GROUP BY jurisdiction_code) j
  ON j.jurisdiction_code='IT-25'
 WHERE u.source_id=@b AND u.geography_name=N'Lombardia';

-- Constraint probes.
DECLARE @rejected int=0;
BEGIN TRY UPDATE wds.access_restrictions SET effective_date=NULL WHERE source_id=@g AND restriction_id='G017';
END TRY BEGIN CATCH IF ERROR_NUMBER()=547 SET @rejected+=1; END CATCH;
BEGIN TRY UPDATE wds.access_restrictions SET supporting_snapshot_sha256=REPLICATE('0',64) WHERE source_id=@g AND restriction_id='G001';
END TRY BEGIN CATCH IF ERROR_NUMBER()=547 SET @rejected+=1; END CATCH;
INSERT @r SELECT 'bad_updates_rejected', @rejected, 2;

-- Additive certificate filter.
INSERT @r SELECT 'certified_additive_rules', COUNT(*), 3 FROM wds.access_restrictions
 WHERE source_id=@g AND record_type='ANNEX_SCHEDULED_RULE' AND effective_date IS NOT NULL;

SELECT check_name, actual, expected, IIF(actual=expected,'PASS','FAIL') AS result FROM @r;
DECLARE @failed int=(SELECT COUNT(*) FROM @r WHERE actual IS NULL OR expected IS NULL OR actual<>expected);
DECLARE @total int=(SELECT COUNT(*) FROM @r);
PRINT CONCAT('checks=',@total,' failed=',@failed);
IF @failed>0 THROW 51430, 'local-emission-zones gap recovery checks failed', 1;
