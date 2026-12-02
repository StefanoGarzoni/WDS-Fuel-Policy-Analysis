-- Additive native affordability supplement. 043/045/065 unchanged.
IF OBJECT_ID(N'wds.iea_affordability_supplement_documents',N'U') IS NULL
CREATE TABLE wds.iea_affordability_supplement_documents(
 source_id varchar(64) NOT NULL,
 source_snapshot_sha256 char(64) NOT NULL,
 document_kind varchar(16) NOT NULL,
 title nvarchar(512) COLLATE Latin1_General_100_BIN2 NOT NULL,
 source_url nvarchar(1000) COLLATE Latin1_General_100_BIN2 NOT NULL,
 scope varchar(32) NOT NULL,
 edition int NULL,
 metadata_json nvarchar(max) COLLATE Latin1_General_100_BIN2 NOT NULL,
 CONSTRAINT PK_iea_aff_supp_doc PRIMARY KEY(source_id,source_snapshot_sha256),
 CONSTRAINT FK_iea_aff_supp_doc_snapshot FOREIGN KEY(source_id,source_snapshot_sha256) REFERENCES wds.source_snapshots(source_id,snapshot_sha256),
 CONSTRAINT CK_iea_aff_supp_doc_source CHECK(source_id='ELECTRIC_MOBILITY__VEHICLE_AFFORDABILITY'),
 CONSTRAINT CK_iea_aff_supp_doc_kind CHECK((document_kind='chart' AND edition IS NULL AND scope='affordability_native_chart') OR (document_kind='pdf' AND edition IS NOT NULL AND edition IN (2021,2022,2025,2026) AND scope='selected_printed_claims') OR (document_kind='corrigendum' AND edition IS NOT NULL AND edition=2026 AND scope='revision_evidence')),
 CONSTRAINT CK_iea_aff_supp_doc_json CHECK(ISJSON(metadata_json)=1)
);
GO
IF OBJECT_ID(N'wds.iea_affordability_supplement_cells',N'U') IS NULL
CREATE TABLE wds.iea_affordability_supplement_cells(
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
 CONSTRAINT PK_iea_aff_supp_cell PRIMARY KEY(source_id,source_snapshot_sha256,locator),
 CONSTRAINT FK_iea_aff_supp_cell_document FOREIGN KEY(source_id,source_snapshot_sha256) REFERENCES wds.iea_affordability_supplement_documents(source_id,source_snapshot_sha256),
 CONSTRAINT CK_iea_aff_supp_cell_json CHECK(ISJSON(context_json)=1),
 CONSTRAINT CK_iea_aff_supp_cell_state CHECK((cell_state='numeric' AND [value] IS NOT NULL AND DATALENGTH(original_token)>0) OR (cell_state IN ('blank','explicit_missing','ragged_absent','text') AND [value] IS NULL)),
 CONSTRAINT CK_iea_aff_supp_cell_domain CHECK((representation IN ('chart_csv','chart_options') AND edition IS NULL AND observation_year IS NULL AND region='' AND category='' AND parameter='' AND mode='' AND powertrain='' AND unit='') OR (representation='pdf_claim' AND edition IS NOT NULL AND observation_year IS NOT NULL AND ((edition=2021 AND observation_year=2020 AND category='reported') OR (edition=2022 AND observation_year=2021 AND category='reported') OR (edition=2025 AND observation_year=2024 AND category='reported') OR (edition=2026 AND ((observation_year=2025 AND category='reported') OR (observation_year=2026 AND category='modelled')))) AND region<>'' AND parameter<>'' AND unit<>'') OR (representation='corrigendum_value' AND edition IS NOT NULL AND edition=2026 AND observation_year IS NOT NULL AND observation_year=2025 AND category IN ('original','corrected') AND region IN ('China','United States','European Union') AND parameter IN ('annual_gasoline_operating_cost','annual_ev_operating_cost_difference') AND unit='USD/year')),
 CONSTRAINT CK_iea_aff_supp_cell_signed CHECK(representation IN ('chart_csv','chart_options') OR (cell_state='numeric' AND [value] IS NOT NULL AND ([value]>=0 OR parameter IN ('price_change_yoy','annual_ev_operating_cost_difference'))))
);
GO
CREATE OR ALTER VIEW wds.v_iea_affordability_supplement_native_chart_positions AS
SELECT c.*,d.title,d.source_url,d.metadata_json FROM wds.iea_affordability_supplement_cells c JOIN wds.iea_affordability_supplement_documents d ON c.source_id=d.source_id AND c.source_snapshot_sha256=d.source_snapshot_sha256
WHERE c.representation IN ('chart_csv','chart_options');
GO
CREATE OR ALTER VIEW wds.v_iea_affordability_printed_claims AS
SELECT * FROM wds.iea_affordability_supplement_cells WHERE representation='pdf_claim';
GO
CREATE OR ALTER VIEW wds.v_iea_affordability_corrigendum_values AS
SELECT * FROM wds.iea_affordability_supplement_cells WHERE representation='corrigendum_value';
GO
-- Two source-native axes, modelled five-year cost difference and payback; duplicate label flagged, not repaired.
CREATE OR ALTER VIEW wds.v_iea_affordability_tco_country AS
WITH pairs AS (
 SELECT c.source_id,c.source_snapshot_sha256,TRY_CONVERT(int,JSON_VALUE(c.context_json,'$.row')) AS source_row,c.row_label AS country_label,
 MAX(CASE WHEN c.series_label='Total cost of ownership difference' THEN c.[value] END) AS cost_difference_eur_2025_mer,
 MAX(CASE WHEN c.series_label='Payback period' THEN c.[value] END) AS payback_years
 FROM wds.iea_affordability_supplement_cells c JOIN wds.iea_affordability_supplement_documents d ON c.source_id=d.source_id AND c.source_snapshot_sha256=d.source_snapshot_sha256
 WHERE c.representation='chart_csv' AND JSON_VALUE(d.metadata_json,'$.chart_id')='total-cost-of-ownership-difference-between-bev-and-ice-cars-and-bev-payback-period'
 GROUP BY c.source_id,c.source_snapshot_sha256,TRY_CONVERT(int,JSON_VALUE(c.context_json,'$.row')),c.row_label
)
SELECT *,CASE WHEN COUNT(*) OVER(PARTITION BY source_id,source_snapshot_sha256,country_label)>1 THEN 'duplicate_country_label' ELSE '' END AS quality_flag FROM pairs;
GO
-- Seven already-certified 065 chart references. No new facts or copies; tariff chart excluded.
CREATE OR ALTER VIEW wds.v_iea_affordability_trend_chart_references AS
SELECT c.*,d.title,d.source_url,d.metadata_json FROM wds.iea_trend_supplement_cells c JOIN wds.iea_trend_supplement_documents d ON c.source_id=d.source_id AND c.source_snapshot_sha256=d.source_snapshot_sha256
WHERE d.scope='cross_category_reference' AND c.source_snapshot_sha256 IN (
'480eb1e1bfebbf7b26d026135bf685238fec01e024eef51098a480dfee1aba2c',
'4a7cda58c9ffc2db7c710145f2daa564a26f3dbbc416f2e69c41bb8736b1cc20',
'70f2d62307eec860ce1c2914d2426703b17369b95d3f0af53a3b4d2a449311df',
'7d85d475b22a5689be64b1f782d9ac5da293dd586e79bea70669679b3cfd8a5a',
'814a394b0e722580f0ef2af81ece432afa4d43ce08521be03c268d772a4617b9',
'a18eede9e81c7170a98682019a30976c0b313c99f75d0a5cf2505b349f958435',
'b0fe3bc5e7b4231677c31293e9759a914140b7d12106ea154ab9cd9c9562ebb7');
GO
