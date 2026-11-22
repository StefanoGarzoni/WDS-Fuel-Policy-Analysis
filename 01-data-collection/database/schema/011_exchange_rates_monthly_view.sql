-- Analytical monthly ECB reference-rate aggregates (not intramonth known-at-origin).
-- One row per available quote month; days without an ECB fixing are never imputed.
CREATE OR ALTER VIEW wds.v_exchange_rates_monthly AS
SELECT source_id,
       DATEFROMPARTS(YEAR(quote_date), MONTH(quote_date), 1) AS period_start,
       base_currency, quote_currency,
       CAST(AVG(usd_per_eur) AS DECIMAL(18,10)) AS avg_usd_per_eur,
       CAST(AVG(eur_per_usd) AS DECIMAL(22,14)) AS avg_eur_per_usd,
       COUNT(*) AS observed_trading_days
FROM wds.exchange_rates
GROUP BY source_id, DATEFROMPARTS(YEAR(quote_date), MONTH(quote_date), 1),
         base_currency, quote_currency;
