-- Application windows ("sportelli", calls) of incentive measures, each tied to the act (policy event) that sets it.
-- Times are Europe/Rome local time as written in the act. A window defined only relative to an unproven
-- publication date keeps its rule text and leaves the timestamps NULL (never computed).
IF OBJECT_ID(N'wds.incentive_application_windows',N'U') IS NULL
CREATE TABLE wds.incentive_application_windows (
 source_id varchar(64) NOT NULL,
 source_snapshot_sha256 char(64) NOT NULL,
 window_id varchar(16) NOT NULL,
 program_code varchar(128) NOT NULL,
 measure_code varchar(128) NOT NULL,
 window_label nvarchar(256) NOT NULL,
 installation_from date NULL,
 installation_to date NULL,
 opens_at_local datetime2(0) NULL,
 closes_at_local datetime2(0) NULL,
 closed_early_at_local datetime2(0) NULL,
 window_rule nvarchar(512) NULL,
 quality_flag varchar(64) NULL,
 CONSTRAINT PK_incentive_application_windows PRIMARY KEY(source_id,source_snapshot_sha256,window_id),
 CONSTRAINT FK_application_windows_event FOREIGN KEY(source_id,source_snapshot_sha256,measure_code)
  REFERENCES wds.policy_events(source_id,source_snapshot_sha256,event_code),
 CONSTRAINT CK_application_windows_order CHECK(opens_at_local IS NULL OR closes_at_local IS NULL OR opens_at_local<closes_at_local),
 CONSTRAINT CK_application_windows_early CHECK(closed_early_at_local IS NULL OR (closed_early_at_local>=opens_at_local AND closed_early_at_local<=closes_at_local)),
 CONSTRAINT CK_application_windows_install CHECK(installation_from IS NULL OR installation_to IS NULL OR installation_from<=installation_to),
 CONSTRAINT CK_application_windows_defined CHECK((opens_at_local IS NOT NULL AND closes_at_local IS NOT NULL) OR window_rule IS NOT NULL)
);
GO
