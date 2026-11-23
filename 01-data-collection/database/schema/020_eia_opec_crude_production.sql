-- Original EIA International Energy Statistics (EIA, NOT OPEC-published)
-- crude oil INCLUDING lease condensate, all producer/geography and
-- provider-defined aggregates, monthly 1973–2026 and annual 1973–2025.
-- Original value tokens incl '--' missing and 0 preserved, with original
-- immutable bulk source SHA and full original geography group expression.
IF SCHEMA_ID(N'wds') IS NULL
    THROW 52001, 'Install canonical source provenance before production tables', 1;

IF OBJECT_ID(N'wds.oil_production_series',N'U') IS NULL
BEGIN
 CREATE TABLE wds.oil_production_series (
    source_id VARCHAR(64) NOT NULL,
    source_snapshot_sha256 CHAR(64) NOT NULL,
    original_series_id VARCHAR(90) NOT NULL,
    frequency CHAR(1) NOT NULL,
    geo_code VARCHAR(16) NOT NULL,
    original_geography_expression NVARCHAR(4000) NOT NULL,
    original_series_name NVARCHAR(300) NOT NULL,
    original_unit VARCHAR(70) NOT NULL,
    source_series_start VARCHAR(6) NOT NULL,
    source_series_end VARCHAR(6) NOT NULL,
    source_last_updated VARCHAR(45) NOT NULL,
    original_jsonl_line INT NOT NULL,
    CONSTRAINT PK_oil_production_series PRIMARY KEY(source_id,original_series_id),
    CONSTRAINT FK_oil_production_series_snapshots FOREIGN KEY(source_id,source_snapshot_sha256)
      REFERENCES wds.source_snapshots(source_id,snapshot_sha256),
    CONSTRAINT CK_oil_production_series_f CHECK(
       source_id='FUEL_MARKET__OPEC_PRODUCTION'
       AND frequency IN ('A','M')
       AND original_unit='thousand barrels per day'
       AND original_jsonl_line>0)
 );
END;

IF OBJECT_ID(N'wds.oil_production',N'U') IS NULL
BEGIN
 CREATE TABLE wds.oil_production (
    source_id VARCHAR(64) NOT NULL,
    source_snapshot_sha256 CHAR(64) NOT NULL,
    original_series_id VARCHAR(90) NOT NULL,
    frequency CHAR(1) NOT NULL,
    geo_code VARCHAR(16) NOT NULL,
    period_start DATE NOT NULL,
    original_source_period VARCHAR(6) NOT NULL,
    original_value_text VARCHAR(90) NOT NULL,
    source_is_numeric BIT NOT NULL,
    quantity_thousand_bpd_derived DECIMAL(38,18) NULL,
    numeric_derivation_rounded BIT NOT NULL,
    original_jsonl_line INT NOT NULL,
    original_series_cell_index INT NOT NULL,
    CONSTRAINT PK_oil_production PRIMARY KEY(source_id,original_series_id,period_start),
    CONSTRAINT FK_oil_production_series FOREIGN KEY(source_id,original_series_id)
       REFERENCES wds.oil_production_series(source_id,original_series_id),
    CONSTRAINT FK_oil_production_snapshots FOREIGN KEY(source_id,source_snapshot_sha256)
       REFERENCES wds.source_snapshots(source_id,snapshot_sha256),
    CONSTRAINT CK_oil_production_unit_and_null CHECK (
      source_id='FUEL_MARKET__OPEC_PRODUCTION' AND frequency IN ('A','M')
      AND original_jsonl_line>0 AND original_series_cell_index>0
      AND ((source_is_numeric=1 AND quantity_thousand_bpd_derived IS NOT NULL)
        OR (source_is_numeric=0 AND quantity_thousand_bpd_derived IS NULL AND original_value_text='--'))
    )
 );
 CREATE INDEX IX_oil_production_geo_time
    ON wds.oil_production(geo_code,frequency,period_start)
    INCLUDE(quantity_thousand_bpd_derived,source_is_numeric,original_value_text);
END;
