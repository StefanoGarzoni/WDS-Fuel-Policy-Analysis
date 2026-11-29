-- Requires 001_provenance.sql. Native printed observations and approximate chart readings.
IF OBJECT_ID(N'wds.mimit_charging_reports',N'U') IS NULL
CREATE TABLE wds.mimit_charging_reports(
 source_id varchar(64) NOT NULL,
 source_snapshot_sha256 char(64) NOT NULL,
 report_month char(6) COLLATE Latin1_General_100_BIN2 NOT NULL,
 acquisition_kind varchar(48) COLLATE Latin1_General_100_BIN2 NOT NULL,
 archive_sha256 char(64) NOT NULL,
 original_url nvarchar(1000) COLLATE Latin1_General_100_BIN2 NOT NULL,
 retrieval_url nvarchar(1000) COLLATE Latin1_General_100_BIN2 NOT NULL,
 capture_timestamp varchar(14) COLLATE Latin1_General_100_BIN2 NOT NULL,
 pdf_creation_date nvarchar(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
 pages int NOT NULL,
 CONSTRAINT PK_mimit_reports PRIMARY KEY(source_id,source_snapshot_sha256),
 CONSTRAINT FK_mimit_reports_snapshot FOREIGN KEY(source_id,source_snapshot_sha256) REFERENCES wds.source_snapshots(source_id,snapshot_sha256),
 CONSTRAINT CK_mimit_report_month CHECK(TRY_CONVERT(date,report_month+'01',112) IS NOT NULL AND pages>0),
 CONSTRAINT CK_mimit_report_acquisition CHECK((acquisition_kind='official_live' AND capture_timestamp='') OR (acquisition_kind='archived_capture_identity_unverified' AND LEN(capture_timestamp)=14))
);
GO
IF OBJECT_ID(N'wds.mimit_charging_observations',N'U') IS NULL
CREATE TABLE wds.mimit_charging_observations(
 source_id varchar(64) NOT NULL,
 source_snapshot_sha256 char(64) NOT NULL,
 locator varchar(160) COLLATE Latin1_General_100_BIN2 NOT NULL,
 report_month char(6) COLLATE Latin1_General_100_BIN2 NOT NULL,
 observation_month char(6) COLLATE Latin1_General_100_BIN2 NOT NULL,
 page_no int NOT NULL,
 metric varchar(40) COLLATE Latin1_General_100_BIN2 NOT NULL,
 charging_class varchar(24) COLLATE Latin1_General_100_BIN2 NOT NULL,
 operator_group varchar(16) COLLATE Latin1_General_100_BIN2 NOT NULL,
 tariff_basis varchar(32) COLLATE Latin1_General_100_BIN2 NOT NULL,
 unit varchar(24) COLLATE Latin1_General_100_BIN2 NOT NULL,
 method varchar(32) COLLATE Latin1_General_100_BIN2 NOT NULL,
 original_token nvarchar(96) COLLATE Latin1_General_100_BIN2 NOT NULL,
 value decimal(19,6) NOT NULL,
 uncertainty decimal(19,6) NOT NULL,
 quality_flag varchar(48) COLLATE Latin1_General_100_BIN2 NOT NULL,
 source_coordinates nvarchar(1000) COLLATE Latin1_General_100_BIN2 NOT NULL,
 CONSTRAINT PK_mimit_observations PRIMARY KEY(source_id,source_snapshot_sha256,locator),
 CONSTRAINT FK_mimit_observations_report FOREIGN KEY(source_id,source_snapshot_sha256) REFERENCES wds.mimit_charging_reports(source_id,source_snapshot_sha256),
 CONSTRAINT CK_mimit_value CHECK(value>=0 AND uncertainty>=0),
 CONSTRAINT CK_mimit_month CHECK(TRY_CONVERT(date,report_month+'01',112) IS NOT NULL AND TRY_CONVERT(date,observation_month+'01',112) IS NOT NULL AND observation_month<=report_month AND page_no>0),
 CONSTRAINT CK_mimit_method CHECK((method IN ('printed_text','printed_image_label') AND uncertainty=0 AND original_token<>'') OR (method IN ('vector_estimate','raster_estimate') AND uncertainty>0 AND original_token='')),
 CONSTRAINT CK_mimit_coordinates CHECK(ISJSON(source_coordinates)=1)
);
GO
CREATE OR ALTER VIEW wds.v_mimit_charging_exact_prices AS
WITH ranked AS (SELECT *, ROW_NUMBER() OVER(PARTITION BY source_id,observation_month,metric,charging_class,operator_group,tariff_basis,unit ORDER BY report_month DESC,CASE WHEN method='printed_text' THEN 1 ELSE 0 END DESC,locator DESC,source_snapshot_sha256 DESC) AS rn FROM wds.mimit_charging_observations WHERE metric='mean_price' AND method IN ('printed_text','printed_image_label'))
SELECT source_id,source_snapshot_sha256,locator,report_month,observation_month,page_no,metric,charging_class,operator_group,tariff_basis,unit,method,original_token,value,uncertainty,quality_flag,source_coordinates FROM ranked WHERE rn=1;
GO
CREATE OR ALTER VIEW wds.v_mimit_charging_estimates AS
WITH ranked AS (SELECT *, ROW_NUMBER() OVER(PARTITION BY source_id,observation_month,metric,charging_class,operator_group,tariff_basis,unit ORDER BY report_month DESC,locator DESC,source_snapshot_sha256 DESC) AS rn FROM wds.mimit_charging_observations WHERE method IN ('vector_estimate','raster_estimate'))
SELECT source_id,source_snapshot_sha256,locator,report_month,observation_month,page_no,metric,charging_class,operator_group,tariff_basis,unit,method,original_token,value,uncertainty,quality_flag,source_coordinates FROM ranked WHERE rn=1;
GO
CREATE OR ALTER VIEW wds.v_mimit_charging_headlines AS SELECT * FROM wds.mimit_charging_observations WHERE page_no=8 AND method='printed_text';
GO
CREATE OR ALTER VIEW wds.v_mimit_charging_survey AS SELECT * FROM wds.mimit_charging_observations WHERE page_no=2 AND method='printed_text';
