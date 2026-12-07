-- S07 checks for EVENTS_AND_NEWS__OFFICIAL_PRESS (071). One row per check: name, PASS/FAIL. Any FAIL raises at the end.
SET NOCOUNT ON;
DECLARE @s varchar(64) = 'EVENTS_AND_NEWS__OFFICIAL_PRESS';
DECLARE @r TABLE (check_name varchar(80), result varchar(4));
INSERT @r SELECT 'row_counts_1799_events_7_links_3598_relevance_1889_snapshots',
 IIF((SELECT COUNT(*) FROM wds.news_events WHERE source_id=@s)=1799
 AND (SELECT COUNT(*) FROM wds.news_event_act_links WHERE source_id=@s)=7
 AND (SELECT COUNT(*) FROM wds.news_event_relevance WHERE source_id=@s)=3598
 AND (SELECT COUNT(*) FROM wds.source_snapshots WHERE source_id=@s)=1889
 AND (SELECT COUNT(*) FROM wds.news_snapshot_lineage WHERE source_id=@s)=1889,'PASS','FAIL');
INSERT @r SELECT 'keys_unique_pk_and_natural',
 IIF(NOT EXISTS (SELECT 1 FROM wds.news_events GROUP BY source_id, source_snapshot_sha256, item_url HAVING COUNT(*)>1)
 AND NOT EXISTS (SELECT 1 FROM wds.news_events GROUP BY source_id, publisher, item_url, published_date HAVING COUNT(*)>1)
 AND NOT EXISTS (SELECT 1 FROM wds.news_events WHERE source_id=@s GROUP BY item_url HAVING COUNT(*)>1)
 AND NOT EXISTS (SELECT 1 FROM wds.news_events WHERE source_id=@s GROUP BY source_snapshot_sha256 HAVING COUNT(*)>1),'PASS','FAIL');
INSERT @r SELECT 'all_fk_and_check_constraints_trusted',
 IIF(NOT EXISTS (SELECT 1 FROM sys.foreign_keys WHERE is_disabled=1 OR is_not_trusted=1)
 AND NOT EXISTS (SELECT 1 FROM sys.check_constraints WHERE is_disabled=1 OR is_not_trusted=1),'PASS','FAIL');
INSERT @r SELECT 'constraints_present_071',  -- events: PK, UQ, 2 FK, 5 CHECK; links: PK, 2 FK, 2 CHECK; relevance: PK, 1 FK, 3 CHECK; lineage: PK, 1 FK, 2 CHECK
 IIF((SELECT COUNT(*) FROM sys.objects WHERE parent_object_id=OBJECT_ID('wds.news_events') AND type IN ('PK','UQ','F','C'))=9
 AND (SELECT COUNT(*) FROM sys.objects WHERE parent_object_id=OBJECT_ID('wds.news_event_act_links') AND type IN ('PK','UQ','F','C'))=5
 AND (SELECT COUNT(*) FROM sys.objects WHERE parent_object_id=OBJECT_ID('wds.news_event_relevance') AND type IN ('PK','UQ','F','C'))=5
 AND (SELECT COUNT(*) FROM sys.objects WHERE parent_object_id=OBJECT_ID('wds.news_snapshot_lineage') AND type IN ('PK','UQ','F','C'))=4
 AND EXISTS (SELECT 1 FROM sys.indexes WHERE name='UX_news_event_relevance_adopted' AND is_unique=1 AND has_filter=1)
 AND (SELECT COUNT(*) FROM sys.objects WHERE schema_id=SCHEMA_ID('wds') AND type='IF' AND name LIKE 'news[_]%[_]known[_]at')=3,'PASS','FAIL');
INSERT @r SELECT 'every_link_joins_its_item_and_one_policy_event',
 IIF((SELECT COUNT(*) FROM wds.news_event_act_links l
      JOIN wds.news_events n ON n.source_id=l.source_id AND n.source_snapshot_sha256=l.source_snapshot_sha256 AND n.item_url=l.item_url
      JOIN wds.policy_events e ON e.source_id=l.linked_source_id AND e.source_snapshot_sha256=l.linked_source_snapshot_sha256
       AND e.event_code=l.linked_event_code WHERE l.source_id=@s)=7,'PASS','FAIL');
INSERT @r SELECT 'links_target_policy_timeline_1_ev_incentives_5_charging_grants_1',
 IIF((SELECT STRING_AGG(CONCAT(linked_source_id,'=',n), ',') WITHIN GROUP (ORDER BY linked_source_id)
      FROM (SELECT linked_source_id, COUNT(*) n FROM wds.news_event_act_links WHERE source_id=@s GROUP BY linked_source_id) x)
     ='EVENTS_AND_NEWS__POLICY_TIMELINE=1,POLICIES_AND_INCENTIVES__CHARGING_GRANTS=1,POLICIES_AND_INCENTIVES__EV_INCENTIVES=5','PASS','FAIL');
INSERT @r SELECT 'no_official_press_row_in_policy_events',
 IIF(NOT EXISTS (SELECT 1 FROM wds.policy_events WHERE source_id=@s),'PASS','FAIL');
INSERT @r SELECT 'relevance_two_versions_per_item_one_adopted_v2',
 IIF(NOT EXISTS (SELECT 1 FROM wds.news_events n WHERE n.source_id=@s AND (
      (SELECT COUNT(*) FROM wds.news_event_relevance r WHERE r.source_id=n.source_id AND r.source_snapshot_sha256=n.source_snapshot_sha256 AND r.item_url=n.item_url)<>2
      OR NOT EXISTS (SELECT 1 FROM wds.news_event_relevance r WHERE r.source_id=n.source_id AND r.source_snapshot_sha256=n.source_snapshot_sha256
                     AND r.item_url=n.item_url AND r.is_adopted_rule=1 AND r.rule_version='relevance_rules_v2')))
 AND NOT EXISTS (SELECT 1 FROM wds.news_event_relevance WHERE source_id=@s AND is_adopted_rule=1 AND rule_version<>'relevance_rules_v2'),'PASS','FAIL');
INSERT @r SELECT 'relevance_classes_v1_74_436_1289_v2_66_39_1694',
 IIF((SELECT STRING_AGG(CONCAT(rule_version,':',relevance_class,'=',n), ',') WITHIN GROUP (ORDER BY rule_version, relevance_class)
      FROM (SELECT rule_version, relevance_class, COUNT(*) n FROM wds.news_event_relevance WHERE source_id=@s GROUP BY rule_version, relevance_class) x)
     ='relevance_rules_v1:energy=436,relevance_rules_v1:fuel=74,relevance_rules_v1:not_relevant=1289,relevance_rules_v2:energy=39,relevance_rules_v2:fuel=66,relevance_rules_v2:not_relevant=1694','PASS','FAIL');
INSERT @r SELECT 'times_day_precision_next_day_availability_range',
 IIF(NOT EXISTS (SELECT 1 FROM wds.news_events WHERE source_id=@s AND (published_at_precision<>'day'
      OR available_from_date<>DATEADD(day,1,published_date) OR published_date<'2022-10-22' OR published_date>'2026-12-04'))
 AND (SELECT COUNT(*) FROM wds.news_events WHERE source_id=@s AND available_from_date>'2026-12-04')=1,'PASS','FAIL');
INSERT @r SELECT 'event_date_680_extracted_never_after_publication',
 IIF((SELECT COUNT(event_date) FROM wds.news_events WHERE source_id=@s)=680
 AND NOT EXISTS (SELECT 1 FROM wds.news_events WHERE source_id=@s AND event_date>published_date),'PASS','FAIL');
INSERT @r SELECT 'item_and_listing_snapshots_registered_with_lineage',
 IIF(NOT EXISTS (SELECT 1 FROM wds.news_events n WHERE n.source_id=@s AND (
      NOT EXISTS (SELECT 1 FROM wds.news_snapshot_lineage x WHERE x.source_id=@s AND x.snapshot_sha256=n.source_snapshot_sha256 AND x.kind='item' AND x.url=n.item_url)
      OR NOT EXISTS (SELECT 1 FROM wds.news_snapshot_lineage x WHERE x.source_id=@s AND x.snapshot_sha256=n.listing_snapshot_sha256 AND x.kind='listing')))
 AND (SELECT COUNT(*) FROM wds.news_snapshot_lineage WHERE source_id=@s AND kind='item')=1799
 AND (SELECT COUNT(*) FROM wds.news_snapshot_lineage WHERE source_id=@s AND kind='listing')=90
 AND NOT EXISTS (SELECT 1 FROM wds.source_snapshots WHERE source_id=@s AND (retrieved_at IS NULL OR published_at IS NOT NULL)),'PASS','FAIL');
-- Visibility: on every publication date d, and on the day after, exactly the items published before that day are visible.
INSERT @r SELECT 'known_at_no_item_before_available_from_date',
 IIF(NOT EXISTS (SELECT 1 FROM (SELECT DISTINCT published_date d FROM wds.news_events WHERE source_id=@s
                                UNION SELECT DISTINCT available_from_date FROM wds.news_events WHERE source_id=@s) x
      WHERE (SELECT COUNT(*) FROM wds.news_events_known_at(x.d) k WHERE k.source_id=@s)
         <> (SELECT COUNT(*) FROM wds.news_events WHERE source_id=@s AND published_date < x.d)
         OR (SELECT COUNT(*) FROM wds.news_event_relevance_known_at(x.d) k WHERE k.source_id=@s)
         <> (SELECT COUNT(*) FROM wds.news_events WHERE source_id=@s AND published_date < x.d)
         OR EXISTS (SELECT 1 FROM wds.news_event_act_links_known_at(x.d) k WHERE k.available_from_date > x.d
                    OR k.act_public_known_date IS NULL OR k.act_public_known_date > x.d)),'PASS','FAIL');
SELECT check_name, result FROM @r ORDER BY check_name;
-- Diagnostics (not checks): linked acts with their public and effective dates from 049, and their visibility date.
SELECT l.linked_source_id, l.linked_event_code, CONVERT(varchar(10), n.available_from_date, 23) AS item_available_from,
       ISNULL(CONVERT(varchar(10), e.public_known_date, 23), '-') AS act_public_known_date,
       ISNULL(CONVERT(varchar(10), e.effective_date, 23), '-') AS act_effective_date
FROM wds.news_event_act_links l
JOIN wds.news_events n ON n.source_id=l.source_id AND n.source_snapshot_sha256=l.source_snapshot_sha256 AND n.item_url=l.item_url
JOIN wds.policy_events e ON e.source_id=l.linked_source_id AND e.source_snapshot_sha256=l.linked_source_snapshot_sha256 AND e.event_code=l.linked_event_code
WHERE l.source_id=@s ORDER BY l.linked_source_id, l.linked_event_code, n.available_from_date;
SELECT 'links_known_at_2026_12_05' AS name, COUNT(*) AS n FROM wds.news_event_act_links_known_at('2026-12-05') WHERE source_id=@s;
IF EXISTS (SELECT 1 FROM @r WHERE result='FAIL') THROW 52000, 'S07 check failed', 1;
