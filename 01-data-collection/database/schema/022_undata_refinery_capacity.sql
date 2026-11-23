-- United Nations Statistics Division / UNdata EDATA original export.
-- "Crude petroleum - refinery capacity", Metric tons,  thousand, 1990–2024.
-- One original country/area x year. Do NOT invent ISO codes, refinery
-- count/site locations or interpret annual capacity as actual throughput.
IF SCHEMA_ID(N'wds') IS NULL
 THROW 52200, 'Source provenance must be installed before refinery DDL', 1;

IF OBJECT_ID(N'wds.refinery_capacity',N'U') IS NULL
BEGIN
 CREATE TABLE wds.refinery_capacity (
  source_id VARCHAR(64) NOT NULL,
  source_snapshot_sha256 CHAR(64) NOT NULL,
  original_member_sha256 CHAR(64) NOT NULL,
  original_csv_member NVARCHAR(150) NOT NULL,
  original_csv_row INT NOT NULL,
  country_or_area_original NVARCHAR(250) NOT NULL,
  original_transaction NVARCHAR(110) NOT NULL,
  [year] SMALLINT NOT NULL,
  unit_original NVARCHAR(90) NOT NULL,
  quantity_original_text NVARCHAR(100) NOT NULL,
  capacity_thousand_metric_tonnes_derived DECIMAL(38,12) NOT NULL,
  derived_decimal_rounded BIT NOT NULL,
  quantity_footnote_1 NVARCHAR(120) NOT NULL,
  quantity_footnote_2 NVARCHAR(120) NOT NULL,
  estimated_source_flag BIT NOT NULL,
  CONSTRAINT PK_wds_refinery_capacity PRIMARY KEY
   (source_id,country_or_area_original,[year]),
  CONSTRAINT FK_wds_refinery_capacity_snapshots FOREIGN KEY
   (source_id,source_snapshot_sha256)
   REFERENCES wds.source_snapshots(source_id,snapshot_sha256),
  CONSTRAINT CK_wds_refinery_source_guard CHECK(
   source_id='FUEL_MARKET__REFINERY_CAPACITY'
   AND original_transaction='Crude petroleum - refinery capacity'
   AND unit_original='Metric tons,  thousand'
   AND [year] BETWEEN 1990 AND 2024
   AND original_csv_row>=2
   AND derived_decimal_rounded IN (0,1)
   AND estimated_source_flag IN (0,1)
  ),
  CONSTRAINT CK_wds_refinery_estimate_flags CHECK (
    (estimated_source_flag=1 AND (quantity_footnote_1='1' OR quantity_footnote_2='1'))
    OR (estimated_source_flag=0 AND quantity_footnote_1<>'1' AND quantity_footnote_2<>'1')
  )
 );
 CREATE INDEX IX_wds_refinery_capacity_time ON wds.refinery_capacity([year],country_or_area_original)
  INCLUDE(capacity_thousand_metric_tonnes_derived,estimated_source_flag);
END;
