-- Preserve source workbook coordinates and exact numeric tokens without changing EAFO's shared decimal(20,4) contract.
IF OBJECT_ID(N'wds.motus_workbook_cells',N'U') IS NULL
CREATE TABLE wds.motus_workbook_cells (
 source_id varchar(64) NOT NULL,
 document_id char(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
 source_snapshot_sha256 char(64) NOT NULL,
 row_no int NOT NULL,
 column_no int NOT NULL,
 cell_json nvarchar(max) NOT NULL,
 exact_numeric_value decimal(38,20) NULL,
 CONSTRAINT PK_motus_workbook_cell PRIMARY KEY(source_id,document_id,row_no,column_no),
 CONSTRAINT FK_motus_workbook_document FOREIGN KEY(source_id,document_id,source_snapshot_sha256) REFERENCES wds.charging_source_documents(source_id,document_id,snapshot_sha256),
 CONSTRAINT CK_motus_workbook_cell CHECK(row_no>0 AND column_no>0 AND ISJSON(cell_json)=1)
);
GO
CREATE OR ALTER VIEW wds.v_motus_charging_observations_exact AS
SELECT i.*, d.family AS source_family, d.page_key AS source_section,
 CASE WHEN d.family='motus_workbook' THEN n.exact_numeric_value
 ELSE CONVERT(decimal(38,20),i.value) END AS exact_value
FROM wds.charging_infrastructure i
JOIN wds.charging_source_documents d ON d.source_id=i.source_id AND d.document_id=i.document_id AND d.snapshot_sha256=i.source_snapshot_sha256
LEFT JOIN wds.motus_workbook_cells n ON n.source_id=i.source_id AND n.document_id=i.document_id AND n.row_no=i.row_no AND n.column_no=i.column_no AND n.source_snapshot_sha256=i.source_snapshot_sha256
WHERE i.source_id='ELECTRIC_MOBILITY__MOTUS_E_CHARGING';
GO
