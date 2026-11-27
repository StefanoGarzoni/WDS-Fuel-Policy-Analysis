-- Requires 001_provenance.sql. Source-native archive and generic fleet facts.
IF OBJECT_ID(N'wds.aci_snapshot_metadata',N'U') IS NULL
CREATE TABLE wds.aci_snapshot_metadata(
 source_id varchar(64) NOT NULL,
 snapshot_sha256 char(64) NOT NULL,
 archive_sha256 char(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
 archive_name nvarchar(128) COLLATE Latin1_General_100_BIN2 NOT NULL,
 raw_file_path nvarchar(500) COLLATE Latin1_General_100_BIN2 NOT NULL,
 url nvarchar(1000) COLLATE Latin1_General_100_BIN2 NOT NULL,
 retrieved_utc varchar(40) COLLATE Latin1_General_100_BIN2 NULL,
 CONSTRAINT PK_aci_snapshot_metadata PRIMARY KEY(source_id,snapshot_sha256),
 CONSTRAINT FK_aci_snapshot_metadata FOREIGN KEY(source_id,snapshot_sha256) REFERENCES wds.source_snapshots(source_id,snapshot_sha256)
);
IF OBJECT_ID(N'wds.aci_source_sheets',N'U') IS NULL
CREATE TABLE wds.aci_source_sheets(
 sheet_id char(64) COLLATE Latin1_General_100_BIN2 NOT NULL PRIMARY KEY,
 source_id varchar(64) NOT NULL,
 source_snapshot_sha256 char(64) NOT NULL,
 member_path nvarchar(500) COLLATE Latin1_General_100_BIN2 NOT NULL,
 member_sha256 char(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
 sheet_name nvarchar(128) COLLATE Latin1_General_100_BIN2 NOT NULL,
 family varchar(32) COLLATE Latin1_General_100_BIN2 NOT NULL,
 edition_or_stock_year int NOT NULL,
 format varchar(8) NOT NULL,
 row_count bigint NOT NULL,
 cell_count bigint NOT NULL,
 row_hash_chain char(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
 CONSTRAINT FK_aci_sheet_snapshot FOREIGN KEY(source_id,source_snapshot_sha256) REFERENCES wds.source_snapshots(source_id,snapshot_sha256),
 CONSTRAINT CK_aci_sheet_counts CHECK(row_count>=0 AND cell_count>=row_count),
 CONSTRAINT CK_aci_sheet_format CHECK(format IN ('xls','xlsx','ods'))
);
IF OBJECT_ID(N'wds.aci_source_rows',N'U') IS NULL
CREATE TABLE wds.aci_source_rows(
 sheet_id char(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
 row_no int NOT NULL,
 cells_json nvarchar(max) COLLATE Latin1_General_100_BIN2 NOT NULL,
 payload_sha256 char(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
 CONSTRAINT PK_aci_source_rows PRIMARY KEY(sheet_id,row_no),
 CONSTRAINT FK_aci_row_sheet FOREIGN KEY(sheet_id) REFERENCES wds.aci_source_sheets(sheet_id),
 CONSTRAINT CK_aci_row CHECK(row_no>0 AND ISJSON(cells_json)=1),
 CONSTRAINT CK_aci_payload CHECK(payload_sha256=LOWER(CONVERT(char(64),HASHBYTES('SHA2_256',CONVERT(varbinary(max),cells_json)),2)))
);
IF OBJECT_ID(N'wds.aci_stock_matrix_rows',N'U') IS NULL
CREATE TABLE wds.aci_stock_matrix_rows(
 sheet_id char(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
 row_no int NOT NULL,
 header_row int NOT NULL,
 matrix_family varchar(40) COLLATE Latin1_General_100_BIN2 NOT NULL,
 raw_context_json nvarchar(max) COLLATE Latin1_General_100_BIN2 NOT NULL,
 measures_json nvarchar(max) COLLATE Latin1_General_100_BIN2 NOT NULL,
 measure_count int NOT NULL,
 numeric_count int NOT NULL,
 residual bigint NULL,
 partial_check bit NOT NULL,
 row_sha256 char(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
 CONSTRAINT PK_aci_stock_matrix PRIMARY KEY(sheet_id,row_no),
 CONSTRAINT FK_aci_matrix_row FOREIGN KEY(sheet_id,row_no) REFERENCES wds.aci_source_rows(sheet_id,row_no),
 CONSTRAINT CK_aci_matrix CHECK(header_row>0 AND header_row<row_no AND ISJSON(raw_context_json)=1 AND ISJSON(measures_json)=1 AND measure_count>0 AND numeric_count BETWEEN 0 AND measure_count)
);
IF OBJECT_ID(N'wds.vehicle_fleet',N'U') IS NULL
CREATE TABLE wds.vehicle_fleet(
 source_id varchar(64) NOT NULL,
 source_snapshot_sha256 char(64) NOT NULL,
 fact_id char(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
 source_sheet_id char(64) COLLATE Latin1_General_100_BIN2 NULL,
 source_row_no int NOT NULL,
 source_column_no int NOT NULL,
 period_start_year int NOT NULL,
 period_end_year int NOT NULL,
 geography_level varchar(32) COLLATE Latin1_General_100_BIN2 NOT NULL,
 geography_code nvarchar(100) COLLATE Latin1_General_100_BIN2 NULL,
 geography_label nvarchar(256) COLLATE Latin1_General_100_BIN2 NOT NULL,
 vehicle_category nvarchar(256) COLLATE Latin1_General_100_BIN2 NOT NULL,
 fuel_label nvarchar(256) COLLATE Latin1_General_100_BIN2 NULL,
 stock_basis varchar(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
 metric varchar(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
 unit varchar(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
 cell_state varchar(32) COLLATE Latin1_General_100_BIN2 NOT NULL,
 original_value nvarchar(256) COLLATE Latin1_General_100_BIN2 NULL,
 value bigint NULL,
 quality_flag varchar(128) COLLATE Latin1_General_100_BIN2 NULL,
 source_locator nvarchar(500) COLLATE Latin1_General_100_BIN2 NOT NULL,
 CONSTRAINT PK_vehicle_fleet PRIMARY KEY(source_id,fact_id),
 CONSTRAINT FK_vehicle_fleet_snapshot FOREIGN KEY(source_id,source_snapshot_sha256) REFERENCES wds.source_snapshots(source_id,snapshot_sha256),
 CONSTRAINT FK_vehicle_fleet_row FOREIGN KEY(source_sheet_id,source_row_no) REFERENCES wds.aci_source_rows(sheet_id,row_no),
 CONSTRAINT CK_vehicle_fleet_period CHECK(period_start_year BETWEEN 1800 AND 2200 AND period_end_year BETWEEN period_start_year AND 2200 AND source_row_no>0 AND source_column_no>0),
 CONSTRAINT CK_vehicle_fleet_state CHECK((cell_state='numeric' AND value>=0 AND value IS NOT NULL) OR (cell_state='negative_count' AND value<0 AND value IS NOT NULL AND quality_flag IS NOT NULL) OR (cell_state IN ('blank','dash','whitespace') AND value IS NULL))
);
