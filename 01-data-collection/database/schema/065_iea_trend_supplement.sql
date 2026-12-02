-- Additive post-S09 IEA supplement. 043/045 remain untouched.
-- Source-native documents and physical values; no cross-chart or cross-vintage aggregation.
IF OBJECT_ID(N'wds.iea_trend_supplement_documents',N'U') IS NULL
CREATE TABLE wds.iea_trend_supplement_documents(
 source_id varchar(64) NOT NULL,
 source_snapshot_sha256 char(64) NOT NULL,
 document_kind varchar(16) NOT NULL,
 title nvarchar(512) COLLATE Latin1_General_100_BIN2 NOT NULL,
 source_url nvarchar(1000) COLLATE Latin1_General_100_BIN2 NOT NULL,
 scope varchar(32) NOT NULL,
 edition int NULL,
 metadata_json nvarchar(max) COLLATE Latin1_General_100_BIN2 NOT NULL,
 CONSTRAINT PK_iea_trend_supp_doc PRIMARY KEY(source_id,source_snapshot_sha256),
 CONSTRAINT FK_iea_trend_supp_doc_snapshot FOREIGN KEY(source_id,source_snapshot_sha256) REFERENCES wds.source_snapshots(source_id,snapshot_sha256),
 CONSTRAINT CK_iea_trend_supp_doc_source CHECK(source_id='ELECTRIC_MOBILITY__GLOBAL_EV_TRENDS'),
 CONSTRAINT CK_iea_trend_supp_doc_kind CHECK((document_kind='chart' AND edition IS NULL AND scope IN ('trend_native_chart','cross_category_reference')) OR (document_kind='workbook' AND edition=2025 AND scope='trend') OR (document_kind='pdf' AND edition IN (2013,2017,2018,2019,2025,2026) AND scope IN ('trend','model_assumption','trend_periodic'))),
 CONSTRAINT CK_iea_trend_supp_doc_json CHECK(ISJSON(metadata_json)=1)
);
GO
IF OBJECT_ID(N'wds.iea_trend_supplement_cells',N'U') IS NULL
CREATE TABLE wds.iea_trend_supplement_cells(
 source_id varchar(64) NOT NULL,
 source_snapshot_sha256 char(64) NOT NULL,
 locator varchar(128) COLLATE Latin1_General_100_BIN2 NOT NULL,
 representation varchar(20) COLLATE Latin1_General_100_BIN2 NOT NULL,
 edition int NULL,
 observation_year int NULL,
 region nvarchar(128) COLLATE Latin1_General_100_BIN2 NOT NULL,
 category nvarchar(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
 parameter nvarchar(128) COLLATE Latin1_General_100_BIN2 NOT NULL,
 mode nvarchar(128) COLLATE Latin1_General_100_BIN2 NOT NULL,
 powertrain nvarchar(128) COLLATE Latin1_General_100_BIN2 NOT NULL,
 unit nvarchar(128) COLLATE Latin1_General_100_BIN2 NOT NULL,
 row_label nvarchar(512) COLLATE Latin1_General_100_BIN2 NOT NULL,
 series_label nvarchar(512) COLLATE Latin1_General_100_BIN2 NOT NULL,
 original_token nvarchar(512) COLLATE Latin1_General_100_BIN2 NOT NULL,
 cell_state varchar(24) COLLATE Latin1_General_100_BIN2 NOT NULL,
 [value] decimal(38,23) NULL,
 context_json nvarchar(max) COLLATE Latin1_General_100_BIN2 NOT NULL,
 CONSTRAINT PK_iea_trend_supp_cell PRIMARY KEY(source_id,source_snapshot_sha256,locator),
 CONSTRAINT FK_iea_trend_supp_cell_document FOREIGN KEY(source_id,source_snapshot_sha256) REFERENCES wds.iea_trend_supplement_documents(source_id,source_snapshot_sha256),
 CONSTRAINT CK_iea_trend_supp_cell_json CHECK(ISJSON(context_json)=1),
 CONSTRAINT CK_iea_trend_supp_cell_state CHECK((cell_state='numeric' AND [value] IS NOT NULL AND DATALENGTH(original_token)>0) OR (cell_state IN ('blank','explicit_missing','ragged_absent','text') AND [value] IS NULL)),
 CONSTRAINT CK_iea_trend_supp_cell_period CHECK(
  (representation IN ('chart_csv','chart_options') AND edition IS NULL AND observation_year IS NULL AND category='' AND parameter='' AND region='' AND unit='' AND mode='' AND powertrain='') OR
  (representation='workbook' AND edition IS NOT NULL AND edition=2025 AND observation_year IS NOT NULL AND ((category='Historical' AND observation_year BETWEEN 2010 AND 2024) OR (category='Projection-STEPS' AND observation_year IN (2020,2021,2022,2023,2024,2030)))) OR
  (representation='pdf_annex' AND edition IS NOT NULL AND edition IN (2017,2018,2019) AND observation_year IS NOT NULL AND observation_year>=2005 AND observation_year<edition AND category='Historical') OR
  (representation='pdf_printed' AND edition IS NOT NULL AND edition=2013 AND observation_year IS NOT NULL AND observation_year IN (2011,2012) AND category='Historical') OR
  (representation='pdf_assumption' AND category='Model assumption' AND edition IS NOT NULL AND ((edition=2026 AND observation_year IS NULL) OR (edition=2025 AND observation_year IS NOT NULL AND observation_year IN (2024,2030)))) OR
  (representation='pdf_periodic' AND edition IS NOT NULL AND edition=2026 AND observation_year IS NOT NULL AND observation_year=2026 AND category IN ('Historical subannual','Estimate'))),
 CONSTRAINT CK_iea_trend_supp_cell_sign CHECK(representation IN ('chart_csv','chart_options','pdf_periodic') OR [value]>=0 OR [value] IS NULL)
);
GO
-- Keep vintage, category, source and exact semantic key. Physical duplicates remain in base.
CREATE OR ALTER VIEW wds.v_iea_ev_2025_vintage AS
WITH ranked AS (
 SELECT *, ROW_NUMBER() OVER(PARTITION BY source_id,source_snapshot_sha256,region,category,parameter,mode,powertrain,observation_year,unit ORDER BY TRY_CONVERT(int,JSON_VALUE(context_json,'$.row')),locator) AS rn
 FROM wds.iea_trend_supplement_cells WHERE representation='workbook'
)
SELECT source_id,source_snapshot_sha256,locator,edition,observation_year,region,category,parameter,mode,powertrain,unit,original_token,[value],context_json FROM ranked WHERE rn=1;
GO
CREATE OR ALTER VIEW wds.v_iea_ev_legacy_supplement AS
SELECT * FROM wds.iea_trend_supplement_cells WHERE representation IN ('pdf_annex','pdf_printed') AND cell_state='numeric';
GO
CREATE OR ALTER VIEW wds.v_iea_ev_model_assumptions AS
SELECT * FROM wds.iea_trend_supplement_cells WHERE representation='pdf_assumption' AND cell_state='numeric';
GO
CREATE OR ALTER VIEW wds.v_iea_ev_periodic_supplement AS
SELECT * FROM wds.iea_trend_supplement_cells WHERE representation='pdf_periodic' AND cell_state='numeric';
GO
-- Native chart positions only: signed waterfall/plotting values and alternate representations are not facts to sum.
-- Deliberately excludes cross-category reference charts; no inferred units, geographies, periods or scenarios.
CREATE OR ALTER VIEW wds.v_iea_trend_chart_native_positions AS
SELECT c.*,d.title,d.source_url,d.scope,d.metadata_json
FROM wds.iea_trend_supplement_cells c JOIN wds.iea_trend_supplement_documents d ON c.source_id=d.source_id AND c.source_snapshot_sha256=d.source_snapshot_sha256
WHERE c.representation IN ('chart_csv','chart_options') AND d.scope='trend_native_chart';
GO
