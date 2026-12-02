-- Additive regional Eurostat facts; frozen national 042 is unchanged.
IF OBJECT_ID(N'wds.eurostat_regional_transport',N'U') IS NULL
CREATE TABLE wds.eurostat_regional_transport (
 source_id varchar(64) NOT NULL,
 source_snapshot_sha256 char(64) NOT NULL,
 dataset_code varchar(32) COLLATE Latin1_General_100_BIN2 NOT NULL,
 flat_index int NOT NULL,
 frequency varchar(8) COLLATE Latin1_General_100_BIN2 NOT NULL,
 geo varchar(32) COLLATE Latin1_General_100_BIN2 NOT NULL,
 observation_year int NOT NULL,
 unit varchar(16) COLLATE Latin1_General_100_BIN2 NOT NULL,
 access_code varchar(32) COLLATE Latin1_General_100_BIN2 NOT NULL,
 power_code varchar(32) COLLATE Latin1_General_100_BIN2 NOT NULL,
 vehicle_code varchar(32) COLLATE Latin1_General_100_BIN2 NOT NULL,
 original_value varchar(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
 source_flag varchar(16) COLLATE Latin1_General_100_BIN2 NOT NULL,
 cell_state varchar(32) COLLATE Latin1_General_100_BIN2 NOT NULL,
 value decimal(38,12) NULL,
 CONSTRAINT PK_eurostat_regional_transport PRIMARY KEY(source_id,source_snapshot_sha256,dataset_code,flat_index),
 CONSTRAINT UQ_eurostat_regional_native UNIQUE(source_id,source_snapshot_sha256,dataset_code,frequency,geo,observation_year,unit,access_code,power_code,vehicle_code),
 CONSTRAINT FK_eurostat_regional_snapshot FOREIGN KEY(source_id,source_snapshot_sha256) REFERENCES wds.source_snapshots(source_id,snapshot_sha256),
 CONSTRAINT CK_eurostat_regional_axes CHECK(flat_index>=0 AND frequency='A' AND observation_year BETWEEN 1970 AND 9999 AND geo<>'' AND (
 (dataset_code='road_if_rchtot' AND unit='NR' AND access_code<>'' AND power_code='' AND vehicle_code='') OR
 (dataset_code='road_if_rchcat' AND unit='NR' AND access_code<>'' AND power_code<>'' AND vehicle_code='') OR
 (dataset_code='road_if_rchden' AND unit='P_KM2' AND access_code<>'' AND power_code='' AND vehicle_code='') OR
 (dataset_code='tran_r_vehst' AND unit IN ('NR','P_THAB') AND access_code='' AND power_code='' AND vehicle_code<>'') OR
 (dataset_code='tran_r_elvehst' AND unit IN ('NR','PC') AND access_code='' AND power_code='' AND vehicle_code<>''))),
 CONSTRAINT CK_eurostat_regional_value CHECK((cell_state='numeric' AND value IS NOT NULL AND DATALENGTH(original_value)>0 AND TRY_CONVERT(decimal(38,12),original_value) IS NOT NULL AND TRY_CONVERT(decimal(38,12),original_value)=value) OR
 (cell_state='absent' AND value IS NULL AND DATALENGTH(original_value)=0 AND DATALENGTH(source_flag)=0) OR
 (cell_state='flagged_missing' AND value IS NULL AND DATALENGTH(original_value)=0 AND DATALENGTH(source_flag)>0)),
 CONSTRAINT CK_eurostat_regional_sign CHECK(value IS NULL OR value>=0)
);
GO
CREATE OR ALTER VIEW wds.v_eurostat_regional_charging AS
SELECT * FROM wds.eurostat_regional_transport WHERE dataset_code IN ('road_if_rchtot','road_if_rchcat','road_if_rchden') AND cell_state='numeric';
GO
CREATE OR ALTER VIEW wds.v_eurostat_regional_vehicle_stock AS
SELECT * FROM wds.eurostat_regional_transport WHERE dataset_code IN ('tran_r_vehst','tran_r_elvehst') AND cell_state='numeric';
GO
