-- Monthly mean of published spot observations, not calendar-day interpolation.
-- No claim of availability before the month's constituent values were published.
CREATE OR ALTER VIEW wds.v_brent_monthly AS
SELECT p.source_id,
       DATEFROMPARTS(YEAR(p.observation_date), MONTH(p.observation_date), 1) AS period_start,
       p.commodity_code, p.quote_currency, p.quote_unit,
       CAST(AVG(CAST(p.price_per_unit AS DECIMAL(20,8))) AS DECIMAL(20,8))
          AS avg_brent_usd_per_barrel,
       COUNT(*) AS observed_quote_days
FROM wds.oil_market_prices AS p
WHERE p.source_id='FUEL_MARKET__BRENT_CRUDE'
  AND p.commodity_code='BRENT_EUROPE'
  AND p.quote_currency='USD'
  AND p.quote_unit='USD/BBL'
GROUP BY p.source_id,
       DATEFROMPARTS(YEAR(p.observation_date), MONTH(p.observation_date), 1),
       p.commodity_code,p.quote_currency,p.quote_unit;
