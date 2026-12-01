-- Analytical views. applies_to is the last day a term applies, after any replacement.
-- applies_from falls back to the publication date when no start date is proven: filter on
-- applies_from/applies_to, never on valid_from alone.
CREATE OR ALTER VIEW wds.v_incentive_terms AS
SELECT t.*, e.event_title, e.public_known_date, COALESCE(t.valid_from, e.public_known_date) AS applies_from,
       CASE WHEN t.superseded_on IS NOT NULL AND t.superseded_on <= t.valid_to
            THEN DATEADD(day,-1,t.superseded_on) ELSE t.valid_to END AS applies_to
FROM wds.incentive_grant_terms t
JOIN wds.policy_events e ON e.source_id=t.source_id AND e.source_snapshot_sha256=t.source_snapshot_sha256 AND e.event_code=t.measure_code;
GO
-- Leakage-safe: only what was public on @as_of. A later replacement does not shorten a term before it was published.
CREATE OR ALTER FUNCTION wds.incentive_terms_known_at(@as_of date) RETURNS TABLE AS RETURN
SELECT t.source_id, t.source_snapshot_sha256, t.term_id, t.measure_code, t.vehicle_category, t.vehicle_condition,
       t.beneficiary, t.scrappage_condition, t.component, t.amount_eur, t.percent_value, t.cap_eur,
       t.price_cap_eur, t.valid_from, t.applies_from, t.public_known_date, t.quality_flag,
       CASE WHEN t.superseded_on IS NOT NULL AND EXISTS (
              SELECT 1 FROM wds.policy_events n WHERE n.source_id=t.source_id AND n.effective_date=t.superseded_on AND n.public_known_date<=@as_of)
            THEN t.applies_to ELSE t.valid_to END AS applies_to
FROM wds.v_incentive_terms t
WHERE t.public_known_date <= @as_of;
GO
