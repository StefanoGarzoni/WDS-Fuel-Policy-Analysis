-- Only same-date official ECB EUR/USD fixes; no back/forward fill or invented EUR prices.
-- Original Brent observations before the euro, or when an ECB fixing is absent,
-- stay present with NULL EUR conversions.
CREATE OR ALTER VIEW wds.v_brent_eur_daily AS
SELECT p.source_id, p.source_snapshot_sha256,
       p.observation_date, p.commodity_code,
       p.source_quote_text, p.price_per_unit AS brent_usd_per_barrel,
       fx.source_snapshot_sha256 AS ecb_snapshot_sha256,
       fx.usd_per_eur,
       CASE WHEN fx.usd_per_eur IS NOT NULL
            THEN CAST(p.price_per_unit / fx.usd_per_eur AS DECIMAL(20,8))
            ELSE CAST(NULL AS DECIMAL(20,8))
       END AS brent_eur_per_barrel
FROM wds.oil_market_prices AS p
LEFT JOIN wds.exchange_rates AS fx
  ON fx.quote_date=p.observation_date
 AND fx.source_id='FUEL_MARKET__ECB_FX'
 AND fx.base_currency='EUR'
 AND fx.quote_currency='USD'
WHERE p.source_id='FUEL_MARKET__BRENT_CRUDE'
  AND p.commodity_code='BRENT_EUROPE'
  AND p.quote_currency='USD'
  AND p.quote_unit='USD/BBL';
