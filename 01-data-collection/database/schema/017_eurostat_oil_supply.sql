-- Original official Eurostat nrg_stk_oilm and nrg_ti_oilm entire monthly
-- datasets, preserving every numeric value including all explicit zeros,
-- all countries/partners/products, units, dates, and published status flags.
-- Zeros use lossless consecutive-month run encoding with original value text.
IF SCHEMA_ID(N'wds') IS NULL
  THROW 51701, 'Load 001_provenance.sql before 017_eurostat_oil_supply.sql', 1;

IF OBJECT_ID(N'wds.oil_supply_nonzero',N'U') IS NULL
BEGIN
  CREATE TABLE wds.oil_supply_nonzero (
     source_id VARCHAR(64) NOT NULL,
     source_snapshot_sha256 CHAR(64) NOT NULL,
     dataset_code VARCHAR(16) NOT NULL,
     original_series_key VARCHAR(140) NOT NULL,
     period_start DATE NOT NULL,
     geo_code VARCHAR(16) NOT NULL,
     product_code VARCHAR(24) NOT NULL,
     unit_code VARCHAR(16) NOT NULL,
     stock_flow_code VARCHAR(40) NOT NULL,
     partner_code VARCHAR(24) NOT NULL,
     quantity_thousand_tonnes DECIMAL(30,6) NOT NULL,
     original_numeric_text VARCHAR(40) NOT NULL,
     original_flag VARCHAR(8) NOT NULL,
     original_tsv_row INT NOT NULL,
     CONSTRAINT PK_wds_oil_supply_nonzero PRIMARY KEY
       (dataset_code,original_series_key,period_start),
     CONSTRAINT FK_wds_oil_supply_nonzero_snapshot FOREIGN KEY
       (source_id,source_snapshot_sha256)
       REFERENCES wds.source_snapshots(source_id,snapshot_sha256),
     CONSTRAINT CK_wds_oil_supply_nonzero_dataset CHECK
       (source_id='FUEL_MARKET__OIL_IMPORTS_STOCKS'
        AND dataset_code IN ('nrg_stk_oilm','nrg_ti_oilm')
        AND unit_code='THS_T'
        AND ((dataset_code='nrg_stk_oilm' AND partner_code='')
          OR (dataset_code='nrg_ti_oilm' AND stock_flow_code=''))),
     CONSTRAINT CK_wds_oil_supply_nonzero_orig CHECK
       (quantity_thousand_tonnes<>0 AND original_tsv_row>=2
        AND original_flag IN ('','p'))
  );
  CREATE INDEX IX_wds_oil_supply_nz_geo_month
    ON wds.oil_supply_nonzero(geo_code,period_start,dataset_code,product_code)
    INCLUDE(quantity_thousand_tonnes,stock_flow_code,partner_code);
END;

IF OBJECT_ID(N'wds.oil_supply_zero_runs',N'U') IS NULL
BEGIN
  CREATE TABLE wds.oil_supply_zero_runs (
     source_id VARCHAR(64) NOT NULL,
     source_snapshot_sha256 CHAR(64) NOT NULL,
     dataset_code VARCHAR(16) NOT NULL,
     original_series_key VARCHAR(140) NOT NULL,
     first_period DATE NOT NULL,
     last_period DATE NOT NULL,
     number_of_months INT NOT NULL,
     geo_code VARCHAR(16) NOT NULL,
     product_code VARCHAR(24) NOT NULL,
     unit_code VARCHAR(16) NOT NULL,
     stock_flow_code VARCHAR(40) NOT NULL,
     partner_code VARCHAR(24) NOT NULL,
     original_numeric_text VARCHAR(40) NOT NULL,
     original_flag VARCHAR(8) NOT NULL,
     original_tsv_row INT NOT NULL,
     CONSTRAINT PK_wds_oil_supply_zero_runs PRIMARY KEY
       (dataset_code,original_series_key,first_period),
     CONSTRAINT FK_wds_oil_supply_zero_runs_snapshot FOREIGN KEY
       (source_id,source_snapshot_sha256)
       REFERENCES wds.source_snapshots(source_id,snapshot_sha256),
     CONSTRAINT CK_wds_oil_supply_zero_runs_dataset CHECK
       (source_id='FUEL_MARKET__OIL_IMPORTS_STOCKS'
        AND dataset_code IN ('nrg_stk_oilm','nrg_ti_oilm')
        AND unit_code='THS_T'
        AND ((dataset_code='nrg_stk_oilm' AND partner_code='')
          OR (dataset_code='nrg_ti_oilm' AND stock_flow_code=''))),
     CONSTRAINT CK_wds_oil_supply_zero_runs_time CHECK
       (number_of_months>0 AND number_of_months<=300
        AND original_tsv_row>=2 AND original_flag IN ('','p')
        AND DATEDIFF(MONTH,first_period,last_period)+1=number_of_months)
  );
  CREATE INDEX IX_wds_oil_supply_zero_geo_month
    ON wds.oil_supply_zero_runs(geo_code,dataset_code,first_period,last_period)
    INCLUDE(number_of_months,product_code,stock_flow_code,partner_code);
END;

IF OBJECT_ID(N'wds.oil_supply_month_calendar',N'U') IS NULL
BEGIN
  CREATE TABLE wds.oil_supply_month_calendar (
      dataset_code VARCHAR(16) NOT NULL,
      period_start DATE NOT NULL,
      CONSTRAINT PK_wds_oil_supply_months PRIMARY KEY(dataset_code,period_start),
      CONSTRAINT CK_wds_oil_supply_month_codes CHECK
        (dataset_code IN ('nrg_stk_oilm','nrg_ti_oilm'))
  );
END;
