-- MIMIT national price weighted by eligible observations (not litres sold); one granularity (monthly).
SELECT period_start, fuel_family, SUM(CONVERT(bigint,eligible_count)) AS n_eligible,
       CAST(SUM(CONVERT(decimal(38,0),eligible_sum_milli)) AS float)
          / NULLIF(SUM(CONVERT(bigint,eligible_count)),0) / 1000.0 AS mean_eur_l
FROM wds.fuel_prices_province_monthly
WHERE period_start >= '20190101' AND period_start < '20260101'
  AND price_unit='L' AND is_self=1
  AND ((fuel_family='petrol' AND fuel_label='Benzina') OR (fuel_family='diesel' AND fuel_label='Gasolio'))
GROUP BY period_start, fuel_family;
