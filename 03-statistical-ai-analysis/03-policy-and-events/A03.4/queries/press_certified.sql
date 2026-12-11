SELECT n.source_id,n.source_snapshot_sha256,n.item_url,n.title,n.body_text,n.published_date,n.available_from_date,
 r.rule_version,r.rule_file_sha256,r.relevance_class,r.owner_review
FROM wds.news_events n JOIN wds.news_event_relevance r
 ON r.source_id=n.source_id AND r.source_snapshot_sha256=n.source_snapshot_sha256 AND r.item_url=n.item_url
WHERE n.source_id='EVENTS_AND_NEWS__OFFICIAL_PRESS' AND n.modified_at_source IS NULL
 AND r.is_adopted_rule=1 AND r.rule_version='relevance_rules_v2'
ORDER BY n.published_date,n.item_url
