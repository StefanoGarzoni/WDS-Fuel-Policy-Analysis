-- Dated charging-infrastructure obligations per legal provision, wording and metric (AFIR, Directive 2014/94/EU, Italian acts).
-- Legal events live in wds.policy_events (049). act_code owns the provision; event_code is the event that set this wording.
-- One row per metric: a provision with a power, a count and a distance target yields one row for each.
-- Values keep the unit and the printed spelling (target_text); dates are separate: deadline (by), application (from),
-- wording validity. A relative deadline ("within six months of ...") is stored as a metric, never converted to a date.
IF OBJECT_ID(N'wds.charging_obligations',N'U') IS NULL
CREATE TABLE wds.charging_obligations (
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
 addressee varchar(32) NOT NULL,
 scope_code varchar(64) NOT NULL,
 road_scope nvarchar(512) NOT NULL,
 metric_code varchar(48) NOT NULL,          -- NONE when the provision has no numeric target
 comparator varchar(8) NULL,                -- MIN, MAX or EXACT as written; NULL when metric_code is NONE
 target_value decimal(18,4) NULL,
 target_unit nvarchar(128) NULL,            -- original unit, not converted
 target_text nvarchar(128) NULL,            -- value as printed in the act
 period_code varchar(16) NOT NULL,          -- D<yyyymmdd> deadline, A<yyyymmdd> application, or NONE
 deadline_date date NULL,                   -- "by <date>": only when the date is written in the quote
 deadline_text nvarchar(256) NULL,
 application_date date NULL,                -- "from <date>": only when written in the quote
 wording_valid_from date NULL,
 wording_valid_to date NULL,
 public_known_date date NOT NULL,
 quote_original nvarchar(max) NOT NULL,
 condition_note nvarchar(2048) NULL,
 quality_flag varchar(160) NOT NULL,
 CONSTRAINT PK_charging_obligations PRIMARY KEY (source_id, source_snapshot_sha256, obligation_id),
 CONSTRAINT UQ_charging_obligations_natural UNIQUE
  (source_id, act_code, provision, obligation_type, scope_code, metric_code, period_code, event_code),
 CONSTRAINT FK_co_snapshot FOREIGN KEY (source_id, source_snapshot_sha256)
  REFERENCES wds.source_snapshots(source_id, snapshot_sha256),
 CONSTRAINT FK_co_event FOREIGN KEY (source_id, event_snapshot_sha256, event_code)
  REFERENCES wds.policy_events(source_id, source_snapshot_sha256, event_code),
 CONSTRAINT CK_co_jurisdiction CHECK (jurisdiction IN ('EU','IT')),
 CONSTRAINT CK_co_comparator CHECK (comparator IS NULL OR comparator IN ('MIN','MAX','EXACT')),
 CONSTRAINT CK_co_target CHECK ((metric_code = 'NONE' AND target_value IS NULL AND comparator IS NULL)
                             OR (metric_code <> 'NONE' AND target_value IS NOT NULL AND target_unit IS NOT NULL AND comparator IS NOT NULL)),
 CONSTRAINT CK_co_value CHECK (target_value IS NULL OR target_value > 0),
 CONSTRAINT CK_co_wording CHECK (wording_valid_to IS NULL OR wording_valid_from IS NULL OR wording_valid_to >= wording_valid_from)
);
GO
-- Forecast-safe read: for each obligation key, the latest wording already published on @as_of.
-- period_code is not in the partition so that a replaced wording with a new date supersedes the old one.
-- "Published" is not "in force": filter application_date and deadline_date separately; wording_valid_to is hidden
-- because it comes from a later act.
CREATE OR ALTER FUNCTION wds.charging_obligations_known_at (@as_of date)
RETURNS TABLE AS RETURN
SELECT source_id, source_snapshot_sha256, obligation_id, act_code, event_code, jurisdiction, territory, provision,
       obligation_type, addressee, scope_code, road_scope, metric_code, comparator, target_value, target_unit,
       target_text, period_code, deadline_date, deadline_text, application_date, public_known_date, quality_flag
FROM (
 SELECT *, ROW_NUMBER() OVER (
   PARTITION BY source_id, act_code, provision, obligation_type, scope_code, metric_code
   ORDER BY public_known_date DESC, wording_valid_from DESC) AS rn
 FROM wds.charging_obligations
 WHERE public_known_date <= @as_of
) w
WHERE rn = 1;
GO
