-- Incentive program header per source snapshot. Amounts live in wds.incentive_grant_terms (050).
IF OBJECT_ID(N'wds.incentive_programs',N'U') IS NULL
CREATE TABLE wds.incentive_programs (
 source_id varchar(64) NOT NULL,
 source_snapshot_sha256 char(64) NOT NULL,
 program_code varchar(128) NOT NULL,
 program_name nvarchar(512) NOT NULL,
 program_url nvarchar(1024) NOT NULL,
 CONSTRAINT PK_incentive_programs PRIMARY KEY(source_id,source_snapshot_sha256,program_code),
 CONSTRAINT FK_incentive_programs_snapshot FOREIGN KEY(source_id,source_snapshot_sha256) REFERENCES wds.source_snapshots(source_id,snapshot_sha256)
);
GO
