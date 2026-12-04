-- DESIGN DRAFT ONLY. Not a numbered migration. Never apply to the existing B01-B06 database.
-- Requires canonical 001_provenance.sql. R9 SISEN + Istat selected scope; full assembly and real SQL Server 2022 validation pending.
SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
GO
IF OBJECT_ID(N'wds.fuel_demand',N'U') IS NULL
BEGIN
 CREATE TABLE wds.fuel_demand (
  source_id VARCHAR(64) NOT NULL,
  observation_key CHAR(64) NOT NULL,
  fact_value_id CHAR(64) NOT NULL,
  family VARCHAR(48) NOT NULL,
  reference_start DATE NOT NULL,
  reference_end DATE NOT NULL,
  grain VARCHAR(16) NOT NULL,
  geo_level VARCHAR(24) NOT NULL,
  geo_code NVARCHAR(128) COLLATE Latin1_General_100_BIN2 NOT NULL,
  geo_name NVARCHAR(128) COLLATE Latin1_General_100_BIN2 NOT NULL,
  product_code NVARCHAR(128) COLLATE Latin1_General_100_BIN2 NOT NULL,
  product_label NVARCHAR(256) COLLATE Latin1_General_100_BIN2 NOT NULL,
  channel NVARCHAR(128) COLLATE Latin1_General_100_BIN2 NOT NULL,
  source_unit VARCHAR(20) NOT NULL,
  cell_state VARCHAR(16) NOT NULL,
  [value] VARCHAR(80) COLLATE Latin1_General_100_BIN2 NOT NULL,
  value_scale SMALLINT NULL,
  CONSTRAINT PK_wds_fuel_demand PRIMARY KEY(source_id,fact_value_id),
  CONSTRAINT UQ_wds_fuel_demand_scope_value UNIQUE(source_id,observation_key,fact_value_id),
  CONSTRAINT FK_wds_fuel_demand_source FOREIGN KEY(source_id) REFERENCES wds.data_sources(source_id),
  CONSTRAINT CK_wds_fuel_demand_sha CHECK(observation_key COLLATE Latin1_General_BIN2 NOT LIKE '%[^0-9a-f]%' AND fact_value_id COLLATE Latin1_General_BIN2 NOT LIKE '%[^0-9a-f]%' AND LEN(observation_key)=64 AND LEN(fact_value_id)=64),
  CONSTRAINT CK_wds_fuel_demand_period CHECK(reference_start<=reference_end AND grain IN ('month','ytd','quarter','annual','interval')),
  CONSTRAINT CK_wds_fuel_demand_unit CHECK(source_unit IN ('T','THS_T','KTOE','MTOE','UNSPECIFIED')),
  CONSTRAINT CK_wds_fuel_demand_state CHECK(
    (cell_state='numeric' AND LEN([value])>0 AND value_scale IS NOT NULL AND value_scale BETWEEN 0 AND 38
      AND [value] NOT LIKE '%[^0-9.-]%'
      AND value_scale=CASE WHEN CHARINDEX('.',[value])>0 THEN LEN([value])-CHARINDEX('.',[value]) ELSE 0 END
      AND TRY_CONVERT(decimal(38,18),[value]) IS NOT NULL)
    OR (cell_state IN ('blank','non_numeric') AND [value]='' AND value_scale IS NULL))
 );
END;
GO
IF OBJECT_ID(N'wds.fuel_demand_evidence',N'U') IS NULL
BEGIN
 CREATE TABLE wds.fuel_demand_evidence (
  evidence_id BIGINT IDENTITY(1,1) NOT NULL PRIMARY KEY,
  source_id VARCHAR(64) NOT NULL,
  fact_value_id CHAR(64) NOT NULL,
  snapshot_sha256 CHAR(64) NOT NULL,
  locator_kind VARCHAR(16) NOT NULL,
  sheet_index INT NULL,
  sheet_name NVARCHAR(128) COLLATE Latin1_General_100_BIN2 NULL,
  row_no INT NULL,
  column_no INT NULL,
  page INT NULL,
  bbox VARCHAR(128) COLLATE Latin1_General_100_BIN2 NULL,
  revision VARCHAR(24) NOT NULL,
  evidence_role VARCHAR(48) NOT NULL,
  original_token NVARCHAR(256) COLLATE Latin1_General_100_BIN2 NOT NULL,
  unit_basis VARCHAR(48) NOT NULL,
  quality_flag VARCHAR(128) NOT NULL,
  CONSTRAINT FK_wds_fuel_demand_evidence_fact FOREIGN KEY(source_id,fact_value_id) REFERENCES wds.fuel_demand(source_id,fact_value_id),
  CONSTRAINT FK_wds_fuel_demand_evidence_snapshot FOREIGN KEY(source_id,snapshot_sha256) REFERENCES wds.source_snapshots(source_id,snapshot_sha256),
  CONSTRAINT CK_wds_fuel_demand_evidence_locator CHECK(
    (locator_kind IN ('spreadsheet','html') AND sheet_index IS NOT NULL AND sheet_index>=1 AND sheet_name IS NOT NULL
      AND row_no IS NOT NULL AND row_no>=1 AND column_no IS NOT NULL AND column_no>=1 AND page IS NULL AND bbox IS NULL)
    OR (locator_kind='pdf' AND sheet_index IS NULL AND sheet_name IS NULL AND row_no IS NULL AND column_no IS NULL
      AND page IS NOT NULL AND page>=1 AND bbox IS NOT NULL AND LEN(bbox)>0)),
  CONSTRAINT CK_wds_fuel_demand_evidence_revision CHECK(revision IN ('definitive','preliminary','unspecified'))
 );
 CREATE UNIQUE INDEX UX_wds_fuel_demand_evidence_matrix ON wds.fuel_demand_evidence(source_id,snapshot_sha256,locator_kind,sheet_index,row_no,column_no) WHERE page IS NULL;
 CREATE UNIQUE INDEX UX_wds_fuel_demand_evidence_pdf ON wds.fuel_demand_evidence(source_id,snapshot_sha256,page,bbox) WHERE page IS NOT NULL;
 CREATE INDEX IX_wds_fuel_demand_evidence_fact ON wds.fuel_demand_evidence(source_id,fact_value_id) INCLUDE(revision,quality_flag);
END;
GO
IF OBJECT_ID(N'wds.fuel_demand_decisions',N'U') IS NULL
BEGIN
 CREATE TABLE wds.fuel_demand_decisions (
  source_id VARCHAR(64) NOT NULL,
  observation_key CHAR(64) NOT NULL,
  selected_fact_id CHAR(64) NULL,
  decision VARCHAR(80) NOT NULL,
  CONSTRAINT PK_wds_fuel_demand_decisions PRIMARY KEY(source_id,observation_key),
  CONSTRAINT FK_wds_fuel_demand_decisions_source FOREIGN KEY(source_id) REFERENCES wds.data_sources(source_id),
  CONSTRAINT FK_wds_fuel_demand_decisions_selected FOREIGN KEY(source_id,observation_key,selected_fact_id) REFERENCES wds.fuel_demand(source_id,observation_key,fact_value_id),
  CONSTRAINT CK_wds_fuel_demand_decisions_status CHECK(
    (decision='prefer_explicit_definitive_within_native_scope' AND selected_fact_id IS NOT NULL)
    OR (decision IN ('unresolved_same_definitive_status_no_winner','mixed_preliminary_numeric_definitive_blank','legacy_mixed_state_preserve_both') AND selected_fact_id IS NULL))
 );
 -- For NULL winner decisions, the loader must also verify existence of the native observation key.
END;
GO
IF OBJECT_ID(N'wds.fuel_demand_core_map',N'U') IS NULL
BEGIN
 CREATE TABLE wds.fuel_demand_core_map (
  source_id VARCHAR(64) NOT NULL,
  [month] DATE NOT NULL,
  product VARCHAR(48) NOT NULL,
  family VARCHAR(48) NOT NULL,
  fact_value_id CHAR(64) NOT NULL,
  unit VARCHAR(20) NOT NULL,
  conversion_multiplier INT NOT NULL,
  series_role VARCHAR(48) NOT NULL,
  CONSTRAINT PK_wds_fuel_demand_core_map PRIMARY KEY(source_id,[month],product,family),
  CONSTRAINT UQ_wds_fuel_demand_core_map_fact UNIQUE(source_id,fact_value_id),
  CONSTRAINT FK_wds_fuel_demand_core_map_fact FOREIGN KEY(source_id,fact_value_id) REFERENCES wds.fuel_demand(source_id,fact_value_id),
  CONSTRAINT CK_wds_fuel_demand_core_map CHECK(DAY([month])=1 AND (
    (family='annual_consumption' AND product IN ('petrol_auto_total','diesel_motors','lpg_autotrazione') AND unit='THS_T' AND conversion_multiplier=1000 AND series_role='definitive_annual_workbook')
    OR (family='bulletin_tab9' AND product IN ('petrol_unleaded','diesel_motors','lpg_autotrazione') AND unit='T' AND conversion_multiplier=1 AND series_role='tab9_internal_market_reported')
    OR (family='preliminary_consumption' AND product IN ('petrol_auto_total','diesel_motors','lpg_autotrazione') AND unit='THS_T' AND conversion_multiplier=1000 AND series_role='preliminary_monthly_workbook')))
 );
END;
GO
CREATE OR ALTER VIEW wds.v_fuel_demand_native_resolved AS
WITH scope_counts AS (
 SELECT source_id,observation_key,COUNT_BIG(*) AS candidate_count
 FROM wds.fuel_demand GROUP BY source_id,observation_key
)
SELECT f.*,CASE WHEN f.value_scale<=18 THEN TRY_CONVERT(decimal(38,18),f.[value]) END AS value_decimal_exact,
       COALESCE(d.decision,'single_numeric_candidate') AS selection_basis
FROM wds.fuel_demand f
JOIN scope_counts c ON c.source_id=f.source_id AND c.observation_key=f.observation_key
LEFT JOIN wds.fuel_demand_decisions d ON d.source_id=f.source_id AND d.observation_key=f.observation_key
WHERE f.cell_state='numeric' AND f.source_unit<>'UNSPECIFIED'
 AND ((d.observation_key IS NULL AND c.candidate_count=1) OR d.selected_fact_id=f.fact_value_id)
 AND EXISTS (SELECT 1 FROM wds.fuel_demand_evidence e WHERE e.source_id=f.source_id AND e.fact_value_id=f.fact_value_id)
 AND NOT EXISTS (SELECT 1 FROM wds.fuel_demand_evidence e WHERE e.source_id=f.source_id AND e.fact_value_id=f.fact_value_id AND e.quality_flag<>'');
GO
CREATE OR ALTER VIEW wds.v_fuel_demand_core_monthly AS
SELECT c.source_id,c.[month],c.product,c.family,c.series_role,c.fact_value_id,
       f.source_unit,f.[value] AS original_value_text,
       CASE WHEN f.value_scale<=6 THEN TRY_CONVERT(decimal(28,6),f.[value])*CONVERT(decimal(4,0),c.conversion_multiplier) END AS value_tonnes,
       f.selection_basis
FROM wds.fuel_demand_core_map c
JOIN wds.v_fuel_demand_native_resolved f ON f.source_id=c.source_id AND f.fact_value_id=c.fact_value_id
WHERE f.family=c.family AND f.source_unit=c.unit AND f.reference_start=c.[month] AND f.grain='month' AND f.geo_level='country' AND f.geo_code='IT' AND f.value_scale<=6;
GO
