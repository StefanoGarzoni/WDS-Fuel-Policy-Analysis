-- Shared dated legal events (incentives, regulations, AFIR, CO2 standards, sanctions).
-- program_code is an optional label: sources without an incentive program leave it NULL.
IF OBJECT_ID(N'wds.policy_events',N'U') IS NULL
CREATE TABLE wds.policy_events (
 source_id varchar(64) NOT NULL,
 source_snapshot_sha256 char(64) NOT NULL,
 event_code varchar(128) NOT NULL,
 program_code varchar(128) NULL,
 event_type varchar(64) NOT NULL,
 event_title nvarchar(1024) NOT NULL,
 event_url nvarchar(1024) NOT NULL,
 document_date date NULL,
 announced_date date NULL,
 enacted_date date NULL,
 effective_date date NULL,
 gazette_publication_date date NULL,
 site_publication_date date NULL,
 mimit_list_date date NULL,
 public_known_date date NULL,
 public_date_basis varchar(32) NULL,
 date_evidence_sha256 char(64) NULL,
 effective_evidence_sha256 char(64) NULL,
 CONSTRAINT PK_policy_events PRIMARY KEY(source_id,source_snapshot_sha256,event_code),
 CONSTRAINT FK_policy_events_snapshot FOREIGN KEY(source_id,source_snapshot_sha256) REFERENCES wds.source_snapshots(source_id,snapshot_sha256),
 CONSTRAINT CK_policy_events_effective CHECK(effective_date IS NULL OR effective_evidence_sha256 IS NOT NULL)
);
GO
