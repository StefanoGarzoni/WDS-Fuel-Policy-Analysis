-- S08 for EVENTS_AND_NEWS__OFFICIAL_PRESS (071 + 072): publication-safe reads on every calendar day of the source
-- range, separate times, negative leakage checks, the MASE monthly view, and the RQ1 timing joins with policy-timeline
-- and eu-sanctions. Hard checks return PASS/FAIL and raise at the end; the D* result sets are descriptive evidence
-- (no causal claim). Joins use publication dates only: available_from_date for press items, public_known_date for acts.
SET NOCOUNT ON;
DECLARE @s varchar(64) = 'EVENTS_AND_NEWS__OFFICIAL_PRESS', @pt varchar(64) = 'EVENTS_AND_NEWS__POLICY_TIMELINE',
        @eu varchar(64) = 'EVENTS_AND_NEWS__EU_SANCTIONS', @m varchar(64) = 'MASE_MONTHLY_FUEL_PRICES';
DECLARE @r TABLE (check_name varchar(80), result varchar(4));
-- As-of dates: every calendar day from the day before the first item to two days after the last (covers every
-- published_date and the day after it).
DECLARE @d TABLE (d date PRIMARY KEY);
DECLARE @x date = (SELECT DATEADD(day, -1, MIN(published_date)) FROM wds.news_events WHERE source_id=@s),
        @last date = (SELECT DATEADD(day, 2, MAX(published_date)) FROM wds.news_events WHERE source_id=@s);
WHILE @x <= @last BEGIN INSERT @d VALUES (@x); SET @x = DATEADD(day, 1, @x); END;
-- Adopted relevance (v2) and the linked acts with their public dates, for the independent recounts below.
DECLARE @rel TABLE (item_url nvarchar(400) PRIMARY KEY, published_date date, available_from_date date, cls varchar(16));
INSERT @rel SELECT n.item_url, n.published_date, n.available_from_date, x.relevance_class
FROM wds.news_events n JOIN wds.news_event_relevance x ON x.source_id=n.source_id AND x.source_snapshot_sha256=n.source_snapshot_sha256
 AND x.item_url=n.item_url AND x.is_adopted_rule=1 WHERE n.source_id=@s;

INSERT @r SELECT 'partners_loaded_mase_740',
 IIF((SELECT COUNT(*) FROM wds.fuel_prices WHERE source_id=@m AND frequency='month')=740,'PASS','FAIL');
INSERT @r SELECT 'asof_dates_cover_every_published_date_and_next_day',
 IIF((SELECT COUNT(*) FROM @d)=DATEDIFF(day,'2022-10-21','2026-12-06')+1
 AND NOT EXISTS (SELECT 1 FROM wds.news_events n WHERE n.source_id=@s
      AND (NOT EXISTS (SELECT 1 FROM @d WHERE d=n.published_date) OR NOT EXISTS (SELECT 1 FROM @d WHERE d=n.available_from_date))),'PASS','FAIL');
-- No leakage, every day d: no row available after d, and the visible count equals an independent count by
-- published_date < d (items, adopted relevance) or by published_date < d and act public_known_date <= d (links).
INSERT @r SELECT 'events_known_at_no_leakage_every_day',
 IIF(NOT EXISTS (SELECT 1 FROM @d x CROSS APPLY wds.news_events_known_at(x.d) k WHERE k.available_from_date>x.d)
 AND NOT EXISTS (SELECT 1 FROM @d x WHERE (SELECT COUNT(*) FROM wds.news_events_known_at(x.d) k WHERE k.source_id=@s)
      <>(SELECT COUNT(*) FROM wds.news_events WHERE source_id=@s AND published_date<x.d)),'PASS','FAIL');
INSERT @r SELECT 'relevance_known_at_no_leakage_every_day_adopted_only',
 IIF(NOT EXISTS (SELECT 1 FROM @d x CROSS APPLY wds.news_event_relevance_known_at(x.d) k WHERE k.available_from_date>x.d
      OR k.rule_version<>'relevance_rules_v2')
 AND NOT EXISTS (SELECT 1 FROM @d x WHERE (SELECT COUNT(*) FROM wds.news_event_relevance_known_at(x.d) k WHERE k.source_id=@s)
      <>(SELECT COUNT(*) FROM @rel WHERE published_date<x.d)
      OR (SELECT COUNT(*) FROM wds.news_event_relevance_known_at(x.d) k WHERE k.source_id=@s AND k.relevance_class<>'not_relevant')
      <>(SELECT COUNT(*) FROM @rel WHERE published_date<x.d AND cls<>'not_relevant')),'PASS','FAIL');
INSERT @r SELECT 'act_links_known_at_no_leakage_every_day',
 IIF(NOT EXISTS (SELECT 1 FROM @d x CROSS APPLY wds.news_event_act_links_known_at(x.d) k WHERE k.available_from_date>x.d
      OR k.act_public_known_date IS NULL OR k.act_public_known_date>x.d)
 AND NOT EXISTS (SELECT 1 FROM @d x WHERE (SELECT COUNT(*) FROM wds.news_event_act_links_known_at(x.d) k WHERE k.source_id=@s)
      <>(SELECT COUNT(*) FROM wds.news_event_act_links l JOIN wds.news_events n ON n.source_id=l.source_id
         AND n.source_snapshot_sha256=l.source_snapshot_sha256 AND n.item_url=l.item_url
         JOIN wds.policy_events e ON e.source_id=l.linked_source_id AND e.source_snapshot_sha256=l.linked_source_snapshot_sha256
         AND e.event_code=l.linked_event_code
         WHERE l.source_id=@s AND n.published_date<x.d AND e.public_known_date<=x.d)),'PASS','FAIL');
INSERT @r SELECT 'known_at_bounds_0_1798_1799_links_6_of_7',
 IIF((SELECT COUNT(*) FROM wds.news_events_known_at('2022-10-22'))=0
 AND (SELECT COUNT(*) FROM wds.news_events_known_at('2026-12-04'))=1798
 AND (SELECT COUNT(*) FROM wds.news_events_known_at('2026-12-05'))=1799
 AND (SELECT COUNT(*) FROM wds.news_event_relevance_known_at('2026-12-05'))=1799
 AND (SELECT COUNT(*) FROM wds.news_event_act_links_known_at('2026-12-05'))=6
 AND (SELECT COUNT(*) FROM wds.news_event_act_links_known_at('9999-12-31'))=6
 AND (SELECT COUNT(*) FROM wds.news_event_act_links WHERE source_id=@s)=7,'PASS','FAIL');
-- Times kept separate: publication, availability, event (caption) and retrieval are distinct columns; event <= publication
-- < availability; retrieval is provenance, not before publication. The verbatim datetime attribute has the visible date as
-- its local date and lies before retrieval, so next-day availability is never earlier than the source's own timestamp.
INSERT @r SELECT 'times_separate_and_ordered',
 IIF((SELECT COUNT(*) FROM sys.columns WHERE object_id=OBJECT_ID('wds.news_events_known_at')
      AND name IN ('published_date','available_from_date','event_date','retrieved_at_utc'))=4
 AND NOT EXISTS (SELECT 1 FROM wds.news_events_known_at('9999-12-31') WHERE event_date>published_date
      OR available_from_date<>DATEADD(day,1,published_date) OR retrieved_at_utc IS NULL OR CAST(retrieved_at_utc AS date)<published_date)
 AND NOT EXISTS (SELECT 1 FROM wds.news_events n JOIN wds.source_snapshots s ON s.source_id=n.source_id AND s.snapshot_sha256=n.source_snapshot_sha256
      WHERE n.source_id=@s AND (LEFT(n.published_at_source,10)<>CONVERT(char(10),n.published_date,23)
        OR TRY_CONVERT(datetimeoffset(0),n.published_at_source) IS NULL
        OR CAST(SWITCHOFFSET(TRY_CONVERT(datetimeoffset(0),n.published_at_source),'+00:00') AS datetime2(0))>s.retrieved_at)),'PASS','FAIL');
-- Negative checks: deliberately leaky reads must be caught by the same detectors as above (PASS = leak detected).
INSERT @r SELECT 'negative_same_day_read_detected',  -- visible on the publication day itself
 IIF(EXISTS (SELECT 1 FROM @d x JOIN wds.news_events n ON n.source_id=@s AND n.published_date<=x.d WHERE n.available_from_date>x.d),'PASS','FAIL');
INSERT @r SELECT 'negative_event_date_read_detected',  -- visible from the caption date
 IIF(EXISTS (SELECT 1 FROM @d x JOIN wds.news_events n ON n.source_id=@s AND n.event_date<=x.d WHERE n.available_from_date>x.d),'PASS','FAIL');
INSERT @r SELECT 'negative_link_without_act_date_detected',  -- link visible as soon as the item is, ignoring the act
 IIF(EXISTS (SELECT 1 FROM @d x JOIN wds.news_events n ON n.source_id=@s AND n.available_from_date<=x.d
      JOIN wds.news_event_act_links l ON l.source_id=n.source_id AND l.source_snapshot_sha256=n.source_snapshot_sha256 AND l.item_url=n.item_url
      JOIN wds.policy_events e ON e.source_id=l.linked_source_id AND e.source_snapshot_sha256=l.linked_source_snapshot_sha256
       AND e.event_code=l.linked_event_code
      WHERE e.public_known_date IS NULL OR e.public_known_date>x.d),'PASS','FAIL');
INSERT @r SELECT 'negative_month_view_same_month_read_detected',  -- counting items published in the month itself
 IIF(EXISTS (SELECT 1 FROM wds.fuel_prices p JOIN @rel x ON x.published_date>=p.period_start AND x.published_date<=EOMONTH(p.period_start)
      WHERE p.source_id=@m AND p.frequency='month' AND x.available_from_date>p.period_start),'PASS','FAIL');
-- Monthly view: one row per MASE monthly row; counts only items available by the first day of the month and
-- published in the previous calendar month (recounted by published_date); NULL exactly where that month is not covered.
INSERT @r SELECT 'monthly_view_one_row_per_mase_month',
 IIF((SELECT COUNT(*) FROM wds.v_official_press_monthly_mase)=740
 AND (SELECT COUNT(*) FROM wds.v_official_press_monthly_mase v JOIN wds.fuel_prices p ON p.source_id=v.price_source_id
      AND p.period_start=v.period_start AND p.fuel_type=v.fuel_type AND p.frequency='month')=740,'PASS','FAIL');
INSERT @r SELECT 'monthly_view_no_leakage_recount',
 IIF(NOT EXISTS (SELECT 1 FROM wds.v_official_press_monthly_mase v WHERE v.last_relevant_published_date>=v.period_start)
 AND NOT EXISTS (SELECT 1 FROM wds.v_official_press_monthly_mase v WHERE v.press_prev_month_covered=1 AND (
      v.fuel_items_prev_month<>(SELECT COUNT(*) FROM @rel x WHERE x.cls='fuel' AND x.published_date>=DATEADD(month,-1,v.period_start) AND x.published_date<v.period_start)
      OR v.energy_items_prev_month<>(SELECT COUNT(*) FROM @rel x WHERE x.cls='energy' AND x.published_date>=DATEADD(month,-1,v.period_start) AND x.published_date<v.period_start))),'PASS','FAIL');
INSERT @r SELECT 'monthly_view_null_outside_coverage_94_covered_rows',
 IIF(NOT EXISTS (SELECT 1 FROM wds.v_official_press_monthly_mase WHERE press_prev_month_covered=0
      AND (fuel_items_prev_month IS NOT NULL OR energy_items_prev_month IS NOT NULL))
 AND NOT EXISTS (SELECT 1 FROM wds.v_official_press_monthly_mase WHERE press_prev_month_covered=1
      AND (fuel_items_prev_month IS NULL OR energy_items_prev_month IS NULL))
 AND (SELECT COUNT(*) FROM wds.v_official_press_monthly_mase WHERE press_prev_month_covered=1)=94
 AND (SELECT MIN(period_start) FROM wds.v_official_press_monthly_mase WHERE press_prev_month_covered=1)='2022-12-01','PASS','FAIL');
-- RQ1 by linked act: every link resolves to one act; the position classes add up to the 7 links.
INSERT @r SELECT 'rq1_links_7_classified',
 IIF((SELECT COUNT(*) FROM wds.news_event_act_links l JOIN wds.news_events n ON n.source_id=l.source_id
      AND n.source_snapshot_sha256=l.source_snapshot_sha256 AND n.item_url=l.item_url
      JOIN wds.policy_events e ON e.source_id=l.linked_source_id AND e.source_snapshot_sha256=l.linked_source_snapshot_sha256
       AND e.event_code=l.linked_event_code WHERE l.source_id=@s)=7,'PASS','FAIL');
SELECT check_name, result FROM @r ORDER BY check_name;

-- D1 (RQ1, by linked act): press publication date vs the linked act's public date (publication in the Gazzetta/OJ or,
-- for Category 2 acts, the basis recorded there) and its effective date. Act-level links (OP-011).
SELECT 'D1' AS diag, l.linked_source_id, l.linked_event_code, l.act_key, CONVERT(char(10),n.published_date,23) AS press_published,
       ISNULL(CONVERT(char(10),e.gazette_publication_date,23),'-') AS act_gazette, ISNULL(CONVERT(char(10),e.public_known_date,23),'-') AS act_public,
       ISNULL(e.public_date_basis,'-') AS act_public_basis, ISNULL(CONVERT(char(10),e.effective_date,23),'-') AS act_effective,
       CASE WHEN e.public_known_date IS NULL THEN 'act_public_date_not_proven' WHEN n.published_date<e.public_known_date THEN 'press_precedes'
            WHEN n.published_date=e.public_known_date THEN 'same_day' ELSE 'press_follows' END AS position,
       ISNULL(CONVERT(varchar(8),DATEDIFF(day,e.public_known_date,n.published_date)),'-') AS days_after_act_public
FROM wds.news_event_act_links l
JOIN wds.news_events n ON n.source_id=l.source_id AND n.source_snapshot_sha256=l.source_snapshot_sha256 AND n.item_url=l.item_url
JOIN wds.policy_events e ON e.source_id=l.linked_source_id AND e.source_snapshot_sha256=l.linked_source_snapshot_sha256 AND e.event_code=l.linked_event_code
WHERE l.source_id=@s ORDER BY n.published_date, l.linked_event_code;

-- D2 (RQ1, by date window): adopted fuel/energy items against policy-timeline acts (one public date per act) and
-- eu-sanctions acts published within +-W days of the item's publication date. Position of each item-act pair:
-- press_precedes (item before the act's publication), same_day, press_follows. not_relevant items give the baseline
-- rate of chance proximity. Acts and items outside the other source's range simply find no partner.
WITH acts AS (
 SELECT 'policy-timeline' AS act_source, LEFT(event_code, CHARINDEX(':', event_code, 4) - 1) AS act, MIN(public_known_date) AS pub
 FROM wds.policy_events WHERE source_id=@pt GROUP BY LEFT(event_code, CHARINDEX(':', event_code, 4) - 1)
 UNION ALL
 SELECT 'eu-sanctions', event_code, public_known_date FROM wds.policy_events WHERE source_id=@eu),
w AS (SELECT 7 AS win UNION ALL SELECT 30),
pairs AS (
 SELECT w.win, a.act_source, x.item_url, x.cls, a.act, DATEDIFF(day, a.pub, x.published_date) AS lag
 FROM @rel x CROSS JOIN w JOIN acts a ON ABS(DATEDIFF(day, a.pub, x.published_date))<=w.win)
SELECT 'D2' AS diag, w.win AS window_days, s.act_source, c.cls AS item_class,
       (SELECT COUNT(*) FROM @rel x WHERE x.cls=c.cls) AS items,
       (SELECT COUNT(DISTINCT p.item_url) FROM pairs p WHERE p.win=w.win AND p.act_source=s.act_source AND p.cls=c.cls) AS items_with_act_in_window,
       (SELECT COUNT(*) FROM pairs p WHERE p.win=w.win AND p.act_source=s.act_source AND p.cls=c.cls AND p.lag<0) AS pairs_press_precedes,
       (SELECT COUNT(*) FROM pairs p WHERE p.win=w.win AND p.act_source=s.act_source AND p.cls=c.cls AND p.lag=0) AS pairs_same_day,
       (SELECT COUNT(*) FROM pairs p WHERE p.win=w.win AND p.act_source=s.act_source AND p.cls=c.cls AND p.lag>0) AS pairs_press_follows
FROM w CROSS JOIN (SELECT 'policy-timeline' AS act_source UNION ALL SELECT 'eu-sanctions') s
CROSS JOIN (SELECT 'fuel' AS cls UNION ALL SELECT 'energy' UNION ALL SELECT 'not_relevant') c
ORDER BY w.win, s.act_source, c.cls;

-- D3 (RQ1, act side): acts published inside the press range (2022-10-22..2026-12-04) and how many have an adopted
-- fuel/energy item within +-7 days, before, on or after their publication date.
WITH acts AS (
 SELECT 'policy-timeline' AS act_source, LEFT(event_code, CHARINDEX(':', event_code, 4) - 1) AS act, MIN(public_known_date) AS pub
 FROM wds.policy_events WHERE source_id=@pt GROUP BY LEFT(event_code, CHARINDEX(':', event_code, 4) - 1)
 UNION ALL
 SELECT 'eu-sanctions', event_code, public_known_date FROM wds.policy_events WHERE source_id=@eu),
per_act AS (
 SELECT a.act_source, a.act,
        MAX(CASE WHEN x.published_date<a.pub THEN 1 ELSE 0 END) AS b, MAX(CASE WHEN x.published_date=a.pub THEN 1 ELSE 0 END) AS s,
        MAX(CASE WHEN x.published_date>a.pub THEN 1 ELSE 0 END) AS af, MAX(CASE WHEN x.item_url IS NULL THEN 0 ELSE 1 END) AS n
 FROM acts a LEFT JOIN @rel x ON x.cls<>'not_relevant' AND ABS(DATEDIFF(day,a.pub,x.published_date))<=7
 WHERE a.pub BETWEEN '2022-10-22' AND '2026-12-04' GROUP BY a.act_source, a.act)
SELECT 'D3' AS diag, act_source, COUNT(*) AS acts_in_press_range, SUM(b) AS with_item_before, SUM(s) AS with_item_same_day,
       SUM(af) AS with_item_after, SUM(n) AS with_any_item
FROM per_act GROUP BY act_source ORDER BY act_source;

-- D4: updated items (OP-007): the stored text is the version at retrieval; adopted class of those items and their
-- last-update date. Their content-derived fields (body, relevance) were not necessarily public on available_from_date.
SELECT 'D4' AS diag, x.cls AS adopted_class, COUNT(*) AS updated_items,
       MIN(DATEDIFF(day, n.published_date, CAST(LEFT(n.modified_at_source,10) AS date))) AS min_days_to_update,
       MAX(DATEDIFF(day, n.published_date, CAST(LEFT(n.modified_at_source,10) AS date))) AS max_days_to_update
FROM wds.news_events n JOIN @rel x ON x.item_url=n.item_url
WHERE n.source_id=@s AND n.modified_at_source IS NOT NULL GROUP BY x.cls ORDER BY x.cls;

-- D5: monthly view summary over the covered months.
SELECT 'D5' AS diag, fuel_type, COUNT(*) AS covered_months, MIN(period_start) AS first_month, MAX(period_start) AS last_month,
       SUM(fuel_items_prev_month) AS fuel_items, SUM(energy_items_prev_month) AS energy_items,
       SUM(IIF(fuel_items_prev_month>0,1,0)) AS months_with_fuel_item_prev_month
FROM wds.v_official_press_monthly_mase WHERE press_prev_month_covered=1 GROUP BY fuel_type ORDER BY fuel_type;
IF EXISTS (SELECT 1 FROM @r WHERE result='FAIL') THROW 54000, 'S08 check failed', 1;
