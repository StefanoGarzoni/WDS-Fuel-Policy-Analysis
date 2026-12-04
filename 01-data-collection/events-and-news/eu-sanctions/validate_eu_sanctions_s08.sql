-- S08 for EVENTS_AND_NEWS__EU_SANCTIONS: publication-safe reads of events, provisions and regimes; separate times;
-- Brent event alignment and MASE monthly join. One row per check: name, PASS/FAIL. Any FAIL raises at the end.
-- The full Brent and MASE view contents are also compared with values computed from the certified CSVs by the runner.
SET NOCOUNT ON;
DECLARE @s varchar(64) = 'EVENTS_AND_NEWS__EU_SANCTIONS', @b varchar(64) = 'FUEL_MARKET__BRENT_CRUDE', @m varchar(64) = 'MASE_MONTHLY_FUEL_PRICES';
DECLARE @r TABLE (check_name varchar(80), result varchar(4));
DECLARE @d TABLE (d date PRIMARY KEY);  -- every OJ publication date of this source: the as-of dates that matter
INSERT @d SELECT DISTINCT public_known_date FROM wds.policy_events WHERE source_id=@s;

INSERT @r SELECT 'partners_loaded_brent_9132_mase_740',
 IIF((SELECT COUNT(*) FROM wds.oil_market_prices WHERE source_id=@b)=9132
 AND (SELECT COUNT(*) FROM wds.fuel_prices WHERE source_id=@m AND frequency='month')=740,'PASS','FAIL');
-- No leakage, for every publication date d: nothing published on or after d is visible on d-1, and on d exactly the
-- rows published up to d are visible (events, provisions, regimes).
INSERT @r SELECT 'events_known_at_no_leakage_every_date',
 IIF(NOT EXISTS (SELECT 1 FROM @d x CROSS APPLY wds.sanction_events_known_at(DATEADD(day,-1,x.d)) f WHERE f.public_known_date>=x.d)
 AND NOT EXISTS (SELECT 1 FROM @d x WHERE (SELECT COUNT(*) FROM wds.sanction_events_known_at(x.d))
      <>(SELECT COUNT(*) FROM wds.policy_events WHERE source_id=@s AND public_known_date<=x.d)),'PASS','FAIL');
INSERT @r SELECT 'provisions_known_at_no_leakage_every_date',
 IIF(NOT EXISTS (SELECT 1 FROM @d x CROSS APPLY wds.sanction_energy_provisions_known_at(DATEADD(day,-1,x.d)) f WHERE f.public_known_date>=x.d)
 AND NOT EXISTS (SELECT 1 FROM @d x WHERE (SELECT COUNT(*) FROM wds.sanction_energy_provisions_known_at(x.d))
      <>(SELECT COUNT(*) FROM wds.sanction_energy_provisions p JOIN wds.policy_events e ON e.source_id=p.source_id
         AND e.source_snapshot_sha256=p.source_snapshot_sha256 AND e.event_code=p.event_code
         WHERE p.source_id=@s AND e.public_known_date<=x.d)),'PASS','FAIL');
INSERT @r SELECT 'regimes_known_at_no_leakage_every_date',
 IIF(NOT EXISTS (SELECT 1 FROM @d x CROSS APPLY wds.sanction_act_regimes_known_at(DATEADD(day,-1,x.d)) f WHERE f.public_known_date>=x.d)
 AND NOT EXISTS (SELECT 1 FROM @d x WHERE (SELECT COUNT(*) FROM wds.sanction_act_regimes_known_at(x.d))
      <>(SELECT COUNT(*) FROM wds.sanction_act_regimes g JOIN wds.policy_events e ON e.source_id=g.source_id
         AND e.source_snapshot_sha256=g.source_snapshot_sha256 AND e.event_code=g.event_code
         WHERE g.source_id=@s AND e.public_known_date<=x.d)),'PASS','FAIL');
INSERT @r SELECT 'known_at_bounds_0_before_first_307_466_310_at_last',
 IIF((SELECT COUNT(*) FROM wds.sanction_events_known_at((SELECT DATEADD(day,-1,MIN(d)) FROM @d)))=0
 AND (SELECT COUNT(*) FROM wds.sanction_energy_provisions_known_at((SELECT DATEADD(day,-1,MIN(d)) FROM @d)))=0
 AND (SELECT COUNT(*) FROM wds.sanction_act_regimes_known_at((SELECT DATEADD(day,-1,MIN(d)) FROM @d)))=0
 AND (SELECT COUNT(*) FROM wds.sanction_events_known_at((SELECT MAX(d) FROM @d)))=307
 AND (SELECT COUNT(*) FROM wds.sanction_energy_provisions_known_at((SELECT MAX(d) FROM @d)))=466
 AND (SELECT COUNT(*) FROM wds.sanction_act_regimes_known_at((SELECT MAX(d) FROM @d)))=310,'PASS','FAIL');
INSERT @r SELECT 'known_at_returns_only_this_source',
 IIF(NOT EXISTS (SELECT 1 FROM wds.sanction_events_known_at('9999-12-31') WHERE source_id<>@s)
 AND NOT EXISTS (SELECT 1 FROM wds.sanction_energy_provisions_known_at('9999-12-31') WHERE source_id<>@s)
 AND NOT EXISTS (SELECT 1 FROM wds.sanction_act_regimes_known_at('9999-12-31') WHERE source_id<>@s),'PASS','FAIL');
-- EUS-009 / CFSP on adoption: acts in force before publication exist, and none is visible on its effective date.
INSERT @r SELECT 'effective_before_publication_not_visible_on_effective_date',
 IIF((SELECT COUNT(*) FROM wds.policy_events WHERE source_id=@s AND effective_date<public_known_date)>0
 AND NOT EXISTS (SELECT 1 FROM wds.policy_events e CROSS APPLY wds.sanction_events_known_at(e.effective_date) f
      WHERE e.source_id=@s AND e.effective_date<e.public_known_date AND f.event_code=e.event_code),'PASS','FAIL');
-- Times kept separate: act, signature, publication, effective and retrieval columns; application and transition-end
-- dates on provisions. Act date not after publication; retrieval is provenance, after publication.
INSERT @r SELECT 'times_separate_and_ordered',
 IIF((SELECT COUNT(*) FROM sys.columns WHERE object_id=OBJECT_ID('wds.sanction_events_known_at')
      AND name IN ('act_date','signature_date','published_date','effective_date','retrieved_at_utc'))=5
 AND (SELECT COUNT(*) FROM sys.columns WHERE object_id=OBJECT_ID('wds.sanction_energy_provisions_known_at')
      AND name IN ('application_date','transition_end_date','published_date','effective_date'))=4
 AND NOT EXISTS (SELECT 1 FROM wds.sanction_events_known_at('9999-12-31')
      WHERE act_date>published_date OR retrieved_at_utc IS NULL OR CAST(retrieved_at_utc AS date)<published_date),'PASS','FAIL');
-- Brent alignment: one row per act; before strictly earlier, after on or later, each the nearest existing quote.
INSERT @r SELECT 'brent_view_one_row_per_act_nearest_quotes',
 IIF((SELECT COUNT(*) FROM wds.v_sanction_events_brent)=307
 AND NOT EXISTS (SELECT 1 FROM wds.v_sanction_events_brent v WHERE v.brent_last_date_before>=v.published_date
      OR v.brent_first_date_on_or_after<v.published_date
      OR EXISTS (SELECT 1 FROM wds.oil_market_prices o WHERE o.source_id=@b AND o.commodity_code='BRENT_EUROPE'
         AND ((o.observation_date>v.brent_last_date_before AND o.observation_date<v.published_date)
           OR (o.observation_date>=v.published_date AND o.observation_date<v.brent_first_date_on_or_after))))
 AND NOT EXISTS (SELECT 1 FROM wds.v_sanction_events_brent v WHERE IIF(v.brent_last_date_before IS NULL,1,0)
      <>(CASE WHEN v.published_date<=(SELECT MIN(observation_date) FROM wds.oil_market_prices WHERE source_id=@b) THEN 1 ELSE 0 END)
      OR IIF(v.brent_first_date_on_or_after IS NULL,1,0)
      <>(CASE WHEN v.published_date>(SELECT MAX(observation_date) FROM wds.oil_market_prices WHERE source_id=@b) THEN 1 ELSE 0 END)),'PASS','FAIL');
-- MASE monthly join: one row per MASE monthly row; features use publication dates only and never a later one.
INSERT @r SELECT 'mase_view_one_row_per_month_no_leakage',
 IIF((SELECT COUNT(*) FROM wds.v_sanction_monthly_mase)=740
 AND NOT EXISTS (SELECT 1 FROM wds.v_sanction_monthly_mase v WHERE v.last_published_before_month>=v.period_start
      OR v.acts_published_before_month<>(SELECT COUNT(*) FROM wds.policy_events e WHERE e.source_id=@s AND e.public_known_date<v.period_start)),'PASS','FAIL');
SELECT check_name, result FROM @r ORDER BY check_name;
IF EXISTS (SELECT 1 FROM @r WHERE result='FAIL') THROW 53000, 'S08 check failed', 1;
