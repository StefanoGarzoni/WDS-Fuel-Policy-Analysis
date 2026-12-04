-- MIMIT press items next to MASE monthly prices (Category 5 official-press, S08 2026-12-04). Additive: one view over
-- 002 (wds.fuel_prices) and 071 (wds.news_events, wds.news_event_relevance); changes no table, row or earlier object.
-- One row per MASE monthly price row. Counts use the adopted relevance rule (is_adopted_rule = 1, D15) and
-- available_from_date only (the Europe/Rome day after the visible publication date): an item counted for a month is
-- usable on its first day. event_date, published_at_source, modified_* and listing_date are never used.
-- The previous-month counts are NULL unless the whole previous calendar month lies inside the acquired press range
-- (first to last published_date of the source): before 2022-10-22 the source has no items (D3), which is not zero news.
-- Descriptive feature table, not a causal measure; a press item is the publisher's statement, not a confirmed event.
CREATE OR ALTER VIEW wds.v_official_press_monthly_mase AS
SELECT p.source_id AS price_source_id, p.period_start, p.fuel_type, p.retail_price_eur_l,
       CAST(IIF(c.covered = 1, 1, 0) AS bit) AS press_prev_month_covered,
       IIF(c.covered = 1, f.fuel_items_prev_month, NULL) AS fuel_items_prev_month,
       IIF(c.covered = 1, f.energy_items_prev_month, NULL) AS energy_items_prev_month,
       l.last_relevant_published_date
FROM wds.fuel_prices p
CROSS JOIN (SELECT MIN(published_date) AS first_date, MAX(published_date) AS last_date
            FROM wds.news_events WHERE source_id = 'EVENTS_AND_NEWS__OFFICIAL_PRESS') r
CROSS APPLY (SELECT CASE WHEN DATEADD(month, -1, p.period_start) >= r.first_date
                          AND DATEADD(day, -1, p.period_start) <= r.last_date THEN 1 ELSE 0 END AS covered) c
OUTER APPLY (SELECT COUNT(CASE WHEN x.relevance_class = 'fuel' THEN 1 END) AS fuel_items_prev_month,
                    COUNT(CASE WHEN x.relevance_class = 'energy' THEN 1 END) AS energy_items_prev_month
             FROM wds.news_event_relevance x
             JOIN wds.news_events n ON n.source_id = x.source_id AND n.source_snapshot_sha256 = x.source_snapshot_sha256
              AND n.item_url = x.item_url
             WHERE x.source_id = 'EVENTS_AND_NEWS__OFFICIAL_PRESS' AND x.is_adopted_rule = 1
               AND n.available_from_date > DATEADD(month, -1, p.period_start) AND n.available_from_date <= p.period_start) f
OUTER APPLY (SELECT MAX(n.published_date) AS last_relevant_published_date
             FROM wds.news_event_relevance x
             JOIN wds.news_events n ON n.source_id = x.source_id AND n.source_snapshot_sha256 = x.source_snapshot_sha256
              AND n.item_url = x.item_url
             WHERE x.source_id = 'EVENTS_AND_NEWS__OFFICIAL_PRESS' AND x.is_adopted_rule = 1
               AND x.relevance_class IN ('fuel', 'energy') AND n.available_from_date <= p.period_start) l
WHERE p.source_id = 'MASE_MONTHLY_FUEL_PRICES' AND p.frequency = 'month';
GO
