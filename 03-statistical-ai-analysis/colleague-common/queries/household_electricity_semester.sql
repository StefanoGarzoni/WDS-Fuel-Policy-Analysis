-- Eurostat household electricity price, all taxes included, band 2500-4999 kWh/yr (mid band, fixed ex ante), semester.
SELECT geo, period, period_start, price_eur_kwh, consumption, tax, source_snapshot_sha256
FROM wds.v_household_electricity_eur_kwh
WHERE geo IN ('IT','DE','FR','ES') AND consumption='KWH2500-4999' AND tax='I_TAX'
  AND period_start >= '20190101' AND period_start < '20260101';
