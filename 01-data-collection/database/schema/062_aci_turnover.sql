-- ACI source-native turnover rows and selected typed count observations. 001 required.
IF OBJECT_ID(N'wds.aci_turnover_source_rows',N'U') IS NULL
CREATE TABLE wds.aci_turnover_source_rows(
 source_id varchar(64) NOT NULL, source_snapshot_sha256 char(64) NOT NULL,
 member_sha256 char(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
 member_path nvarchar(500) COLLATE Latin1_General_100_BIN2 NOT NULL,
 sheet nvarchar(128) COLLATE Latin1_General_100_BIN2 NOT NULL,
 row_no int NOT NULL, edition_year int NOT NULL, family varchar(40) NOT NULL,
 cells_json nvarchar(max) COLLATE Latin1_General_100_BIN2 NOT NULL,
 payload_sha256 char(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
 CONSTRAINT PK_aci_turnover_rows PRIMARY KEY(source_id,source_snapshot_sha256,member_sha256,sheet,row_no),
 CONSTRAINT FK_aci_turnover_rows_snapshot FOREIGN KEY(source_id,source_snapshot_sha256) REFERENCES wds.source_snapshots(source_id,snapshot_sha256),
 CONSTRAINT CK_aci_turnover_row CHECK(row_no>0 AND edition_year BETWEEN 1900 AND 2200 AND ISJSON(cells_json)=1),
 CONSTRAINT CK_aci_turnover_payload CHECK(payload_sha256=LOWER(CONVERT(char(64),HASHBYTES('SHA2_256',CONVERT(varbinary(max),cells_json)),2)))
);
IF OBJECT_ID(N'wds.aci_turnover_observations',N'U') IS NULL
CREATE TABLE wds.aci_turnover_observations(
 source_id varchar(64) NOT NULL, source_snapshot_sha256 char(64) NOT NULL,
 member_sha256 char(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
 member_path nvarchar(500) COLLATE Latin1_General_100_BIN2 NOT NULL,
 sheet nvarchar(128) COLLATE Latin1_General_100_BIN2 NOT NULL,
 row_no int NOT NULL, column_no int NOT NULL,
 fact_id char(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
 edition_year int NOT NULL, period_year int NOT NULL, period_month int NOT NULL,
 metric varchar(40) NOT NULL, vehicle_category nvarchar(256) COLLATE Latin1_General_100_BIN2 NOT NULL,
 geography_label nvarchar(256) COLLATE Latin1_General_100_BIN2 NOT NULL,
 cause nvarchar(256) COLLATE Latin1_General_100_BIN2 NULL,
 cohort_label nvarchar(128) COLLATE Latin1_General_100_BIN2 NULL,
 fuel_label nvarchar(256) COLLATE Latin1_General_100_BIN2 NULL,
 engine_band nvarchar(128) COLLATE Latin1_General_100_BIN2 NULL,
 family varchar(40) NOT NULL, original_value nvarchar(128) COLLATE Latin1_General_100_BIN2 NOT NULL,
 value bigint NOT NULL, quality_flag nvarchar(256) COLLATE Latin1_General_100_BIN2 NULL,
 CONSTRAINT PK_aci_turnover_fact PRIMARY KEY(source_id,fact_id),
 CONSTRAINT UQ_aci_turnover_coordinate UNIQUE(source_id,source_snapshot_sha256,member_sha256,sheet,row_no,column_no),
 CONSTRAINT FK_aci_turnover_fact_snapshot FOREIGN KEY(source_id,source_snapshot_sha256) REFERENCES wds.source_snapshots(source_id,snapshot_sha256),
 CONSTRAINT CK_aci_turnover_fact CHECK(row_no>0 AND column_no>0 AND period_year BETWEEN 1900 AND 2200 AND edition_year BETWEEN period_year AND 2200 AND period_month BETWEEN 0 AND 12 AND value>=0)
);
