-- City/regional vehicle access restrictions, transcribed per legal act version (not a consolidated
-- in-force history). Depends only on 001. Number 053 is deliberately not required.
IF OBJECT_ID(N'wds.access_restrictions',N'U') IS NULL
CREATE TABLE wds.access_restrictions (
 source_id varchar(64) NOT NULL,
 source_snapshot_sha256 char(64) NOT NULL,
 restriction_id varchar(16) NOT NULL,
 jurisdiction_code varchar(16) NOT NULL, -- ISO 3166-2 region or a municipality code with its own prefix
 authority nvarchar(128) NOT NULL,
 scheme_type varchar(48) NOT NULL,
 act_code varchar(32) NOT NULL,
 act_section varchar(32) NOT NULL,
 record_type varchar(48) NOT NULL,
 vehicle_category varchar(48) NOT NULL,
 fuel varchar(16) NOT NULL,
 euro_class tinyint NOT NULL,
 euro_label_original nvarchar(64) NOT NULL,
 area_code varchar(64) NOT NULL,
 area_text_original nvarchar(512) NULL,
 zone_definition_act nvarchar(64) NULL,
 days_code varchar(48) NULL,
 all_day bit NULL,
 time_from time(0) NULL,
 time_to time(0) NULL,
 season_from_mmdd char(5) NULL,
 season_to_mmdd char(5) NULL,
 announced_date date NULL,
 enacted_date date NOT NULL,
 effective_date date NULL, -- date stated by the act; a planned date is not proof of application
 effective_basis varchar(48) NOT NULL,
 replaced_by_act varchar(32) NULL, -- next acquired act that replaces this text; others may intervene
 replacement_effective_date date NULL,
 evidence_page int NOT NULL,
 supporting_snapshot_sha256 char(64) NULL,
 quality_flag varchar(64) NULL,
 retrieved_at_utc datetime2(0) NOT NULL,
 CONSTRAINT PK_access_restrictions PRIMARY KEY(source_id,source_snapshot_sha256,restriction_id),
 CONSTRAINT UQ_access_restrictions_natural UNIQUE(source_id,source_snapshot_sha256,jurisdiction_code,act_code,
  record_type,vehicle_category,fuel,euro_class,area_code),
 CONSTRAINT FK_access_restrictions_snapshot FOREIGN KEY(source_id,source_snapshot_sha256)
  REFERENCES wds.source_snapshots(source_id,snapshot_sha256),
 CONSTRAINT FK_access_restrictions_supporting FOREIGN KEY(source_id,supporting_snapshot_sha256)
  REFERENCES wds.source_snapshots(source_id,snapshot_sha256),
 CONSTRAINT CK_access_restrictions_euro CHECK(euro_class<=7),
 CONSTRAINT CK_access_restrictions_record CHECK(record_type IN
  ('ANNEX_RULE','ANNEX_SCHEDULED_RULE','SCHEDULE_RESTATED_BY_LATER_ACT','POSTPONEMENT')),
 CONSTRAINT CK_access_restrictions_effective CHECK(
  (effective_date IS NULL AND effective_basis='BURL_PUBLICATION_DATE_NOT_ACQUIRED') OR
  (effective_date IS NOT NULL AND effective_basis IN('STATED_ANNEX_START','STATED_RULE_CALENDAR','STATED_POSTPONED_DATE'))),
 CONSTRAINT CK_access_restrictions_hours CHECK(
  (all_day IS NULL AND time_from IS NULL AND time_to IS NULL) OR
  (all_day=1 AND time_from IS NULL AND time_to IS NULL) OR
  (all_day=0 AND time_from<time_to))
);
GO
IF OBJECT_ID(N'wds.access_restriction_conditions',N'U') IS NULL
CREATE TABLE wds.access_restriction_conditions (
 source_id varchar(64) NOT NULL,
 source_snapshot_sha256 char(64) NOT NULL,
 jurisdiction_code varchar(16) NOT NULL,
 act_code varchar(32) NOT NULL,
 section_letter char(1) NOT NULL,
 condition_type varchar(32) NOT NULL,
 text_original nvarchar(max) NOT NULL,
 enacted_date date NOT NULL,
 retrieved_at_utc datetime2(0) NOT NULL,
 CONSTRAINT PK_access_restriction_conditions PRIMARY KEY(source_id,source_snapshot_sha256,act_code,condition_type),
 CONSTRAINT FK_access_restriction_conditions_snapshot FOREIGN KEY(source_id,source_snapshot_sha256)
  REFERENCES wds.source_snapshots(source_id,snapshot_sha256),
 CONSTRAINT CK_access_restriction_conditions_type CHECK(condition_type IN
  ('APPLICATION_AREA','ALTERNATIVE_MOVE_IN','EXCLUSION','DEROGATION','SUSPENSION','ENFORCEMENT'))
);
GO
-- Zone membership as listed in one dated list version. Do not apply it to other list versions or dates.
IF OBJECT_ID(N'wds.access_restriction_zone_municipalities',N'U') IS NULL
CREATE TABLE wds.access_restriction_zone_municipalities (
 source_id varchar(64) NOT NULL,
 source_snapshot_sha256 char(64) NOT NULL,
 jurisdiction_code varchar(16) NOT NULL,
 zone_code varchar(16) NOT NULL,
 list_position int NOT NULL,
 municipality_name_original nvarchar(256) NOT NULL,
 province_code char(2) NOT NULL,
 list_vintage_original nvarchar(32) NOT NULL,
 zonation_act_stated nvarchar(32) NOT NULL,
 retrieved_at_utc datetime2(0) NOT NULL,
 CONSTRAINT PK_access_restriction_zone_municipalities PRIMARY KEY(source_id,source_snapshot_sha256,zone_code,list_position),
 CONSTRAINT UQ_access_restriction_zone_name UNIQUE(source_id,source_snapshot_sha256,zone_code,province_code,municipality_name_original),
 CONSTRAINT FK_access_restriction_zone_snapshot FOREIGN KEY(source_id,source_snapshot_sha256)
  REFERENCES wds.source_snapshots(source_id,snapshot_sha256)
);
GO
-- Leakage-safe and conservative: publication dates were not acquired, so a row is known only from retrieval.
CREATE OR ALTER FUNCTION wds.access_restrictions_known_at(@as_of_utc datetime2(0)) RETURNS TABLE AS RETURN
SELECT * FROM wds.access_restrictions WHERE retrieved_at_utc <= @as_of_utc;
GO
-- How the planned Euro 5 diesel dates changed between acts. Planned dates, never evidence of application.
CREATE OR ALTER VIEW wds.v_access_restriction_euro5_schedule AS
SELECT source_id, jurisdiction_code, act_code, enacted_date, record_type, vehicle_category,
 effective_date AS planned_start_date, area_code, replaced_by_act, quality_flag,
 source_snapshot_sha256, restriction_id
FROM wds.access_restrictions
WHERE euro_class=5 AND fuel='diesel';
GO
