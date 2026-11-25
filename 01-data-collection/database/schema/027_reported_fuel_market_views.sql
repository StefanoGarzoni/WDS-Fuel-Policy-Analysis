-- Keep independent source series and publication-level evidence; never choose arbitrarily between revisions.
EXEC(N'CREATE OR ALTER VIEW wds.v_reported_fuel_market_series AS
SELECT source_id,series,product,market,service,frequency,period_start,period_end,unit,
       COUNT_BIG(*) AS evidence_count,MIN(value) AS minimum_reported_value,MAX(value) AS maximum_reported_value,
       CASE WHEN MIN(value)=MAX(value) THEN MIN(value) ELSE NULL END AS agreed_value
FROM wds.reported_fuel_market_observations
GROUP BY source_id,series,product,market,service,frequency,period_start,period_end,unit;');
-- Cross-source join only on identical report bytes, calendar period, product and same report family.
-- Not an FX/mass conversion or a full-history margin identity test against all national pump prices.
EXEC(N'CREATE OR ALTER VIEW wds.v_mimit_report_components AS
SELECT q.observation_id AS quote_id,m.observation_id AS margin_id,
       q.source_snapshot_sha256,q.product,q.period_start,q.period_end,
       q.series AS quote_series,m.series AS margin_series,q.value AS cif_med_eur_l,m.value AS gross_margin_eur_l
FROM wds.reported_fuel_market_observations q
JOIN wds.reported_fuel_market_observations m
 ON q.source_snapshot_sha256=m.source_snapshot_sha256 AND q.product=m.product
 AND q.period_start=m.period_start AND q.period_end=m.period_end AND q.frequency=m.frequency
 AND q.service=m.service AND q.unit=m.unit
WHERE q.source_id=''FUEL_MARKET__REFINED_WHOLESALE'' AND m.source_id=''FUEL_MARKET__RETAIL_MARGINS''
  AND ((q.series=''MIMIT_MONTHLY_CIF_MED'' AND m.series=''MIMIT_MONTHLY_THEORETICAL_MARGIN'')
       OR (q.series=''MIMIT_QUARTERLY_CIF_MED'' AND m.series=''MIMIT_QUARTERLY_THEORETICAL_MARGIN''));');
