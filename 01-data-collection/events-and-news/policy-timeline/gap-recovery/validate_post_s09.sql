-- P06 checks for the policy-timeline post-S09 rows (companion source EVENTS_AND_NEWS__POLICY_TIMELINE_GAP_RECOVERY),
-- after the v1 loader and load_post_s09_sqlserver.sql. One row per check: name, PASS/FAIL; any FAIL raises at the end.
-- Diagnostic result sets (overlap lists) follow the checks; they are evidence, not pass/fail.
SET NOCOUNT ON;
DECLARE @g varchar(64) = 'EVENTS_AND_NEWS__POLICY_TIMELINE_GAP_RECOVERY', @s varchar(64) = 'EVENTS_AND_NEWS__POLICY_TIMELINE';
DECLARE @r TABLE (check_name varchar(80), result varchar(4));
DECLARE @d TABLE (d date PRIMARY KEY);
INSERT @d SELECT DISTINCT public_known_date FROM wds.policy_events WHERE source_id=@g;

INSERT @r SELECT 'gr_counts_94_events_144_rates_144_snapshots_1_source',
 IIF((SELECT COUNT(*) FROM wds.policy_events WHERE source_id=@g)=94
 AND (SELECT COUNT(*) FROM wds.fuel_excise_rates WHERE source_id=@g)=144
 AND (SELECT COUNT(*) FROM wds.source_snapshots WHERE source_id=@g)=144
 AND (SELECT COUNT(*) FROM wds.data_sources WHERE source_id=@g AND dataset_slug='policy-timeline-gap-recovery')=1,'PASS','FAIL');
INSERT @r SELECT 'v1_counts_unchanged_290_events_421_rates',
 IIF((SELECT COUNT(*) FROM wds.policy_events WHERE source_id=@s)=290
 AND (SELECT COUNT(*) FROM wds.fuel_excise_rates WHERE source_id=@s)=421,'PASS','FAIL');
INSERT @r SELECT 'gr_event_code_unique_and_disjoint_from_v1',
 IIF(NOT EXISTS (SELECT 1 FROM wds.policy_events WHERE source_id=@g GROUP BY event_code HAVING COUNT(*)>1)
 AND NOT EXISTS (SELECT 1 FROM wds.policy_events a JOIN wds.policy_events b ON b.event_code=a.event_code AND b.source_id=@s WHERE a.source_id=@g),'PASS','FAIL');
-- Code lineage: 88 original versions (':v1') of v1 events; 6 later segments (':p<k>' and their ':v1') with no v1 event.
INSERT @r SELECT 'gr_code_lineage_88_original_versions_6_segments',
 IIF((SELECT COUNT(*) FROM wds.policy_events a WHERE a.source_id=@g AND a.event_code LIKE '%:v1' AND a.event_code NOT LIKE '%:p[0-9]%'
      AND EXISTS (SELECT 1 FROM wds.policy_events b WHERE b.source_id=@s AND b.event_code=LEFT(a.event_code, LEN(a.event_code)-3)))=88
 AND (SELECT COUNT(*) FROM wds.policy_events a WHERE a.source_id=@g AND a.event_code LIKE '%:p[0-9]%'
      AND NOT EXISTS (SELECT 1 FROM wds.policy_events b WHERE b.source_id=@s
       AND b.event_code=LEFT(a.event_code, CHARINDEX(':p', a.event_code)-1)+SUBSTRING(a.event_code, CHARINDEX(':p', a.event_code)+3, 10)))=6,'PASS','FAIL');
INSERT @r SELECT 'every_gr_rate_joins_its_gr_event',
 IIF((SELECT COUNT(*) FROM wds.fuel_excise_rates r JOIN wds.policy_events e ON e.source_id=r.source_id
      AND e.source_snapshot_sha256=r.source_snapshot_sha256 AND e.event_code=r.event_code WHERE r.source_id=@g)=144,'PASS','FAIL');
INSERT @r SELECT 'gr_publication_basis_and_dates',
 IIF(NOT EXISTS (SELECT 1 FROM wds.policy_events WHERE source_id=@g AND (public_date_basis<>'OFFICIAL_JOURNAL'
      OR public_known_date<>gazette_publication_date OR gazette_publication_date<document_date OR effective_date<gazette_publication_date))
 AND (SELECT COUNT(effective_date) FROM wds.policy_events WHERE source_id=@g)=47,'PASS','FAIL');
INSERT @r SELECT 'gr_unexported_049_columns_null',
 IIF(NOT EXISTS (SELECT 1 FROM wds.policy_events WHERE source_id=@g AND (program_code IS NOT NULL OR announced_date IS NOT NULL
      OR site_publication_date IS NOT NULL OR mimit_list_date IS NOT NULL)),'PASS','FAIL');
INSERT @r SELECT 'gr_every_evidence_hash_registered_for_gr_source',
 IIF(NOT EXISTS (SELECT 1 FROM wds.policy_events e WHERE e.source_id=@g AND (
      NOT EXISTS (SELECT 1 FROM wds.source_snapshots x WHERE x.source_id=@g AND x.snapshot_sha256=e.date_evidence_sha256)
      OR (e.effective_evidence_sha256 IS NOT NULL AND NOT EXISTS (SELECT 1 FROM wds.source_snapshots x WHERE x.source_id=@g AND x.snapshot_sha256=e.effective_evidence_sha256)))),'PASS','FAIL');
INSERT @r SELECT 'gr_snapshot_paths_in_repository_raw_folders',
 IIF(NOT EXISTS (SELECT 1 FROM wds.source_snapshots WHERE source_id=@g AND raw_file_path NOT LIKE '01-data-collection/events-and-news/policy-timeline/gap-recovery/raw/%'
      AND raw_file_path NOT LIKE '01-data-collection/events-and-news/policy-timeline/raw/%'),'PASS','FAIL');
-- Category 2 overlap (README rule, PT-015): only the 2 article-level events of L. 190/2014 cite an act that a
-- Category 2 source also loads; nothing of Category 2 is reloaded or changed.
INSERT @r SELECT 'gr_category2_overlap_is_l190_2014_only',
 IIF((SELECT COUNT(DISTINCT a.event_code) FROM wds.policy_events a JOIN wds.policy_events b ON b.source_id LIKE 'POLICIES[_]AND[_]INCENTIVES[_][_]%'
      AND CHARINDEX('urn:nir:', a.event_url)>0 AND (b.event_url LIKE '%'+SUBSTRING(a.event_url, CHARINDEX('urn:nir:', a.event_url), 200)
       OR b.event_url LIKE '%'+SUBSTRING(a.event_url, CHARINDEX('urn:nir:', a.event_url), 200)+'[^0-9]%')
      WHERE a.source_id=@g)=2
 AND NOT EXISTS (SELECT 1 FROM wds.policy_events a JOIN wds.policy_events b ON b.source_id LIKE 'POLICIES[_]AND[_]INCENTIVES[_][_]%'
      AND CHARINDEX('urn:nir:', a.event_url)>0 AND (b.event_url LIKE '%'+SUBSTRING(a.event_url, CHARINDEX('urn:nir:', a.event_url), 200)
       OR b.event_url LIKE '%'+SUBSTRING(a.event_url, CHARINDEX('urn:nir:', a.event_url), 200)+'[^0-9]%')
      WHERE a.source_id=@g AND a.event_code NOT LIKE 'IT:14G00203:%'),'PASS','FAIL');
-- No GR act URN is shared with a source outside policy-timeline v1 and Category 2 (e.g. eu-sanctions).
INSERT @r SELECT 'gr_no_urn_shared_outside_v1_and_category2',
 IIF(NOT EXISTS (SELECT 1 FROM wds.policy_events a JOIN wds.policy_events b ON b.source_id NOT IN (@g, @s)
      AND b.source_id NOT LIKE 'POLICIES[_]AND[_]INCENTIVES[_][_]%' AND CHARINDEX('urn:nir:', a.event_url)>0
      AND (b.event_url LIKE '%'+SUBSTRING(a.event_url, CHARINDEX('urn:nir:', a.event_url), 200)
       OR b.event_url LIKE '%'+SUBSTRING(a.event_url, CHARINDEX('urn:nir:', a.event_url), 200)+'[^0-9]%')
      WHERE a.source_id=@g),'PASS','FAIL');
-- Source-filtered replacement of the v1 S07 check no_act_urn_shared_with_another_source (Category 2 precedent:
-- *_source_filtered.sql): v1 URNs are shared only with the companion (same acts, original versions / segments).
INSERT @r SELECT 'v1_no_act_urn_shared_except_with_gr_companion',
 IIF(NOT EXISTS (SELECT 1 FROM wds.policy_events a
      CROSS APPLY (SELECT SUBSTRING(a.event_url, CHARINDEX('urn:nir:', a.event_url), 200) AS u) k
      JOIN wds.policy_events b ON b.source_id NOT IN (a.source_id, @g) AND (b.event_url LIKE '%'+k.u OR b.event_url LIKE '%'+k.u+'[^0-9]%')
      WHERE a.source_id=@s AND CHARINDEX('urn:nir:', a.event_url)>0),'PASS','FAIL');
-- Publication-safe reads: fuel_excise_rates_known_at (069) is not scoped to a source, so GR rates are visible through it
-- only via their own published events; nothing published on or after d is visible on d-1.
INSERT @r SELECT 'gr_rates_known_at_no_leakage_every_date',
 IIF(NOT EXISTS (SELECT 1 FROM @d x CROSS APPLY wds.fuel_excise_rates_known_at(DATEADD(day,-1,x.d)) f WHERE f.source_id=@g AND f.public_known_date>=x.d)
 AND NOT EXISTS (SELECT 1 FROM @d x WHERE (SELECT COUNT(*) FROM wds.fuel_excise_rates_known_at(x.d) WHERE source_id=@g)
      <>(SELECT COUNT(*) FROM wds.fuel_excise_rates r JOIN wds.policy_events e ON e.source_id=r.source_id
         AND e.source_snapshot_sha256=r.source_snapshot_sha256 AND e.event_code=r.event_code
         WHERE r.source_id=@g AND e.public_known_date<=x.d)),'PASS','FAIL');
INSERT @r SELECT 'v1_functions_and_views_still_v1_only',
 IIF(NOT EXISTS (SELECT 1 FROM wds.policy_timeline_events_known_at('9999-12-31') WHERE source_id<>@s)
 AND (SELECT COUNT(*) FROM wds.policy_timeline_events_known_at('9999-12-31'))=290,'PASS','FAIL');
INSERT @r SELECT 'all_fk_and_check_constraints_trusted',
 IIF(NOT EXISTS (SELECT 1 FROM sys.foreign_keys WHERE is_disabled=1 OR is_not_trusted=1)
 AND NOT EXISTS (SELECT 1 FROM sys.check_constraints WHERE is_disabled=1 OR is_not_trusted=1),'PASS','FAIL');
-- PT-018 / 077: the redefined monthly view equals the 069 definition evaluated on v1 rows only (filtered first, so the
-- 069 act key is safe), for every MASE month and fuel.
SELECT event_code, public_known_date INTO #v1 FROM wds.policy_events
 WHERE source_id=@s AND event_type IN ('excise_rate_change','excise_rate_reduction');
INSERT @r SELECT 'pt018_077_view_equals_069_definition_on_v1_rows',
 IIF((SELECT COUNT(*) FROM wds.v_policy_timeline_monthly_excise)=740 AND NOT EXISTS (
  SELECT v.period_start, v.fuel_type, v.acts_published_before_month, v.last_published_before_month, v.acts_published_in_month
  FROM wds.v_policy_timeline_monthly_excise v
  EXCEPT
  SELECT p.period_start, p.fuel_type,
   (SELECT COUNT(DISTINCT LEFT(x.event_code, CHARINDEX(':', x.event_code, 4) - 1)) FROM #v1 x WHERE x.public_known_date<p.period_start),
   (SELECT MAX(x.public_known_date) FROM #v1 x WHERE x.public_known_date<p.period_start),
   (SELECT COUNT(DISTINCT LEFT(x.event_code, CHARINDEX(':', x.event_code, 4) - 1)) FROM #v1 x WHERE x.public_known_date>=p.period_start AND x.public_known_date<=EOMONTH(p.period_start))
  FROM wds.fuel_prices p WHERE p.source_id='MASE_MONTHLY_FUEL_PRICES' AND p.frequency='month'),'PASS','FAIL');
SELECT check_name, result FROM @r ORDER BY check_name;

-- Diagnostic: the Category 2 overlap rows (reported, nothing changed)
SELECT DISTINCT 'OVERLAP' AS diag, a.event_code, b.source_id AS other_source, b.event_code AS other_event_code
FROM wds.policy_events a JOIN wds.policy_events b ON b.source_id NOT IN (@g, @s) AND CHARINDEX('urn:nir:', a.event_url)>0
 AND (b.event_url LIKE '%'+SUBSTRING(a.event_url, CHARINDEX('urn:nir:', a.event_url), 200)
  OR b.event_url LIKE '%'+SUBSTRING(a.event_url, CHARINDEX('urn:nir:', a.event_url), 200)+'[^0-9]%')
WHERE a.source_id=@g ORDER BY a.event_code, b.source_id;
IF EXISTS (SELECT 1 FROM @r WHERE result='FAIL') THROW 52000, 'P06 check failed', 1;
