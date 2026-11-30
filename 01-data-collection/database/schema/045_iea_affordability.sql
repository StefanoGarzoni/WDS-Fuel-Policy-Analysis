-- Additive IEA affordability: reuse annual native fact 043; isolate trend-only views.
CREATE OR ALTER VIEW wds.v_iea_ev_2026_canonical AS
WITH ranked AS (
 SELECT *,ROW_NUMBER() OVER(PARTITION BY source_id,source_snapshot_sha256,region,category,parameter,mode,powertrain,[year],unit ORDER BY source_row) AS rn
 FROM wds.iea_ev_observations WHERE source_id='ELECTRIC_MOBILITY__GLOBAL_EV_TRENDS' AND edition=2026 AND [format]='XLSX'
)
SELECT source_id,source_snapshot_sha256,locator,edition,region,category,parameter,mode,powertrain,[year],unit,aggregate_group,original_value,[value],
 CASE WHEN unit='percent' AND [value]>100 THEN 'share_out_of_range' ELSE '' END AS quality_flag
FROM ranked WHERE rn=1;
GO
CREATE OR ALTER VIEW wds.v_iea_ev_legacy AS
SELECT source_id,source_snapshot_sha256,locator,edition,section,source_page,region,category,parameter,mode,powertrain,[year],unit,original_value,[value]
FROM wds.iea_ev_observations WHERE source_id='ELECTRIC_MOBILITY__GLOBAL_EV_TRENDS' AND [format]='PDF' AND [value] IS NOT NULL;
GO
IF OBJECT_ID(N'wds.iea_chart_documents',N'U') IS NULL
CREATE TABLE wds.iea_chart_documents(
 source_id varchar(64) NOT NULL,
 source_snapshot_sha256 char(64) NOT NULL,
 chart_id nvarchar(256) COLLATE Latin1_General_100_BIN2 NOT NULL,
 title nvarchar(512) COLLATE Latin1_General_100_BIN2 NOT NULL,
 source_url nvarchar(1000) NOT NULL,
 unit_label nvarchar(256) COLLATE Latin1_General_100_BIN2 NOT NULL,
 credit nvarchar(1000) COLLATE Latin1_General_100_BIN2 NOT NULL,
 credit_url nvarchar(1000) NOT NULL,
 attributes_json nvarchar(max) COLLATE Latin1_General_100_BIN2 NOT NULL,
 native_csv nvarchar(max) COLLATE Latin1_General_100_BIN2 NOT NULL,
 native_options nvarchar(max) COLLATE Latin1_General_100_BIN2 NOT NULL,
 CONSTRAINT PK_iea_chart_documents PRIMARY KEY(source_id,source_snapshot_sha256),
 CONSTRAINT FK_iea_chart_snapshot FOREIGN KEY(source_id,source_snapshot_sha256) REFERENCES wds.source_snapshots(source_id,snapshot_sha256),
 CONSTRAINT CK_iea_chart_attributes CHECK(ISJSON(attributes_json)=1)
);
IF OBJECT_ID(N'wds.iea_chart_observations',N'U') IS NULL
CREATE TABLE wds.iea_chart_observations(
 source_id varchar(64) NOT NULL,
 source_snapshot_sha256 char(64) NOT NULL,
 representation varchar(8) COLLATE Latin1_General_100_BIN2 NOT NULL,
 source_row int NOT NULL,
 source_column int NOT NULL,
 component varchar(16) COLLATE Latin1_General_100_BIN2 NOT NULL,
 row_label nvarchar(512) COLLATE Latin1_General_100_BIN2 NOT NULL,
 series_label nvarchar(512) COLLATE Latin1_General_100_BIN2 NOT NULL,
 axis_index int NOT NULL,
 axis_title nvarchar(512) COLLATE Latin1_General_100_BIN2 NOT NULL,
 panel_label nvarchar(512) COLLATE Latin1_General_100_BIN2 NOT NULL,
 period_label nvarchar(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
 time_status varchar(16) COLLATE Latin1_General_100_BIN2 NOT NULL,
 state varchar(20) COLLATE Latin1_General_100_BIN2 NOT NULL,
 original_token nvarchar(512) COLLATE Latin1_General_100_BIN2 NOT NULL,
 [value] decimal(38,23) NULL,
 point_json nvarchar(max) COLLATE Latin1_General_100_BIN2 NOT NULL,
 CONSTRAINT PK_iea_chart_observations PRIMARY KEY(source_id,source_snapshot_sha256,representation,source_row,source_column,component),
 CONSTRAINT FK_iea_chart_document FOREIGN KEY(source_id,source_snapshot_sha256) REFERENCES wds.iea_chart_documents(source_id,source_snapshot_sha256),
 CONSTRAINT CK_iea_chart_coordinate CHECK(source_row>0 AND source_column>0 AND axis_index>=0 AND ((representation='CSV' AND component='value' AND point_json='') OR (representation='OPTIONS' AND component IN ('y','low','q1','median','q3','high') AND ISJSON(point_json)=1))),
 CONSTRAINT CK_iea_chart_state CHECK((state='numeric' AND [value] IS NOT NULL AND DATALENGTH(original_token)>0) OR (state IN ('blank','explicit_null','ragged_absent','text') AND [value] IS NULL)),
 CONSTRAINT CK_iea_chart_time CHECK(time_status IN ('unspecified','historical','announced','available'))
);
GO
-- Workbook is canonical for prices; API supplies the separate price-sample sales parameter.
-- Native unit remains blank. Price unit follows the workbook's explicit definitions only.
CREATE OR ALTER VIEW wds.v_iea_affordability_annual AS
SELECT source_id,source_snapshot_sha256,locator,[format],edition,region,category,parameter,mode,powertrain,[year],unit,aggregate_group,original_value,[value],
 CASE WHEN parameter='sales-historical-price-data' THEN 'source unit unspecified' ELSE 'USD (2025)' END AS interpreted_unit,
 CASE WHEN region='' THEN 'unknown_geography' ELSE '' END AS quality_flag
FROM wds.iea_ev_observations
WHERE source_id='ELECTRIC_MOBILITY__VEHICLE_AFFORDABILITY' AND category='Historical' AND
 (([format]='XLSX' AND parameter IN ('price_p0_2025USD','price_p25_2025USD','price_p50_2025USD','price_p75_2025USD','price_p95_2025USD','price_p100_2025USD','price_mean_2025USD')) OR ([format]='CSV' AND parameter='sales-historical-price-data'));
GO
CREATE OR ALTER VIEW wds.v_iea_affordability_price_means AS
SELECT * FROM wds.v_iea_affordability_annual WHERE parameter='price_mean_2025USD' AND quality_flag='';
GO
-- Native chart positions, not a harmonized panel. Mixed axes and announcement flags remain visible.
CREATE OR ALTER VIEW wds.v_iea_chart_numeric_positions AS
SELECT o.*,d.chart_id,d.title,d.unit_label,d.source_url
FROM wds.iea_chart_observations o JOIN wds.iea_chart_documents d ON d.source_id=o.source_id AND d.source_snapshot_sha256=o.source_snapshot_sha256
WHERE o.state='numeric';
GO
