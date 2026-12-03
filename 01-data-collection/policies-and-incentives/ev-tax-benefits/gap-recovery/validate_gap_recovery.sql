-- P06 checks for the ev-tax-benefits gap recovery. Needs the v2 rows, the additive rows and ev-incentives loaded.
-- Any failed check raises an error.
SET NOCOUNT ON;
DECLARE @g varchar(64)='POLICIES_AND_INCENTIVES__EV_TAX_BENEFITS_GAP_RECOVERY';
DECLARE @s varchar(64)='POLICIES_AND_INCENTIVES__EV_TAX_BENEFITS';
DECLARE @r TABLE(check_name varchar(80), actual bigint, expected bigint);

INSERT @r SELECT 'gr_benefit_rows', COUNT(*), 2 FROM wds.policy_benefits WHERE source_id=@g;
INSERT @r SELECT 'gr_event_rows', COUNT(*), 2 FROM wds.policy_events WHERE source_id=@g;
INSERT @r SELECT 'gr_snapshots', COUNT(*), 4 FROM wds.source_snapshots WHERE source_id=@g AND raw_file_path LIKE N'gap-recovery/raw/20261203T161641Z/%';
INSERT @r SELECT 'gr_rows_without_registered_snapshot', COUNT(*), 0 FROM wds.policy_benefits b WHERE b.source_id=@g
 AND NOT EXISTS(SELECT 1 FROM wds.source_snapshots s WHERE s.source_id=b.source_id AND s.snapshot_sha256=b.source_snapshot_sha256);
INSERT @r SELECT 'gr_data_source_registered', COUNT(*), 1 FROM wds.data_sources WHERE source_id=@g AND dataset_slug='ev-tax-benefits-gap-recovery';
-- v2 scope untouched by the additive load
INSERT @r SELECT 'v2_benefit_rows', COUNT(*), 22 FROM wds.policy_benefits WHERE source_id=@s;
INSERT @r SELECT 'v2_event_rows', COUNT(*), 12 FROM wds.policy_events WHERE source_id=@s;
INSERT @r SELECT 'v2_events_still_without_public_date', COUNT(*), 4 FROM wds.policy_events WHERE source_id=@s AND public_known_date IS NULL;
-- Campania chain: contiguous, one text per day, nothing before entry into force
INSERT @r SELECT 'it72_overlaps', COUNT(*), 0 FROM wds.policy_benefits a JOIN wds.policy_benefits b
 ON a.jurisdiction_code=b.jurisdiction_code AND a.benefit_code<b.benefit_code
 WHERE a.jurisdiction_code='IT-72' AND a.valid_from<=ISNULL(b.valid_to,'9999-12-31') AND b.valid_from<=ISNULL(a.valid_to,'9999-12-31');
INSERT @r SELECT 'it72_in_force_2020_08_17', COUNT(*), 0 FROM wds.policy_benefits_in_force_on('2020-08-17') WHERE jurisdiction_code='IT-72';
INSERT @r SELECT 'it72_7y_on_2023_12_31', COUNT(*), 1 FROM wds.policy_benefits_in_force_on('2023-12-31') WHERE jurisdiction_code='IT-72' AND duration_years=7;
INSERT @r SELECT 'it72_8y_on_2024_01_01', COUNT(*), 1 FROM wds.policy_benefits_in_force_on('2024-01-01') WHERE jurisdiction_code='IT-72' AND duration_years=8;
INSERT @r SELECT 'it72_events_match_rows', COUNT(*), 2 FROM wds.policy_events e JOIN wds.policy_benefits b
 ON b.source_id=e.source_id AND b.valid_from=e.effective_date WHERE e.source_id=@g AND b.jurisdiction_code='IT-72';
INSERT @r SELECT 'gr_effective_without_evidence', COUNT(*), 0 FROM wds.policy_events WHERE source_id=@g AND effective_date IS NOT NULL AND effective_evidence_sha256 IS NULL;
-- cross-source: regional exemption texts in force today across v2 and gap recovery, at most one per region
INSERT @r SELECT 'regions_in_force_2026_12_01_both_sources', COUNT(DISTINCT jurisdiction_code), 4
 FROM wds.policy_benefits_in_force_on('2026-12-01') WHERE source_id IN(@s,@g) AND jurisdiction_level='REGIONAL';
INSERT @r SELECT 'regional_overlaps_both_sources', COUNT(*), 0 FROM wds.policy_benefits a JOIN wds.policy_benefits b
 ON a.jurisdiction_code=b.jurisdiction_code AND (a.source_id<b.source_id OR (a.source_id=b.source_id AND a.benefit_code<b.benefit_code))
 WHERE a.source_id IN(@s,@g) AND b.source_id IN(@s,@g) AND a.jurisdiction_level='REGIONAL'
  AND a.valid_from IS NOT NULL AND b.valid_from IS NOT NULL
  AND a.valid_from<=ISNULL(b.valid_to,'9999-12-31') AND b.valid_from<=ISNULL(a.valid_to,'9999-12-31');
-- a Campania day also has the national exemption row (regional rule is additional, never imputed)
INSERT @r SELECT 'national_and_campania_on_2025_01_01', COUNT(DISTINCT source_id), 2
 FROM wds.policy_benefits_in_force_on('2025-01-01') WHERE (source_id=@s AND act_code='DPR_39_1953') OR (source_id=@g);
-- information time: nothing of the gap recovery visible before its retrieval
INSERT @r SELECT 'gr_known_before_retrieval', COUNT(*), 0 FROM wds.policy_benefits_known_at('2026-12-03 16:16:00') WHERE source_id=@g;
INSERT @r SELECT 'gr_known_after_retrieval', COUNT(*), 2 FROM wds.policy_benefits_known_at('2026-12-03 23:59:59') WHERE source_id=@g;
INSERT @r SELECT 'v2_known_at_v2_cutoff_unchanged', COUNT(*), 22 FROM wds.policy_benefits_known_at('2026-12-02 23:59:59') WHERE source_id IN(@s,@g);
-- constraints remain trusted after both loads
INSERT @r SELECT 'untrusted_or_disabled_constraints', COUNT(*), 0 FROM (
 SELECT is_not_trusted, is_disabled, parent_object_id FROM sys.foreign_keys
 UNION ALL SELECT is_not_trusted, is_disabled, parent_object_id FROM sys.check_constraints) c
 WHERE OBJECT_NAME(parent_object_id) IN('policy_benefits','policy_events') AND (is_not_trusted=1 OR is_disabled=1);
-- constraint probe (rolled back): an interval ending before it starts is rejected
BEGIN TRY BEGIN TRAN;
 UPDATE wds.policy_benefits SET valid_to='2019-01-01' WHERE source_id=@g AND benefit_code='IT72_LR36_2020_A5_C1';
 ROLLBACK; INSERT @r VALUES('interval_check_rejects', 0, 1);
END TRY BEGIN CATCH IF @@TRANCOUNT>0 ROLLBACK; INSERT @r VALUES('interval_check_rejects', 1, 1); END CATCH;

SELECT check_name, actual, expected, IIF(actual=expected,'PASS','FAIL') AS result FROM @r ORDER BY check_name;
IF EXISTS(SELECT 1 FROM @r WHERE actual<>expected OR actual IS NULL) THROW 51691, 'ev-tax-benefits gap-recovery checks failed', 1;
PRINT 'ev-tax-benefits gap-recovery checks passed';
