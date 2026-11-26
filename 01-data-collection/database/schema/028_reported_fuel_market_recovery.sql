-- Additive extension: existing certified 026 records remain unchanged.
IF OBJECT_ID(N'wds.reported_fuel_market_observations',N'U') IS NULL THROW 52801, 'Initialize 001 and 026 first',1;
IF OBJECT_ID(N'wds.reported_fuel_market_recovery_observations',N'U') IS NULL
BEGIN
 CREATE TABLE wds.reported_fuel_market_recovery_observations (
  observation_id CHAR(64) NOT NULL PRIMARY KEY,
  source_id VARCHAR(64) NOT NULL,
  source_snapshot_sha256 CHAR(64) NOT NULL,
  source_archive_sha256 CHAR(64) NOT NULL,
  dataset VARCHAR(12) NOT NULL,
  series VARCHAR(80) COLLATE Latin1_General_100_BIN2 NOT NULL,
  product VARCHAR(24) COLLATE Latin1_General_100_BIN2 NOT NULL,
  market NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
  service VARCHAR(24) COLLATE Latin1_General_100_BIN2 NOT NULL,
  network NVARCHAR(100) COLLATE Latin1_General_100_BIN2 NOT NULL,
  measure_basis NVARCHAR(200) COLLATE Latin1_General_100_BIN2 NOT NULL,
  delivery_basis NVARCHAR(100) COLLATE Latin1_General_100_BIN2 NOT NULL,
  frequency VARCHAR(12) COLLATE Latin1_General_100_BIN2 NOT NULL,
  period_start DATE NOT NULL,
  period_end DATE NOT NULL,
  unit VARCHAR(24) COLLATE Latin1_General_100_BIN2 NOT NULL,
  value DECIMAL(19,6) NOT NULL,
  original_unit VARCHAR(24) COLLATE Latin1_General_100_BIN2 NOT NULL,
  original_text NVARCHAR(40) NOT NULL,
  original_label NVARCHAR(200) NOT NULL,
  source_path NVARCHAR(500) NOT NULL,
  source_url NVARCHAR(2000) NOT NULL,
  report_label NVARCHAR(200) NOT NULL,
  publication_vintage NVARCHAR(200) NOT NULL,
  pdf_page INT NOT NULL,
  locator NVARCHAR(150) NOT NULL,
  CONSTRAINT FK_wds_recovery_snapshot FOREIGN KEY(source_id,source_snapshot_sha256) REFERENCES wds.source_snapshots(source_id,snapshot_sha256),
  CONSTRAINT UQ_wds_recovery_cell UNIQUE(source_snapshot_sha256,pdf_page,locator),
  CONSTRAINT CK_wds_recovery_source CHECK ((source_id='FUEL_MARKET__REFINED_WHOLESALE' AND dataset='wholesale' AND value>0) OR (source_id='FUEL_MARKET__RETAIL_MARGINS' AND dataset='margin' AND value>=0)),
  CONSTRAINT CK_wds_recovery_product CHECK(product IN ('petrol','diesel','gasoil')),
  CONSTRAINT CK_wds_recovery_unit CHECK(unit IN ('EUR/L','USD/t','USD/bbl') AND (original_unit COLLATE Latin1_General_100_BIN2=unit COLLATE Latin1_General_100_BIN2 OR (original_unit='EUR/klt' AND unit='EUR/L'))),
  CONSTRAINT CK_wds_recovery_frequency CHECK(frequency IN ('M','Y','Q','PARTIAL_Y')),
  CONSTRAINT CK_wds_recovery_period CHECK(period_start<=period_end AND pdf_page>0),
  CONSTRAINT CK_wds_recovery_hashes CHECK(LEN(observation_id)=64 AND observation_id COLLATE Latin1_General_100_BIN2 NOT LIKE '%[^0-9a-f]%' AND LEN(source_archive_sha256)=64 AND source_archive_sha256 COLLATE Latin1_General_100_BIN2 NOT LIKE '%[^0-9a-f]%')
 );
 CREATE INDEX IX_wds_recovery_series ON wds.reported_fuel_market_recovery_observations(source_id,series,product,period_start,period_end,unit);
END;
