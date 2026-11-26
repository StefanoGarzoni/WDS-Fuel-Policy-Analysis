CREATE OR ALTER VIEW wds.v_household_electricity_eur_kwh AS
SELECT source_id,source_snapshot_sha256,geo,period,period_start,consumption,tax,flag,value AS price_eur_kwh
FROM wds.electricity_prices
WHERE frequency='S' AND siec='E7000' AND unit='KWH' AND currency='EUR' AND tax='I_TAX'
 AND period_start>='20070701' AND consumption IN ('KWH_LT1000','KWH1000-2499','KWH2500-4999','KWH5000-14999','KWH_GE15000','TOT_KWH') AND value IS NOT NULL;
