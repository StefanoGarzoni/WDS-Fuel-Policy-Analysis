CREATE OR ALTER VIEW wds.v_nonhousehold_electricity_eur_kwh AS
SELECT source_id,source_snapshot_sha256,geo,period,consumption,tax,flag,value AS price_eur_kwh
FROM wds.electricity_nonhousehold_prices
WHERE frequency='S' AND siec='E7000' AND unit='KWH' AND currency='EUR' AND period>='2007-S2' AND value IS NOT NULL
AND consumption IN ('MWH_LT20','MWH20-499','MWH500-1999','MWH2000-19999','MWH20000-69999','MWH70000-149999','MWH_GE150000','TOT_KWH');
GO
CREATE OR ALTER VIEW wds.v_electricity_components_eur AS
SELECT source_id,source_snapshot_sha256,CASE source_id WHEN 'ELECTRIC_MOBILITY__ELEC_204_C' THEN 'household' WHEN 'ELECTRIC_MOBILITY__ELEC_205_C' THEN 'non_household' END AS consumer_class,geo,period,consumption,component,flag,value
FROM wds.electricity_price_components
WHERE frequency='A' AND currency='EUR' AND value IS NOT NULL AND source_id IN ('ELECTRIC_MOBILITY__ELEC_204_C','ELECTRIC_MOBILITY__ELEC_205_C');
