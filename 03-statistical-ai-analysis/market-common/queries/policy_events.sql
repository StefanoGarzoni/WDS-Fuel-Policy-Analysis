SELECT source_id,source_snapshot_sha256,event_code,event_type,event_title,event_url,
       public_known_date,effective_date
FROM wds.policy_events
WHERE (public_known_date >= '20150101' AND public_known_date < '20270101')
   OR (effective_date >= '20150101' AND effective_date < '20270101')
ORDER BY source_id,event_code,source_snapshot_sha256
