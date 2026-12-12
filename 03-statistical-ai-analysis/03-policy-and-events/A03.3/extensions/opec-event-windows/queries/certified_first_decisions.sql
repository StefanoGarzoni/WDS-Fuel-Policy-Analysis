SELECT d.source_id,d.release_key,d.decision_index,d.decision_type,d.published_date,d.available_from_date,
 d.quantity_value,d.unit_text,d.effective_from,e.source_snapshot_sha256,e.url,e.attribution
FROM wds.v_opec_decisions_first_publication d
JOIN wds.market_events e ON e.source_id=d.source_id AND e.release_key=d.release_key
WHERE d.certifiable=1 AND d.is_first_publication=1
 AND d.available_from_date >= '20190101' AND d.available_from_date < '20261201'
ORDER BY d.available_from_date,d.release_key,d.decision_index
