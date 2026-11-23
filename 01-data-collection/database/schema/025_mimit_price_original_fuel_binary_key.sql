-- Original historical MIMIT price label identity fix.
-- SQL Server default case-insensitive collation treated originally distinct
-- "Benzina speciale" and "Benzina Speciale" as one primary key.
-- A binary SHA-256 of EXACT source NVARCHAR(100) UTF-16 code units distinguishes
-- original case and trailing characters. Original text is NEVER normalized.
-- Run after 001_provenance.sql and 007_station_fuel_prices.sql.
IF OBJECT_ID(N'wds.station_fuel_prices',N'U') IS NULL
    THROW 51025, 'Historical price table must exist before binary source label migration', 1;

IF COL_LENGTH('wds.station_fuel_prices', 'source_fuel_label_sha256') IS NULL
BEGIN
    ALTER TABLE wds.station_fuel_prices
    ADD source_fuel_label_sha256
        AS ISNULL(CONVERT(BINARY(32),HASHBYTES('SHA2_256',CONVERT(VARBINARY(200),source_fuel_label))), CONVERT(BINARY(32),0x00)) PERSISTED;
END;

IF EXISTS (
    SELECT 1 FROM sys.key_constraints
    WHERE parent_object_id=OBJECT_ID(N'wds.station_fuel_prices')
      AND name=N'PK_wds_station_fuel_prices'
)
BEGIN
    ALTER TABLE wds.station_fuel_prices DROP CONSTRAINT PK_wds_station_fuel_prices;
END;

IF NOT EXISTS(
    SELECT 1 FROM sys.key_constraints
    WHERE parent_object_id=OBJECT_ID(N'wds.station_fuel_prices')
      AND name=N'PK_wds_station_fuel_prices_source_binary'
)
BEGIN
    ALTER TABLE wds.station_fuel_prices
    ADD CONSTRAINT PK_wds_station_fuel_prices_source_binary
       PRIMARY KEY (source_id,snapshot_date,station_id,source_fuel_label_sha256,is_self);
END;

IF NOT EXISTS(
 SELECT 1 FROM sys.computed_columns
 WHERE object_id=OBJECT_ID(N'wds.station_fuel_prices')
   AND name=N'source_fuel_label_sha256' AND is_persisted=1 AND max_length=32
)
    THROW 51026,'Original source label binary SHA-256 computed column is missing or incorrectly typed',1;
IF NOT EXISTS(
 SELECT 1 FROM sys.key_constraints
 WHERE parent_object_id=OBJECT_ID(N'wds.station_fuel_prices')
   AND name=N'PK_wds_station_fuel_prices_source_binary'
)
    THROW 51027,'Original source label binary primary key has not been installed',1;
