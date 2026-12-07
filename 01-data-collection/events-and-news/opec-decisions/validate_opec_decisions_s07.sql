-- S07 checks for EVENTS_AND_NEWS__OPEC_DECISIONS (073). One row per check: name, PASS/FAIL. Any FAIL raises at the end.
-- Expected values are the S06 counts (processed/s06_quality_report.json, README S06 section) after the OD-020 owner review.
SET NOCOUNT ON;
DECLARE @s varchar(64) = 'EVENTS_AND_NEWS__OPEC_DECISIONS';
DECLARE @attr nvarchar(128) = N'Source: OPEC. ' + NCHAR(169) + N' OPEC (Organization of the Petroleum Exporting Countries)';
DECLARE @r TABLE (check_name varchar(80), result varchar(4));
INSERT @r SELECT 'row_counts_240_events_142_decisions_2250_quantities_296_snapshots',
 IIF((SELECT COUNT(*) FROM wds.market_events WHERE source_id=@s)=240
 AND (SELECT COUNT(*) FROM wds.market_event_decisions WHERE source_id=@s)=142
 AND (SELECT COUNT(*) FROM wds.market_event_quantities WHERE source_id=@s)=2250
 AND (SELECT COUNT(*) FROM wds.source_snapshots WHERE source_id=@s)=296
 AND (SELECT COUNT(*) FROM wds.market_event_snapshot_lineage WHERE source_id=@s)=296
 AND (SELECT COUNT(*) FROM wds.data_sources WHERE source_id=@s)=1,'PASS','FAIL');
INSERT @r SELECT 'keys_unique_release_url_page_cell_decision',
 IIF(NOT EXISTS (SELECT 1 FROM wds.market_events WHERE source_id=@s GROUP BY url HAVING COUNT(*)>1)
 AND NOT EXISTS (SELECT 1 FROM wds.market_events WHERE source_id=@s GROUP BY source_snapshot_sha256 HAVING COUNT(*)>1)
 AND NOT EXISTS (SELECT 1 FROM wds.market_event_quantities GROUP BY source_id, release_key, table_ref, row, col HAVING COUNT(*)>1)
 AND NOT EXISTS (SELECT 1 FROM wds.market_event_decisions GROUP BY source_id, release_key, decision_index HAVING COUNT(*)>1)
 AND NOT EXISTS (SELECT 1 FROM (SELECT release_key, COUNT(*) n, MAX(decision_index) m FROM wds.market_event_decisions
                 WHERE source_id=@s GROUP BY release_key) x WHERE x.n<>x.m),'PASS','FAIL');
INSERT @r SELECT 'all_fk_and_check_constraints_trusted',
 IIF(NOT EXISTS (SELECT 1 FROM sys.foreign_keys WHERE is_disabled=1 OR is_not_trusted=1)
 AND NOT EXISTS (SELECT 1 FROM sys.check_constraints WHERE is_disabled=1 OR is_not_trusted=1),'PASS','FAIL');
INSERT @r SELECT 'constraints_present_073',  -- events: PK, UQ, FK, 5 CHECK; decisions: PK, 2 FK, 6 CHECK; quantities: PK, 2 FK, 8 CHECK; lineage: PK, FK, 2 CHECK
 IIF((SELECT COUNT(*) FROM sys.objects WHERE parent_object_id=OBJECT_ID('wds.market_events') AND type IN ('PK','UQ','F','C'))=8
 AND (SELECT COUNT(*) FROM sys.objects WHERE parent_object_id=OBJECT_ID('wds.market_event_decisions') AND type IN ('PK','UQ','F','C'))=9
 AND (SELECT COUNT(*) FROM sys.objects WHERE parent_object_id=OBJECT_ID('wds.market_event_quantities') AND type IN ('PK','UQ','F','C'))=11
 AND (SELECT COUNT(*) FROM sys.objects WHERE parent_object_id=OBJECT_ID('wds.market_event_snapshot_lineage') AND type IN ('PK','UQ','F','C'))=4
 AND (SELECT COUNT(*) FROM sys.objects WHERE schema_id=SCHEMA_ID('wds') AND type='IF' AND name LIKE 'market[_]event%[_]known[_]at')=3,'PASS','FAIL');
INSERT @r SELECT 'children_join_their_release_same_date_and_page',
 IIF((SELECT COUNT(*) FROM wds.market_event_decisions d JOIN wds.market_events e ON e.source_id=d.source_id AND e.release_key=d.release_key
      AND e.published_date=d.published_date AND e.source_snapshot_sha256=d.source_snapshot_sha256 WHERE d.source_id=@s)=142
 AND (SELECT COUNT(*) FROM wds.market_event_quantities q JOIN wds.market_events e ON e.source_id=q.source_id AND e.release_key=q.release_key
      WHERE q.source_id=@s)=2250
 AND (SELECT COUNT(DISTINCT release_key) FROM wds.market_event_decisions WHERE source_id=@s)=114
 AND (SELECT COUNT(DISTINCT CONCAT(release_key, '|', table_ref)) FROM wds.market_event_quantities WHERE source_id=@s)=61,'PASS','FAIL');
INSERT @r SELECT 'snapshots_registered_with_local_only_lineage',
 IIF(NOT EXISTS (SELECT 1 FROM wds.market_events e WHERE e.source_id=@s AND NOT EXISTS (SELECT 1 FROM wds.market_event_snapshot_lineage x
      JOIN wds.source_snapshots s ON s.source_id=x.source_id AND s.snapshot_sha256=x.snapshot_sha256
      WHERE x.source_id=@s AND x.snapshot_sha256=e.source_snapshot_sha256 AND x.kind='release_page' AND x.url=e.url
       AND s.retrieved_at=e.retrieved_at_utc AND s.raw_file_path=N'01-data-collection/events-and-news/opec-decisions/raw/'+e.snapshot_file))
 AND NOT EXISTS (SELECT 1 FROM wds.source_snapshots s WHERE s.source_id=@s AND (s.retrieved_at IS NULL OR s.published_at IS NOT NULL
      OR NOT EXISTS (SELECT 1 FROM wds.market_events e WHERE e.source_id=@s AND e.source_snapshot_sha256=s.snapshot_sha256)
         AND NOT EXISTS (SELECT 1 FROM wds.market_event_quantities q WHERE q.source_id=@s AND q.file_sha256=s.snapshot_sha256)))
 AND (SELECT STRING_AGG(CONCAT(kind,'=',n), ',') WITHIN GROUP (ORDER BY kind)
      FROM (SELECT kind, COUNT(*) n FROM wds.market_event_snapshot_lineage WHERE source_id=@s GROUP BY kind) x)='attachment=18,page_asset=38,release_page=240'
 AND NOT EXISTS (SELECT 1 FROM wds.market_event_snapshot_lineage WHERE source_id=@s AND storage<>'owner_local_only (D19)'),'PASS','FAIL');
INSERT @r SELECT 'times_next_day_availability_range_event_dates_109',
 IIF(NOT EXISTS (SELECT 1 FROM wds.market_events WHERE source_id=@s AND (available_from_date<>DATEADD(day,1,published_date)
      OR published_date<'2002-03-15' OR published_date>'2026-11-29' OR event_date>published_date))
 AND (SELECT MIN(published_date) FROM wds.market_events WHERE source_id=@s)='2002-03-15'
 AND (SELECT MAX(published_date) FROM wds.market_events WHERE source_id=@s)='2026-11-29'
 AND (SELECT COUNT(event_date) FROM wds.market_events WHERE source_id=@s)=109,'PASS','FAIL');
INSERT @r SELECT 'certifiable_quantities_2175_od013_3_od018_72',
 IIF((SELECT COUNT(*) FROM wds.market_event_quantities WHERE source_id=@s AND certifiable=1)=2175
 AND (SELECT COUNT(*) FROM wds.market_event_quantities WHERE source_id=@s AND flag LIKE N'OD-013%' AND certifiable=0)=3
 AND (SELECT COUNT(*) FROM wds.market_event_quantities WHERE source_id=@s AND flag LIKE N'OD-018%' AND certifiable=0)=72
 AND (SELECT COUNT(DISTINCT release_key) FROM wds.market_event_quantities WHERE source_id=@s AND flag LIKE N'OD-018%')=6,'PASS','FAIL');
INSERT @r SELECT 'decisions_owner_review_30_checked_112_by_sample_all_certifiable',
 IIF((SELECT STRING_AGG(CONCAT(owner_review,':',certifiable,'=',n), ',') WITHIN GROUP (ORDER BY owner_review)
      FROM (SELECT owner_review, CONVERT(int,certifiable) certifiable, COUNT(*) n FROM wds.market_event_decisions WHERE source_id=@s GROUP BY owner_review, certifiable) x)
     ='accepted_by_sample:1=112,sample_checked_ok:1=30','PASS','FAIL');
INSERT @r SELECT 'decision_types_v2_counts',
 IIF((SELECT STRING_AGG(CONCAT(decision_type,'=',n), ',') WITHIN GROUP (ORDER BY decision_type)
      FROM (SELECT decision_type, COUNT(*) n FROM wds.market_event_decisions WHERE source_id=@s GROUP BY decision_type) x)
     ='adjustment=11,compensation=9,decrease=17,extension=16,increase=26,level=8,maintain=33,reaffirmation=22'
 AND (SELECT COUNT(quantity_value) FROM wds.market_event_decisions WHERE source_id=@s)=90
 AND (SELECT COUNT(effective_from) FROM wds.market_event_decisions WHERE source_id=@s)=51,'PASS','FAIL');
INSERT @r SELECT 'units_as_printed_or_inferred_tbd_nothing_converted',
 IIF((SELECT STRING_AGG(CONCAT(unit,' (',unit_source,')=',n), ',') WITHIN GROUP (ORDER BY unit, unit_source)
      FROM (SELECT unit, unit_source, COUNT(*) n FROM wds.market_event_quantities WHERE source_id=@s GROUP BY unit, unit_source) x)
     ='b/d (printed)=77,kbd (printed)=278,t/b (printed)=33,tb/d (inferred)=1484,tb/d (printed)=378'
 AND (SELECT COUNT(value_numeric) FROM wds.market_event_quantities WHERE source_id=@s)=2235,'PASS','FAIL');
INSERT @r SELECT 'attribution_on_every_row_d19',
 IIF(NOT EXISTS (SELECT 1 FROM wds.market_events WHERE source_id=@s AND attribution<>@attr)
 AND NOT EXISTS (SELECT 1 FROM wds.market_event_decisions WHERE source_id=@s AND attribution<>@attr)
 AND NOT EXISTS (SELECT 1 FROM wds.market_event_quantities WHERE source_id=@s AND attribution<>@attr),'PASS','FAIL');
INSERT @r SELECT 'no_opec_row_in_policy_events',
 IIF(NOT EXISTS (SELECT 1 FROM wds.policy_events WHERE source_id=@s),'PASS','FAIL');
-- Visibility (D21): on every publication date d, and on the day after, exactly the releases published before that day
-- (and their decisions and cells) are visible.
INSERT @r SELECT 'known_at_nothing_before_available_from_date',
 IIF(NOT EXISTS (SELECT 1 FROM (SELECT DISTINCT published_date d FROM wds.market_events WHERE source_id=@s
                                UNION SELECT DISTINCT available_from_date FROM wds.market_events WHERE source_id=@s) x
      WHERE (SELECT COUNT(*) FROM wds.market_events_known_at(x.d) k WHERE k.source_id=@s)
         <> (SELECT COUNT(*) FROM wds.market_events WHERE source_id=@s AND published_date < x.d)
         OR (SELECT COUNT(*) FROM wds.market_event_decisions_known_at(x.d) k WHERE k.source_id=@s)
         <> (SELECT COUNT(*) FROM wds.market_event_decisions WHERE source_id=@s AND published_date < x.d)
         OR (SELECT COUNT(*) FROM wds.market_event_quantities_known_at(x.d) k WHERE k.source_id=@s)
         <> (SELECT COUNT(*) FROM wds.market_event_quantities q JOIN wds.market_events e ON e.source_id=q.source_id AND e.release_key=q.release_key
             WHERE q.source_id=@s AND e.published_date < x.d))
 AND (SELECT COUNT(*) FROM wds.market_events_known_at('2026-11-29') WHERE source_id=@s)=238
 AND (SELECT COUNT(*) FROM wds.market_events_known_at('2026-11-30') WHERE source_id=@s)=240,'PASS','FAIL');
SELECT check_name, result FROM @r ORDER BY check_name;
IF EXISTS (SELECT 1 FROM @r WHERE result='FAIL') THROW 52000, 'S07 check failed', 1;
