-- Native JSON-stat cube: preserve original dimension keys, sparse index, value and flag.
-- Shared provenance, no changes to previously certified EAFO/Motus tables.
IF OBJECT_ID(N'wds.eurostat_charging_observations',N'U') IS NULL
CREATE TABLE wds.eurostat_charging_observations (
 source_id varchar(64) NOT NULL,
 source_snapshot_sha256 char(64) NOT NULL,
 dataset_code varchar(32) COLLATE Latin1_General_100_BIN2 NOT NULL,
 flat_index int NOT NULL,
 frequency varchar(8) COLLATE Latin1_General_100_BIN2 NOT NULL,
 dimension_code varchar(16) COLLATE Latin1_General_100_BIN2 NOT NULL,
 member_code varchar(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
 geo varchar(32) COLLATE Latin1_General_100_BIN2 NOT NULL,
 observation_year int NOT NULL,
 unit varchar(16) COLLATE Latin1_General_100_BIN2 NOT NULL,
 original_value varchar(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
 source_flag varchar(16) COLLATE Latin1_General_100_BIN2 NOT NULL,
 cell_state varchar(32) COLLATE Latin1_General_100_BIN2 NOT NULL,
 value decimal(38,12) NULL,
 CONSTRAINT PK_eurostat_charging PRIMARY KEY(source_id,source_snapshot_sha256,dataset_code,frequency,dimension_code,member_code,geo,observation_year,unit),
 CONSTRAINT UQ_eurostat_charging_position UNIQUE(source_id,source_snapshot_sha256,dataset_code,flat_index),
 CONSTRAINT FK_eurostat_charging_snapshot FOREIGN KEY(source_id,source_snapshot_sha256) REFERENCES wds.source_snapshots(source_id,snapshot_sha256),
 CONSTRAINT CK_eurostat_charging_axis CHECK(flat_index>=0 AND frequency='A' AND observation_year BETWEEN 1970 AND 9999 AND ((dataset_code='road_if_rchev' AND dimension_code='tra_infr' AND unit IN ('NR','KW')) OR (dataset_code='road_if_rchevpow' AND dimension_code='power' AND unit='NR'))),
 CONSTRAINT CK_eurostat_charging_value CHECK((cell_state='numeric' AND value IS NOT NULL AND DATALENGTH(original_value)>0 AND TRY_CONVERT(decimal(38,12),original_value) IS NOT NULL AND TRY_CONVERT(decimal(38,12),original_value)=value) OR (cell_state='absent' AND value IS NULL AND DATALENGTH(original_value)=0 AND DATALENGTH(source_flag)=0) OR (cell_state='flagged_missing' AND value IS NULL AND DATALENGTH(original_value)=0 AND DATALENGTH(source_flag)>0)),
 CONSTRAINT CK_eurostat_charging_sign CHECK(value IS NULL OR value>=0)
);
GO
CREATE OR ALTER VIEW wds.v_eurostat_charging_annual_points AS
SELECT source_id,source_snapshot_sha256,dataset_code,geo,observation_year,
 DATEFROMPARTS(observation_year,12,31) AS observation_date,member_code,unit,value,source_flag,flat_index
FROM wds.eurostat_charging_observations
WHERE cell_state='numeric' AND unit='NR' AND ((dataset_code='road_if_rchev' AND member_code='RCHRG_PNT') OR (dataset_code='road_if_rchevpow' AND member_code='TOTAL'));
GO
