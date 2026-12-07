-- S07 checks for EVENTS_AND_NEWS__EU_SANCTIONS. One row per check: name, PASS/FAIL. Any FAIL raises at the end.
SET NOCOUNT ON;
DECLARE @s varchar(64) = 'EVENTS_AND_NEWS__EU_SANCTIONS';
DECLARE @r TABLE (check_name varchar(80), result varchar(4));
INSERT @r SELECT 'row_counts_307_events_466_provisions_310_regimes',
 IIF((SELECT COUNT(*) FROM wds.policy_events WHERE source_id=@s)=307
 AND (SELECT COUNT(*) FROM wds.sanction_energy_provisions WHERE source_id=@s)=466
 AND (SELECT COUNT(*) FROM wds.sanction_act_regimes WHERE source_id=@s)=310,'PASS','FAIL');
INSERT @r SELECT 'event_code_unique_within_source',
 IIF(NOT EXISTS (SELECT 1 FROM wds.policy_events WHERE source_id=@s GROUP BY event_code HAVING COUNT(*)>1),'PASS','FAIL');
INSERT @r SELECT 'ck_policy_events_effective_holds',
 IIF(NOT EXISTS (SELECT 1 FROM wds.policy_events WHERE effective_date IS NOT NULL AND effective_evidence_sha256 IS NULL),'PASS','FAIL');
INSERT @r SELECT 'all_fk_and_check_constraints_trusted',
 IIF(NOT EXISTS (SELECT 1 FROM sys.foreign_keys WHERE is_disabled=1 OR is_not_trusted=1)
 AND NOT EXISTS (SELECT 1 FROM sys.check_constraints WHERE is_disabled=1 OR is_not_trusted=1),'PASS','FAIL');
INSERT @r SELECT 'constraints_present_070',  -- provisions: PK, 2 FK, 3 CHECK; regimes: PK, 1 FK, 2 CHECK; + filtered unique index
 IIF((SELECT COUNT(*) FROM sys.objects WHERE parent_object_id=OBJECT_ID('wds.sanction_energy_provisions') AND type IN ('PK','F','C'))=6
 AND (SELECT COUNT(*) FROM sys.objects WHERE parent_object_id=OBJECT_ID('wds.sanction_act_regimes') AND type IN ('PK','F','C'))=4
 AND EXISTS (SELECT 1 FROM sys.indexes WHERE name='UX_sanction_act_regimes_principal' AND is_unique=1 AND has_filter=1),'PASS','FAIL');
INSERT @r SELECT 'every_provision_and_regime_joins_its_event',
 IIF((SELECT COUNT(*) FROM wds.sanction_energy_provisions p JOIN wds.policy_events e
      ON e.source_id=p.source_id AND e.source_snapshot_sha256=p.source_snapshot_sha256 AND e.event_code=p.event_code WHERE p.source_id=@s)=466
 AND (SELECT COUNT(*) FROM wds.sanction_act_regimes g JOIN wds.policy_events e
      ON e.source_id=g.source_id AND e.source_snapshot_sha256=g.source_snapshot_sha256 AND e.event_code=g.event_code WHERE g.source_id=@s)=310,'PASS','FAIL');
INSERT @r SELECT 'one_principal_regime_per_event_equal_to_code_prefix',
 IIF((SELECT COUNT(*) FROM wds.policy_events e JOIN wds.sanction_act_regimes g
      ON g.source_id=e.source_id AND g.source_snapshot_sha256=e.source_snapshot_sha256 AND g.event_code=e.event_code AND g.is_principal=1
      WHERE e.source_id=@s AND e.event_code LIKE g.regime+':%')=307,'PASS','FAIL');
INSERT @r SELECT 'relation_regimes_are_the_three_eus008_acts',
 IIF((SELECT STRING_AGG(event_code+'>'+regime, ',') WITHIN GROUP (ORDER BY event_code) FROM wds.sanction_act_regimes WHERE source_id=@s AND is_principal=0)
     ='RU:32019R1163>IR,RU:32022R0595>IR,RU:32024R2465>IR','PASS','FAIL');
INSERT @r SELECT 'publication_basis_and_dates',  -- effective may precede publication (CFSP on adoption, EUS-009), so not tested
 IIF(NOT EXISTS (SELECT 1 FROM wds.policy_events WHERE source_id=@s AND (public_date_basis<>'OFFICIAL_JOURNAL'
      OR public_known_date IS NULL OR public_known_date<>gazette_publication_date OR gazette_publication_date<document_date)),'PASS','FAIL');
INSERT @r SELECT 'unexported_049_columns_null',
 IIF(NOT EXISTS (SELECT 1 FROM wds.policy_events WHERE source_id=@s AND (program_code IS NOT NULL OR announced_date IS NOT NULL
      OR site_publication_date IS NOT NULL OR mimit_list_date IS NOT NULL)),'PASS','FAIL');
INSERT @r SELECT 'every_evidence_hash_registered',
 IIF(NOT EXISTS (SELECT 1 FROM wds.policy_events e WHERE e.source_id=@s AND (
      NOT EXISTS (SELECT 1 FROM wds.source_snapshots x WHERE x.source_id=@s AND x.snapshot_sha256=e.date_evidence_sha256)
      OR (e.effective_evidence_sha256 IS NOT NULL AND NOT EXISTS (SELECT 1 FROM wds.source_snapshots x WHERE x.source_id=@s AND x.snapshot_sha256=e.effective_evidence_sha256)))),'PASS','FAIL');
INSERT @r SELECT 'structured_dates_31_application_62_transition',
 IIF((SELECT COUNT(application_date) FROM wds.sanction_energy_provisions WHERE source_id=@s)=31
 AND (SELECT COUNT(transition_end_date) FROM wds.sanction_energy_provisions WHERE source_id=@s)=62
 AND NOT EXISTS (SELECT 1 FROM wds.sanction_energy_provisions WHERE source_id=@s AND (
      (application_date IS NOT NULL AND CHARINDEX(application_date_phrase, quoted_text)=0)
      OR (transition_end_date IS NOT NULL AND CHARINDEX(transition_end_date_phrase, quoted_text)=0))),'PASS','FAIL');
INSERT @r SELECT 'eus010_excluded_key_absent',
 IIF(NOT EXISTS (SELECT 1 FROM wds.policy_events WHERE source_id=@s AND event_code LIKE '%:32023R2465R(02)')
 AND NOT EXISTS (SELECT 1 FROM wds.source_snapshots WHERE source_id=@s AND snapshot_sha256='774663b935112210d4c14c360deb6508b22a687e5fd3d65e17e91457782a2368'),'PASS','FAIL');
-- An act is identified by its CELEX (after the regime prefix); no other source may carry it in event_code or event_url.
INSERT @r SELECT 'no_celex_shared_with_another_source',
 IIF(NOT EXISTS (SELECT 1 FROM wds.policy_events a
      CROSS APPLY (SELECT SUBSTRING(a.event_code, CHARINDEX(':', a.event_code)+1, 64) AS celex) k
      JOIN wds.policy_events b ON b.source_id<>a.source_id
       AND (b.event_url LIKE '%'+REPLACE(REPLACE(k.celex,'(','[(]'),')','[)]')+'%' OR b.event_code LIKE '%'+REPLACE(REPLACE(k.celex,'(','[(]'),')','[)]')+'%')
      WHERE a.source_id=@s),'PASS','FAIL');
SELECT check_name, result FROM @r ORDER BY check_name;
IF EXISTS (SELECT 1 FROM @r WHERE result='FAIL') THROW 52000, 'S07 check failed', 1;
