-- Additive IEA native fact, preserving physical identity, vintages and exact numeric token.
IF OBJECT_ID(N'wds.iea_ev_observations',N'U') IS NULL
CREATE TABLE wds.iea_ev_observations(
 source_id varchar(64) NOT NULL,
 source_snapshot_sha256 char(64) NOT NULL,
 locator varchar(128) COLLATE Latin1_General_100_BIN2 NOT NULL,
 [format] varchar(8) COLLATE Latin1_General_100_BIN2 NOT NULL,
 edition int NOT NULL,
 section nvarchar(128) COLLATE Latin1_General_100_BIN2 NOT NULL,
 source_page int NULL,
 source_row int NOT NULL,
 source_column int NOT NULL,
 region nvarchar(128) COLLATE Latin1_General_100_BIN2 NOT NULL,
 category nvarchar(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
 parameter nvarchar(96) COLLATE Latin1_General_100_BIN2 NOT NULL,
 mode nvarchar(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
 powertrain nvarchar(96) COLLATE Latin1_General_100_BIN2 NOT NULL,
 [year] int NOT NULL,
 unit nvarchar(96) COLLATE Latin1_General_100_BIN2 NOT NULL,
 aggregate_group nvarchar(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
 original_value nvarchar(128) COLLATE Latin1_General_100_BIN2 NOT NULL,
 [value] decimal(38,23) NULL,
 bbox_json nvarchar(256) COLLATE Latin1_General_100_BIN2 NOT NULL,
 CONSTRAINT PK_iea_ev_observations PRIMARY KEY(source_id,source_snapshot_sha256,locator),
 CONSTRAINT FK_iea_ev_snapshot FOREIGN KEY(source_id,source_snapshot_sha256) REFERENCES wds.source_snapshots(source_id,snapshot_sha256),
 CONSTRAINT CK_iea_ev_native CHECK(source_row>0 AND source_column>0 AND (([format]='PDF' AND source_page>0 AND ISJSON(bbox_json)=1 AND edition IN (2016,2020) AND category='Historical') OR ([format] IN ('CSV','XLSX') AND source_page IS NULL AND bbox_json='' AND edition=2026))),
 CONSTRAINT CK_iea_ev_period CHECK([year]>=2005 AND ((category='Historical' AND [year]<=2025) OR (category IN ('Projection-STEPS','Projection-CPS') AND edition=2026 AND [year]=2035))),
 CONSTRAINT CK_iea_ev_value CHECK(([value] IS NOT NULL AND [value]>=0 AND DATALENGTH(original_value)>0) OR ([value] IS NULL AND DATALENGTH(original_value)=0 AND [format]='PDF'))
);
GO
-- Use one modern format; physical duplicates retained in the base table.
CREATE OR ALTER VIEW wds.v_iea_ev_2026_canonical AS
WITH ranked AS (
 SELECT *,ROW_NUMBER() OVER(PARTITION BY source_id,source_snapshot_sha256,region,category,parameter,mode,powertrain,[year],unit ORDER BY source_row) AS rn
 FROM wds.iea_ev_observations WHERE edition=2026 AND [format]='XLSX'
)
SELECT source_id,source_snapshot_sha256,locator,edition,region,category,parameter,mode,powertrain,[year],unit,aggregate_group,original_value,[value],
 CASE WHEN unit='percent' AND [value]>100 THEN 'share_out_of_range' ELSE '' END AS quality_flag
FROM ranked WHERE rn=1;
GO
CREATE OR ALTER VIEW wds.v_iea_ev_historical AS
SELECT * FROM wds.v_iea_ev_2026_canonical WHERE category='Historical' AND quality_flag='';
GO
CREATE OR ALTER VIEW wds.v_iea_ev_projections AS
SELECT * FROM wds.v_iea_ev_2026_canonical WHERE category IN ('Projection-STEPS','Projection-CPS') AND quality_flag='';
GO
CREATE OR ALTER VIEW wds.v_iea_ev_legacy AS
SELECT source_id,source_snapshot_sha256,locator,edition,section,source_page,region,category,parameter,mode,powertrain,[year],unit,original_value,[value]
FROM wds.iea_ev_observations WHERE [format]='PDF' AND [value] IS NOT NULL;
GO
