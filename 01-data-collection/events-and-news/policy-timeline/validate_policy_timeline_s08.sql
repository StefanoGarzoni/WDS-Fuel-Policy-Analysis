-- S08 for EVENTS_AND_NEWS__POLICY_TIMELINE: publication-safe reads, separate times, monthly join view with MASE
-- monthly prices, and the cross-source excise timing diagnostic. Hard checks return PASS/FAIL and raise at the end;
-- the diagnostic result sets are evidence to investigate, not pass/fail.
SET NOCOUNT ON;
DECLARE @s varchar(64) = 'EVENTS_AND_NEWS__POLICY_TIMELINE', @m varchar(64) = 'MASE_MONTHLY_FUEL_PRICES';
DECLARE @r TABLE (check_name varchar(80), result varchar(4));
DECLARE @d TABLE (d date PRIMARY KEY);  -- every publication date of this source: the as-of dates that matter
INSERT @d SELECT DISTINCT public_known_date FROM wds.policy_events WHERE source_id=@s;

INSERT @r SELECT 'mase_monthly_740_rows_loaded',
 IIF((SELECT COUNT(*) FROM wds.fuel_prices WHERE source_id=@m AND frequency='month')=740,'PASS','FAIL');
-- No leakage, for every publication date d: nothing published on or after d is visible on d-1, and on d exactly the
-- rows published up to d are visible.
INSERT @r SELECT 'events_known_at_no_leakage_every_date',
 IIF(NOT EXISTS (SELECT 1 FROM @d x CROSS APPLY wds.policy_timeline_events_known_at(DATEADD(day,-1,x.d)) f WHERE f.public_known_date>=x.d)
 AND NOT EXISTS (SELECT 1 FROM @d x WHERE (SELECT COUNT(*) FROM wds.policy_timeline_events_known_at(x.d))
      <>(SELECT COUNT(*) FROM wds.policy_events WHERE source_id=@s AND public_known_date<=x.d)),'PASS','FAIL');
INSERT @r SELECT 'rates_known_at_no_leakage_every_date',
 IIF(NOT EXISTS (SELECT 1 FROM @d x CROSS APPLY wds.fuel_excise_rates_known_at(DATEADD(day,-1,x.d)) f WHERE f.public_known_date>=x.d)
 AND NOT EXISTS (SELECT 1 FROM @d x WHERE (SELECT COUNT(*) FROM wds.fuel_excise_rates_known_at(x.d) WHERE source_id=@s)
      <>(SELECT COUNT(*) FROM wds.fuel_excise_rates r JOIN wds.policy_events e ON e.source_id=r.source_id
         AND e.source_snapshot_sha256=r.source_snapshot_sha256 AND e.event_code=r.event_code
         WHERE r.source_id=@s AND e.public_known_date<=x.d)),'PASS','FAIL');
INSERT @r SELECT 'known_at_bounds_0_before_first_290_421_at_last',
 IIF((SELECT COUNT(*) FROM wds.policy_timeline_events_known_at((SELECT DATEADD(day,-1,MIN(d)) FROM @d)))=0
 AND (SELECT COUNT(*) FROM wds.policy_timeline_events_known_at((SELECT MAX(d) FROM @d)))=290
 AND (SELECT COUNT(*) FROM wds.fuel_excise_rates_known_at((SELECT MAX(d) FROM @d)) WHERE source_id=@s)=421,'PASS','FAIL');
INSERT @r SELECT 'known_at_returns_only_this_source',
 IIF(NOT EXISTS (SELECT 1 FROM wds.policy_timeline_events_known_at('9999-12-31') WHERE source_id<>@s),'PASS','FAIL');
-- Times kept separate: four distinct columns, in a consistent order; retrieval is provenance, after publication.
INSERT @r SELECT 'times_separate_and_ordered',
 IIF((SELECT COUNT(*) FROM sys.columns WHERE object_id=OBJECT_ID('wds.policy_timeline_events_known_at')
      AND name IN ('act_date','published_date','effective_date','retrieved_at_utc'))=4
 AND NOT EXISTS (SELECT 1 FROM wds.policy_timeline_events_known_at('9999-12-31')
      WHERE act_date>published_date OR effective_date<published_date OR retrieved_at_utc IS NULL
         OR CAST(retrieved_at_utc AS date)<published_date),'PASS','FAIL');
-- Monthly join view: one row per MASE monthly row; features use publication dates only and never a later one.
INSERT @r SELECT 'monthly_view_one_row_per_mase_month',
 IIF((SELECT COUNT(*) FROM wds.v_policy_timeline_monthly_excise)=740,'PASS','FAIL');
INSERT @r SELECT 'monthly_view_no_leakage',
 IIF(NOT EXISTS (SELECT 1 FROM wds.v_policy_timeline_monthly_excise v WHERE v.last_published_before_month>=v.period_start)
 AND NOT EXISTS (SELECT 1 FROM wds.v_policy_timeline_monthly_excise v
      WHERE v.acts_published_before_month<>(SELECT COUNT(DISTINCT LEFT(e.event_code, CHARINDEX(':', e.event_code, 4) - 1))
            FROM wds.policy_events e WHERE e.source_id=@s AND e.public_known_date<v.period_start
              AND e.event_type IN ('excise_rate_change','excise_rate_reduction'))),'PASS','FAIL');
SELECT check_name, result FROM @r ORDER BY check_name;

-- Diagnostic 1: acts (excise change or reduction) with an entry-into-force date inside the MASE monthly range: does
-- the monthly excise component of either fuel change from the month before to the effective month, or from the
-- effective month to the next (a mid-month change splits across two monthly averages)?
WITH a AS (
 SELECT LEFT(event_code, CHARINDEX(':', event_code, 4) - 1) AS act, MIN(effective_date) AS eff, MIN(public_known_date) AS pub,
        MIN(LEFT(event_title, 90)) AS title, COUNT(*) AS articles
 FROM wds.policy_events WHERE source_id=@s AND event_type IN ('excise_rate_change','excise_rate_reduction') AND effective_date IS NOT NULL
 GROUP BY LEFT(event_code, CHARINDEX(':', event_code, 4) - 1)),
t AS (
 SELECT a.*, DATEFROMPARTS(YEAR(a.eff),MONTH(a.eff),1) AS m0 FROM a
 WHERE a.eff>='1996-02-01' AND a.eff<'2026-10-01'),
x AS (
 SELECT t.*, CASE WHEN EXISTS (
   SELECT 1 FROM wds.fuel_prices p0 JOIN wds.fuel_prices p1 ON p1.source_id=p0.source_id AND p1.fuel_type=p0.fuel_type
     AND p1.frequency='month' AND p1.period_start=DATEADD(month,1,p0.period_start)
   WHERE p0.source_id=@m AND p0.frequency='month' AND p0.period_start IN (DATEADD(month,-1,t.m0), t.m0)
     AND p1.excise_eur_l<>p0.excise_eur_l) THEN 'changed' ELSE 'no_change' END AS mase_excise
 FROM t)
SELECT 'D1' AS diag, act, eff, pub, articles, mase_excise, title FROM x ORDER BY eff;
-- Diagnostic 2: months where MASE excise (either fuel) changed, and whether any policy-timeline excise act was
-- published or entered into force in that month or the month before.
WITH c AS (
 SELECT DISTINCT p1.period_start AS m FROM wds.fuel_prices p0 JOIN wds.fuel_prices p1 ON p1.source_id=p0.source_id
   AND p1.fuel_type=p0.fuel_type AND p1.frequency='month' AND p1.period_start=DATEADD(month,1,p0.period_start)
 WHERE p0.source_id=@m AND p0.frequency='month' AND p1.excise_eur_l<>p0.excise_eur_l),
f AS (
 SELECT c.m, CASE WHEN EXISTS (SELECT 1 FROM wds.policy_events e WHERE e.source_id=@s AND e.event_type IN ('excise_rate_change','excise_rate_reduction')
   AND ((e.effective_date>=DATEADD(month,-1,c.m) AND e.effective_date<=EOMONTH(c.m))
     OR (e.public_known_date>=DATEADD(month,-1,c.m) AND e.public_known_date<=EOMONTH(c.m)))) THEN 1 ELSE 0 END AS hit
 FROM c)
SELECT 'D2' AS diag, COUNT(*) AS mase_excise_change_months, SUM(hit) AS with_policy_timeline_act,
 SUM(CASE WHEN m>='2005-01-01' THEN 1 ELSE 0 END) AS change_months_from_2005,
 SUM(CASE WHEN m>='2005-01-01' THEN hit ELSE 0 END) AS with_act_from_2005
FROM f;
IF EXISTS (SELECT 1 FROM @r WHERE result='FAIL') THROW 52000, 'S08 check failed', 1;
