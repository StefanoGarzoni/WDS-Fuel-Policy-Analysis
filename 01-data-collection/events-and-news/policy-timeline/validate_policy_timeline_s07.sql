-- S07 checks for EVENTS_AND_NEWS__POLICY_TIMELINE. One row per check: name, PASS/FAIL. Any FAIL raises at the end.
SET NOCOUNT ON;
DECLARE @s varchar(64) = 'EVENTS_AND_NEWS__POLICY_TIMELINE';
DECLARE @r TABLE (check_name varchar(80), result varchar(4));
INSERT @r SELECT 'row_counts_290_events_421_rates',
 IIF((SELECT COUNT(*) FROM wds.policy_events WHERE source_id=@s)=290
 AND (SELECT COUNT(*) FROM wds.fuel_excise_rates WHERE source_id=@s)=421,'PASS','FAIL');
INSERT @r SELECT 'policy_events_pk_unique',
 IIF(NOT EXISTS (SELECT 1 FROM wds.policy_events WHERE source_id=@s GROUP BY source_id,source_snapshot_sha256,event_code HAVING COUNT(*)>1),'PASS','FAIL');
INSERT @r SELECT 'event_code_unique_within_source',
 IIF(NOT EXISTS (SELECT 1 FROM wds.policy_events WHERE source_id=@s GROUP BY event_code HAVING COUNT(*)>1),'PASS','FAIL');
INSERT @r SELECT 'ck_policy_events_effective_holds',
 IIF(NOT EXISTS (SELECT 1 FROM wds.policy_events WHERE effective_date IS NOT NULL AND effective_evidence_sha256 IS NULL),'PASS','FAIL');
INSERT @r SELECT 'all_fk_and_check_constraints_trusted',
 IIF(NOT EXISTS (SELECT 1 FROM sys.foreign_keys WHERE is_disabled=1 OR is_not_trusted=1)
 AND NOT EXISTS (SELECT 1 FROM sys.check_constraints WHERE is_disabled=1 OR is_not_trusted=1),'PASS','FAIL');
INSERT @r SELECT 'fuel_excise_rates_constraints_present',
 IIF((SELECT COUNT(*) FROM sys.objects WHERE parent_object_id=OBJECT_ID('wds.fuel_excise_rates') AND type IN ('PK','F','C'))=5,'PASS','FAIL');
INSERT @r SELECT 'every_rate_joins_its_event',
 IIF((SELECT COUNT(*) FROM wds.fuel_excise_rates r JOIN wds.policy_events e
      ON e.source_id=r.source_id AND e.source_snapshot_sha256=r.source_snapshot_sha256 AND e.event_code=r.event_code
      WHERE r.source_id=@s)=421,'PASS','FAIL');
INSERT @r SELECT 'publication_basis_and_dates',
 IIF(NOT EXISTS (SELECT 1 FROM wds.policy_events WHERE source_id=@s AND (public_date_basis<>'OFFICIAL_JOURNAL'
      OR public_known_date<>gazette_publication_date OR gazette_publication_date<document_date OR effective_date<gazette_publication_date)),'PASS','FAIL');
INSERT @r SELECT 'unexported_049_columns_null',
 IIF(NOT EXISTS (SELECT 1 FROM wds.policy_events WHERE source_id=@s AND (program_code IS NOT NULL OR announced_date IS NOT NULL
      OR site_publication_date IS NOT NULL OR mimit_list_date IS NOT NULL)),'PASS','FAIL');
INSERT @r SELECT 'every_evidence_hash_registered',
 IIF(NOT EXISTS (SELECT 1 FROM wds.policy_events e WHERE e.source_id=@s AND (
      NOT EXISTS (SELECT 1 FROM wds.source_snapshots x WHERE x.source_id=@s AND x.snapshot_sha256=e.date_evidence_sha256)
      OR (e.effective_evidence_sha256 IS NOT NULL AND NOT EXISTS (SELECT 1 FROM wds.source_snapshots x WHERE x.source_id=@s AND x.snapshot_sha256=e.effective_evidence_sha256)))),'PASS','FAIL');
-- Only events whose event_url carries an act URN can be compared here; the 57 events of 16 ministerial decrees have
-- the portal URL only (PT-011) and were checked against Category 2 titles offline (README S07).
INSERT @r SELECT 'no_act_urn_shared_with_another_source',
 IIF(NOT EXISTS (SELECT 1 FROM wds.policy_events a
      CROSS APPLY (SELECT SUBSTRING(a.event_url, CHARINDEX('urn:nir:', a.event_url), 200) AS u) k
      JOIN wds.policy_events b ON b.source_id<>a.source_id AND (b.event_url LIKE '%'+k.u OR b.event_url LIKE '%'+k.u+'[^0-9]%')
      WHERE a.source_id=@s AND CHARINDEX('urn:nir:', a.event_url)>0),'PASS','FAIL');
INSERT @r SELECT 'events_without_act_urn_are_57',
 IIF((SELECT COUNT(*) FROM wds.policy_events WHERE source_id=@s AND CHARINDEX('urn:nir:', event_url)=0)=57,'PASS','FAIL');
SELECT check_name, result FROM @r ORDER BY check_name;
IF EXISTS (SELECT 1 FROM @r WHERE result='FAIL') THROW 52000, 'S07 check failed', 1;
