-- Read-only category 4 reuse gate; frozen Category 1 scope only.
-- Execute after 017/018 and the certified Category 1 source load.
SET NOCOUNT ON;
DECLARE @expected TABLE (
 dataset_code varchar(16), source_id varchar(64), snapshot_sha256 char(64),
 unit_code varchar(16), first_period date, last_period date, observations bigint, zero_observations bigint
);
INSERT INTO @expected VALUES
 ('nrg_ti_oilm','FUEL_MARKET__OIL_IMPORTS_STOCKS','c517110aa35957707b66b714f24ffc138976099938bc2c425a8d731e030adf41','THS_T','2008-01-01','2026-10-01',24385642,23339049),
 ('nrg_stk_oilm','FUEL_MARKET__OIL_IMPORTS_STOCKS','8dac7006fe8b52946dafe1dc94822949d01b7d2ac5d6b131b42b47ac5e419e19','THS_T','2013-01-01','2026-10-01',7934613,6042597);
DECLARE @actual TABLE (
 dataset_code varchar(16), source_id varchar(64), snapshot_sha256 char(64),
 unit_code varchar(16), first_period date, last_period date, observations bigint, zero_observations bigint
);
INSERT INTO @actual
SELECT dataset_code,source_id,source_snapshot_sha256,unit_code,
 MIN(period_start),MAX(period_start),COUNT_BIG(*),
 COUNT_BIG(CASE WHEN quantity_thousand_tonnes=0 THEN 1 END)
FROM wds.v_oil_supply_all_observed
GROUP BY dataset_code,source_id,source_snapshot_sha256,unit_code;
IF EXISTS (SELECT * FROM @actual EXCEPT SELECT * FROM @expected)
 OR EXISTS (SELECT * FROM @expected EXCEPT SELECT * FROM @actual)
 THROW 52041,'Category 4 oil reuse scope differs from certified Category 1 snapshot',1;
SELECT * FROM @actual ORDER BY dataset_code;
SELECT 'OIL_CONTROL_REUSE_PASS' AS status;
