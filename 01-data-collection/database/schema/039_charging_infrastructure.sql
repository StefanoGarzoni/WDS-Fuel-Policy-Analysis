-- Shared provenance and reusable infrastructure table; companion EAFO fleet data separate.
IF OBJECT_ID(N'wds.charging_source_documents',N'U') IS NULL
CREATE TABLE wds.charging_source_documents(
 source_id varchar(64) NOT NULL,
 document_id char(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
 snapshot_sha256 char(64) NOT NULL,
 archive_sha256 char(64) NOT NULL,
 archive_name nvarchar(128) NOT NULL,
 object_path nvarchar(500) NOT NULL,
 source_url nvarchar(2000) NOT NULL,
 page_key nvarchar(128) NOT NULL,
 page_sha256 varchar(64) NOT NULL,
 page_url nvarchar(2000) NOT NULL,
 retrieved_utc varchar(40) NOT NULL,
 family nvarchar(128) NOT NULL,
 file_geography nvarchar(128) NOT NULL,
 header_present bit NOT NULL,
 data_rows int NOT NULL,
 [columns] int NOT NULL,
 CONSTRAINT PK_charging_document PRIMARY KEY(source_id,document_id),
 CONSTRAINT UQ_charging_doc_snapshot UNIQUE(source_id,document_id,snapshot_sha256),
 CONSTRAINT FK_charging_document_snapshot FOREIGN KEY(source_id,snapshot_sha256) REFERENCES wds.source_snapshots(source_id,snapshot_sha256),
 CONSTRAINT CK_charging_document_shape CHECK(data_rows>=0 AND [columns]>0)
);
GO
IF OBJECT_ID(N'wds.charging_infrastructure',N'U') IS NULL
CREATE TABLE wds.charging_infrastructure(
 source_id varchar(64) NOT NULL,
 document_id char(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
 source_snapshot_sha256 char(64) NOT NULL,
 row_no int NOT NULL,
 column_no int NOT NULL,
 geography nvarchar(128) COLLATE Latin1_General_100_BIN2 NOT NULL,
 original_row_label nvarchar(256) NOT NULL,
 period_label nvarchar(128) COLLATE Latin1_General_100_BIN2 NOT NULL,
 frequency varchar(64) NOT NULL,
 metric varchar(96) COLLATE Latin1_General_100_BIN2 NOT NULL,
 unit varchar(64) NOT NULL,
 regime nvarchar(128) NOT NULL,
 original_header nvarchar(256) NOT NULL,
 series_label nvarchar(256) COLLATE Latin1_General_100_BIN2 NOT NULL,
 original_value nvarchar(256) NOT NULL,
 cell_state varchar(32) NOT NULL,
 value decimal(20,4) NULL,
 quality_flag varchar(256) NOT NULL,
 CONSTRAINT PK_charging_infrastructure PRIMARY KEY(source_id,document_id,row_no,column_no),
 CONSTRAINT FK_charging_infrastructure_document FOREIGN KEY(source_id,document_id,source_snapshot_sha256) REFERENCES wds.charging_source_documents(source_id,document_id,snapshot_sha256),
 CONSTRAINT CK_charging_infrastructure_cell CHECK(row_no>0 AND column_no>0 AND ((cell_state='numeric' AND value IS NOT NULL) OR (cell_state='blank' AND value IS NULL AND DATALENGTH(original_value)=0))),
 CONSTRAINT CK_charging_infrastructure_sign CHECK(value IS NULL OR value>=0 OR metric LIKE '%growth%')
);
GO
IF OBJECT_ID(N'wds.eafo_companion_observations',N'U') IS NULL
CREATE TABLE wds.eafo_companion_observations(
 source_id varchar(64) NOT NULL,
 document_id char(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
 source_snapshot_sha256 char(64) NOT NULL,
 row_no int NOT NULL,
 column_no int NOT NULL,
 geography nvarchar(128) COLLATE Latin1_General_100_BIN2 NOT NULL,
 original_row_label nvarchar(256) NOT NULL,
 period_label nvarchar(128) COLLATE Latin1_General_100_BIN2 NOT NULL,
 frequency varchar(64) NOT NULL,
 metric varchar(96) COLLATE Latin1_General_100_BIN2 NOT NULL,
 unit varchar(64) NOT NULL,
 regime nvarchar(128) NOT NULL,
 original_header nvarchar(256) NOT NULL,
 series_label nvarchar(256) COLLATE Latin1_General_100_BIN2 NOT NULL,
 original_value nvarchar(256) NOT NULL,
 cell_state varchar(32) NOT NULL,
 value decimal(20,4) NULL,
 quality_flag varchar(256) NOT NULL,
 CONSTRAINT PK_eafo_companion PRIMARY KEY(source_id,document_id,row_no,column_no),
 CONSTRAINT FK_eafo_companion_document FOREIGN KEY(source_id,document_id,source_snapshot_sha256) REFERENCES wds.charging_source_documents(source_id,document_id,snapshot_sha256),
 CONSTRAINT CK_eafo_companion_cell CHECK(row_no>0 AND column_no>0 AND ((cell_state='numeric' AND value IS NOT NULL AND value>=0) OR (cell_state='blank' AND value IS NULL AND DATALENGTH(original_value)=0)))
);
