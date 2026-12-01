-- Point-in-time incentive booking counts as printed by the source, one row per printed value.
-- Dimensions overlap (totals, groups, subcategories, regions, fuels): never sum across them.
IF OBJECT_ID(N'wds.incentive_utilization',N'U') IS NULL
CREATE TABLE wds.incentive_utilization (
 source_id varchar(64) NOT NULL,
 source_snapshot_sha256 char(64) NOT NULL,
 observation_id varchar(16) NOT NULL,
 program_code varchar(128) NOT NULL,
 funding_year smallint NULL,
 report_scope varchar(16) NOT NULL,
 geography_level varchar(16) NOT NULL,
 geography_name nvarchar(64) NOT NULL,
 dimension varchar(32) NOT NULL,
 entity_label nvarchar(64) NOT NULL,
 booking_status varchar(16) NOT NULL,
 measure_code varchar(32) NOT NULL,
 value_count int NOT NULL,
 unit varchar(16) NOT NULL,
 published_share_pct decimal(5,1) NULL,
 report_as_of datetime2(0) NULL, -- as printed by the report; time zone not stated
 report_as_of_basis varchar(32) NOT NULL,
 retrieved_at_utc datetime2(0) NOT NULL,
 extraction_method varchar(64) NOT NULL,
 quality_flag varchar(64) NULL,
 CONSTRAINT PK_incentive_utilization PRIMARY KEY(source_id,source_snapshot_sha256,observation_id),
 CONSTRAINT UQ_incentive_utilization_natural UNIQUE(source_id,source_snapshot_sha256,program_code,report_scope,
  geography_level,geography_name,dimension,entity_label,booking_status,measure_code),
 CONSTRAINT FK_incentive_utilization_snapshot FOREIGN KEY(source_id,source_snapshot_sha256)
  REFERENCES wds.source_snapshots(source_id,snapshot_sha256),
 CONSTRAINT CK_incentive_utilization_value CHECK(value_count>=0),
 CONSTRAINT CK_incentive_utilization_status CHECK(booking_status IN('all','active','completed')),
 CONSTRAINT CK_incentive_utilization_geo CHECK(geography_level IN('country','region')),
 CONSTRAINT CK_incentive_utilization_asof CHECK((report_as_of IS NULL AND report_as_of_basis='NOT_SHOWN')
  OR (report_as_of IS NOT NULL AND report_as_of_basis IN('SHOWN_ON_CAPTURE','TIED_BY_TOTALS')))
);
GO
-- Leakage-safe: a value is known only from the first time it is proven to have been visible (retrieval).
CREATE OR ALTER FUNCTION wds.incentive_utilization_known_at(@as_of_utc datetime2(0)) RETURNS TABLE AS RETURN
SELECT * FROM wds.incentive_utilization WHERE retrieved_at_utc <= @as_of_utc;
GO
