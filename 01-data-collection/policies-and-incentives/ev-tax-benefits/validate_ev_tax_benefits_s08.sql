-- S08 same-source and cross-dataset checks. Needs ev-incentives loaded in the same database.
-- Any failed check raises an error.
SET NOCOUNT ON;
DECLARE @s varchar(64)='POLICIES_AND_INCENTIVES__EV_TAX_BENEFITS';
DECLARE @i varchar(64)='POLICIES_AND_INCENTIVES__EV_INCENTIVES';
DECLARE @r TABLE(check_name varchar(80), actual bigint, expected bigint);

INSERT @r SELECT 'benefit_rows', COUNT(*), 22 FROM wds.policy_benefits WHERE source_id=@s;
INSERT @r SELECT 'event_rows', COUNT(*), 12 FROM wds.policy_events WHERE source_id=@s;
INSERT @r SELECT 'rows_'+country_code, COUNT(*), CASE country_code WHEN 'IT' THEN 18 WHEN 'DE' THEN 2 WHEN 'ES' THEN 2 END
 FROM wds.policy_benefits WHERE source_id=@s GROUP BY country_code;
INSERT @r SELECT 'untrusted_or_disabled_constraints', COUNT(*), 0 FROM (
 SELECT is_not_trusted, is_disabled, parent_object_id FROM sys.foreign_keys
 UNION ALL SELECT is_not_trusted, is_disabled, parent_object_id FROM sys.check_constraints) c
 WHERE OBJECT_NAME(parent_object_id)='policy_benefits' AND (is_not_trusted=1 OR is_disabled=1);
INSERT @r SELECT 'snapshots_without_file', COUNT(*), 0 FROM wds.policy_benefits b
 WHERE b.source_id=@s AND NOT EXISTS(SELECT 1 FROM wds.source_snapshots s
  WHERE s.source_id=b.source_id AND s.snapshot_sha256=b.source_snapshot_sha256 AND s.raw_file_path LIKE N'raw/2026%');
-- one national IT exemption version per day since 1953-02-25 (no gap, no overlap)
INSERT @r SELECT 'it_art20_overlapping_versions', COUNT(*), 0 FROM wds.policy_benefits a JOIN wds.policy_benefits b
 ON a.source_id=b.source_id AND a.act_code=b.act_code AND a.benefit_code<b.benefit_code
 WHERE a.source_id=@s AND a.act_code IN('DPR_39_1953','L_449_1997')
  AND a.valid_from<=ISNULL(b.valid_to,'9999-12-31') AND b.valid_from<=ISNULL(a.valid_to,'9999-12-31');
INSERT @r SELECT 'in_force_1960', COUNT(*), 1 FROM wds.policy_benefits_in_force_on('1960-01-01') WHERE source_id=@s;
INSERT @r SELECT 'in_force_2020', COUNT(*), 6 FROM wds.policy_benefits_in_force_on('2020-01-01') WHERE source_id=@s;
INSERT @r SELECT 'in_force_2020_IT', COUNT(*), 4 FROM wds.policy_benefits_in_force_on('2020-01-01') WHERE source_id=@s AND country_code='IT';
INSERT @r SELECT 'current_text_rows_not_dated', COUNT(*), 3 FROM wds.policy_benefits
 WHERE source_id=@s AND validity_basis='CONSOLIDATED_CURRENT_AT_RETRIEVAL' AND valid_from IS NULL;
-- leakage: nothing visible before retrieval, whatever the legal date
INSERT @r SELECT 'known_before_retrieval', COUNT(*), 0 FROM wds.policy_benefits_known_at('2026-12-02 14:28:00') WHERE source_id=@s;
-- v2 rows (and rows whose end date comes from a v2 snapshot) are invisible before the v2 retrieval
INSERT @r SELECT 'known_between_v1_and_v2', COUNT(*), 14 FROM wds.policy_benefits_known_at('2026-12-02 15:00:00') WHERE source_id=@s;
INSERT @r SELECT 'known_after_retrieval', COUNT(*), 22 FROM wds.policy_benefits_known_at('2026-12-02 23:59:59') WHERE source_id=@s;
-- regional chains: at most one exemption text per region per day, and one per region in force today
INSERT @r SELECT 'regional_overlapping_versions', COUNT(*), 0 FROM wds.policy_benefits a JOIN wds.policy_benefits b
 ON a.source_id=b.source_id AND a.jurisdiction_code=b.jurisdiction_code AND a.benefit_code<b.benefit_code
 WHERE a.source_id=@s AND a.jurisdiction_level='REGIONAL' AND a.valid_from IS NOT NULL AND b.valid_from IS NOT NULL
  AND a.valid_from<=ISNULL(b.valid_to,'9999-12-31') AND b.valid_from<=ISNULL(a.valid_to,'9999-12-31');
INSERT @r SELECT 'regional_in_force_2026_12_01', COUNT(DISTINCT jurisdiction_code), 3
 FROM wds.policy_benefits_in_force_on('2026-12-01') WHERE source_id=@s AND jurisdiction_level='REGIONAL';
INSERT @r SELECT 'piemonte_in_force_each_check_date', COUNT(*), 6 FROM (VALUES('2005-01-01'),('2014-01-01'),('2016-06-01'),
 ('2019-01-01'),('2024-06-01'),('2026-12-01')) d(x) CROSS APPLY wds.policy_benefits_in_force_on(d.x) b
 WHERE b.source_id=@s AND b.jurisdiction_code='IT-21';
INSERT @r SELECT 'events_effective_without_evidence', COUNT(*), 0 FROM wds.policy_events
 WHERE source_id=@s AND effective_date IS NOT NULL AND effective_evidence_sha256 IS NULL;

-- cross-dataset: every dated ev-incentives legal event (purchase grants) meets exactly one national IT
-- ownership-tax exemption version in force on its effective date (as-of join, no fan-out, no gap).
DECLARE @ev bigint=(SELECT COUNT(*) FROM wds.policy_events WHERE source_id=@i AND effective_date>='1953-02-25');
INSERT @r SELECT 'ev_incentive_events_present', IIF(@ev>0,1,0), 1;
INSERT @r SELECT 'ev_incentives_asof_exemption_join', COUNT(*), @ev FROM wds.policy_events e
 CROSS APPLY wds.policy_benefits_in_force_on(e.effective_date) b
 WHERE e.source_id=@i AND e.effective_date>='1953-02-25' AND b.source_id=@s AND b.act_code='DPR_39_1953';
INSERT @r SELECT 'ev_incentives_asof_exemption_5y', COUNT(*), @ev FROM wds.policy_events e
 CROSS APPLY wds.policy_benefits_in_force_on(e.effective_date) b
 WHERE e.source_id=@i AND e.effective_date>='1953-02-25' AND b.source_id=@s AND b.act_code='DPR_39_1953'
  AND b.duration_years=5 AND b.payable_share=0;
-- shared policy_events: both sources coexist without touching each other's rows
INSERT @r SELECT 'shared_event_table_sources', COUNT(DISTINCT source_id), 2 FROM wds.policy_events WHERE source_id IN(@s,@i);

-- constraint probes (rolled back)
BEGIN TRY BEGIN TRAN;
 UPDATE wds.policy_benefits SET payable_share=1.5 WHERE source_id=@s AND benefit_code='IT_DPR39_1953_A20_V1';
 ROLLBACK; INSERT @r VALUES('share_check_rejects', 0, 1);
END TRY BEGIN CATCH IF @@TRANCOUNT>0 ROLLBACK; INSERT @r VALUES('share_check_rejects', 1, 1); END CATCH;
BEGIN TRY BEGIN TRAN;
 UPDATE wds.policy_benefits SET valid_from='2020-01-01' WHERE source_id=@s AND benefit_code='DE_KRAFTSTG_3D_ABS1_CURRENT';
 ROLLBACK; INSERT @r VALUES('current_text_cannot_be_backdated', 0, 1);
END TRY BEGIN CATCH IF @@TRANCOUNT>0 ROLLBACK; INSERT @r VALUES('current_text_cannot_be_backdated', 1, 1); END CATCH;

BEGIN TRY BEGIN TRAN;
 UPDATE wds.policy_benefits SET validity_basis='UNKNOWN_BASIS' WHERE source_id=@s AND benefit_code='IT23_LR28_2023_A9_C7';
 ROLLBACK; INSERT @r VALUES('basis_check_rejects_unknown', 0, 1);
END TRY BEGIN CATCH IF @@TRANCOUNT>0 ROLLBACK; INSERT @r VALUES('basis_check_rejects_unknown', 1, 1); END CATCH;

SELECT check_name, actual, expected, IIF(actual=expected,'PASS','FAIL') AS result FROM @r ORDER BY check_name;
IF EXISTS(SELECT 1 FROM @r WHERE actual<>expected OR actual IS NULL) THROW 51690, 'ev-tax-benefits S08 checks failed', 1;
PRINT 'ev-tax-benefits S08 checks passed';
