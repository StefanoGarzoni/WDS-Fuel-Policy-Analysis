-- EU fleet-wide CO2 targets for new light-duty vehicles, per legal provision, wording, vehicle category and metric
-- (Regulations (EC) No 443/2009, (EU) No 510/2011, (EU) 2019/631 and the acts amending them).
-- Legal events live in wds.policy_events (049). act_code is the regulation whose text holds the provision;
-- event_code is the act that set this wording (the regulation itself or an amending act).
-- Values keep the printed spelling (target_text) and the original unit; no conversion between NEDC and WLTP.
-- applies_from_year/applies_to_year only when the year is written in the quote. Wording validity is separate:
-- wording_valid_from = entry into force of the setting act; wording_valid_to = day before a later act replaced or
-- deleted the wording, or the end of validity of a repealed regulation. wording_ended_known_date = Official Journal
-- publication of that replacing, deleting or repealing act (when the end became public).
IF OBJECT_ID(N'wds.fleet_co2_targets',N'U') IS NULL
CREATE TABLE wds.fleet_co2_targets (
 source_id varchar(64) NOT NULL,
 source_snapshot_sha256 char(64) NOT NULL,
 target_id varchar(32) NOT NULL,
 act_code varchar(64) NOT NULL,
 event_code varchar(128) NOT NULL,
 event_snapshot_sha256 char(64) NOT NULL,
 provision varchar(64) NOT NULL,
 vehicle_category varchar(8) NOT NULL,      -- M1 passenger cars, N1 light commercial vehicles
 metric_code varchar(48) NOT NULL,
 target_value decimal(18,4) NOT NULL,
 target_unit nvarchar(128) NOT NULL,        -- original unit, not converted
 target_text nvarchar(128) NOT NULL,        -- value as printed in the act
 period_code varchar(16) NOT NULL,          -- Y<yyyy> first year written in the quote, or NONE
 applies_from_year smallint NULL,
 applies_to_year smallint NULL,
 wording_valid_from date NOT NULL,
 wording_valid_to date NULL,
 wording_ended_known_date date NULL,
 public_known_date date NOT NULL,
 quote_original nvarchar(max) NOT NULL,
 condition_note nvarchar(2048) NULL,
 quality_flag varchar(160) NOT NULL,
 CONSTRAINT PK_fleet_co2_targets PRIMARY KEY (source_id, source_snapshot_sha256, target_id),
 CONSTRAINT UQ_fleet_co2_targets_natural UNIQUE
  (source_id, act_code, provision, vehicle_category, metric_code, period_code, event_code),
 CONSTRAINT FK_fct_snapshot FOREIGN KEY (source_id, source_snapshot_sha256)
  REFERENCES wds.source_snapshots(source_id, snapshot_sha256),
 CONSTRAINT FK_fct_event FOREIGN KEY (source_id, event_snapshot_sha256, event_code)
  REFERENCES wds.policy_events(source_id, source_snapshot_sha256, event_code),
 CONSTRAINT CK_fct_category CHECK (vehicle_category IN ('M1','N1')),
 CONSTRAINT CK_fct_value CHECK (target_value > 0),
 CONSTRAINT CK_fct_years CHECK (applies_to_year IS NULL OR (applies_from_year IS NOT NULL AND applies_to_year >= applies_from_year)),
 CONSTRAINT CK_fct_period CHECK ((period_code = 'NONE' AND applies_from_year IS NULL)
                              OR period_code = 'Y' + CAST(applies_from_year AS varchar(4))),
 CONSTRAINT CK_fct_wording CHECK (wording_valid_to IS NULL OR wording_valid_to >= wording_valid_from),
 CONSTRAINT CK_fct_ended CHECK ((wording_valid_to IS NULL AND wording_ended_known_date IS NULL)
                             OR (wording_valid_to IS NOT NULL AND wording_ended_known_date > public_known_date))
);
GO
-- Forecast-safe read: for each target key, the latest wording already published on @as_of and not yet replaced,
-- deleted or repealed by an act published on or before @as_of. "Published" is not "in force": filter
-- applies_from_year separately; wording_valid_to is hidden because it comes from a later act.
CREATE OR ALTER FUNCTION wds.fleet_co2_targets_known_at (@as_of date)
RETURNS TABLE AS RETURN
SELECT source_id, source_snapshot_sha256, target_id, act_code, event_code, provision, vehicle_category, metric_code,
       target_value, target_unit, target_text, period_code, applies_from_year, applies_to_year, public_known_date,
       quality_flag
FROM (
 SELECT *, ROW_NUMBER() OVER (
   PARTITION BY source_id, act_code, provision, vehicle_category, metric_code, period_code
   ORDER BY public_known_date DESC, wording_valid_from DESC) AS rn
 FROM wds.fleet_co2_targets
 WHERE public_known_date <= @as_of
   AND (wording_ended_known_date IS NULL OR wording_ended_known_date > @as_of)
) w
WHERE rn = 1;
GO
