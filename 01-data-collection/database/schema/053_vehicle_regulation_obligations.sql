-- Dated vehicle-policy obligations per legal provision and wording. Legal events live in wds.policy_events (049).
-- act_code owns the provision; event_code is the event that set this wording (it may have another snapshot).
IF OBJECT_ID(N'wds.vehicle_regulation_obligations',N'U') IS NULL
CREATE TABLE wds.vehicle_regulation_obligations (
 source_id varchar(64) NOT NULL,
 source_snapshot_sha256 char(64) NOT NULL,
 obligation_id varchar(32) NOT NULL,
 act_code varchar(64) NOT NULL,
 event_code varchar(128) NOT NULL,
 event_snapshot_sha256 char(64) NOT NULL,
 jurisdiction char(2) NOT NULL,
 territory nvarchar(256) NOT NULL,
 provision varchar(64) NOT NULL,
 obligation_type varchar(48) NOT NULL,
 scope_code varchar(64) NOT NULL,
 vehicle_scope nvarchar(512) NOT NULL,
 emission_class nvarchar(64) NULL, -- NULL when the legal text names no class
 period_code varchar(8) NOT NULL,
 application_date date NULL,
 application_end_date date NULL,
 min_share_pct decimal(5,2) NULL,
 act_repeal_date date NULL,
 repeal_evidence_sha256 char(64) NULL,
 wording_valid_from date NULL,
 wording_valid_to date NULL,
 public_known_date date NOT NULL,
 quote_original nvarchar(max) NOT NULL,
 condition_note nvarchar(1024) NULL,
 quality_flag varchar(128) NOT NULL,
 CONSTRAINT PK_vehicle_regulation_obligations PRIMARY KEY (source_id, source_snapshot_sha256, obligation_id),
 CONSTRAINT UQ_vehicle_regulation_obligations_natural UNIQUE
  (source_id, act_code, provision, obligation_type, scope_code, emission_class, period_code, event_code),
 CONSTRAINT FK_vro_snapshot FOREIGN KEY (source_id, source_snapshot_sha256)
  REFERENCES wds.source_snapshots(source_id, snapshot_sha256),
 CONSTRAINT FK_vro_event FOREIGN KEY (source_id, event_snapshot_sha256, event_code)
  REFERENCES wds.policy_events(source_id, source_snapshot_sha256, event_code),
 CONSTRAINT CK_vro_jurisdiction CHECK (jurisdiction IN ('EU','IT')),
 CONSTRAINT CK_vro_share CHECK (min_share_pct IS NULL OR (min_share_pct > 0 AND min_share_pct <= 100)),
 CONSTRAINT CK_vro_period CHECK (application_end_date IS NULL OR application_date IS NULL OR application_end_date >= application_date),
 CONSTRAINT CK_vro_wording CHECK (wording_valid_to IS NULL OR wording_valid_to >= wording_valid_from),
 CONSTRAINT CK_vro_repeal CHECK (act_repeal_date IS NULL OR repeal_evidence_sha256 IS NOT NULL)
);
GO
-- Forecast-safe read: for each obligation, the latest wording already published on @as_of.
-- "Published" is not "in force": filter application_date and act_repeal_date separately, and note that
-- act_repeal_date comes from a repealing act that may have been published after @as_of, so it is masked.
CREATE OR ALTER FUNCTION wds.vehicle_regulation_obligations_known_at (@as_of date)
RETURNS TABLE AS RETURN
SELECT source_id, source_snapshot_sha256, obligation_id, act_code, event_code, jurisdiction, territory, provision,
       obligation_type, scope_code, vehicle_scope, emission_class, period_code, application_date,
       application_end_date, min_share_pct, public_known_date, quality_flag
FROM (
 SELECT *, ROW_NUMBER() OVER (
   PARTITION BY source_id, act_code, provision, obligation_type, scope_code, emission_class, period_code
   ORDER BY public_known_date DESC, wording_valid_from DESC) AS rn
 FROM wds.vehicle_regulation_obligations
 WHERE public_known_date <= @as_of
) w
WHERE rn = 1;
GO
