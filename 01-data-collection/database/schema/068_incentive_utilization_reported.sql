-- Incentive utilization figures printed in official text (press releases), one row per printed figure.
-- Keeps the printed value, its original unit and the source's own approximation word ("quasi", "oltre").
-- Shares and amounts of different scopes overlap: never sum across rows. Allocations are not stored here
-- (they belong to wds.incentive_funding). Depends on 001 only; 052 is unchanged.
IF OBJECT_ID(N'wds.incentive_utilization_reported',N'U') IS NULL
CREATE TABLE wds.incentive_utilization_reported (
 source_id varchar(64) NOT NULL,
 source_snapshot_sha256 char(64) NOT NULL,
 observation_id varchar(16) NOT NULL,
 program_code varchar(128) NOT NULL,
 funding_year smallint NULL,              -- only where the text names the plan year
 scope varchar(32) NOT NULL,              -- e.g. ALL_VEHICLES, M1_ELECTRIC_0_20, TAXI_NCC, RETROFIT
 segment nvarchar(128) NOT NULL,          -- population the figure refers to, source wording
 measure_code varchar(64) NOT NULL,
 value decimal(19,4) NOT NULL,            -- printed number in the printed unit, no rescaling
 unit varchar(16) NOT NULL,
 value_qualifier varchar(16) NOT NULL,    -- EXACT or the source's word: QUASI, OLTRE, CIRCA
 reference_date date NULL,                -- date the figure refers to, only where the text states it
 reference_date_basis varchar(48) NOT NULL,
 published_date date NOT NULL,            -- page date (Europe/Rome calendar day), time not stated
 retrieved_at_utc datetime2(0) NOT NULL,
 source_text nvarchar(800) NOT NULL,      -- verbatim fragment that prints the value
 extraction_method varchar(64) NOT NULL,
 quality_flag varchar(64) NULL,
 CONSTRAINT PK_incentive_utilization_reported PRIMARY KEY(source_id,source_snapshot_sha256,observation_id),
 CONSTRAINT UQ_incentive_utilization_reported_natural UNIQUE(source_id,source_snapshot_sha256,program_code,scope,segment,measure_code),
 CONSTRAINT FK_incentive_utilization_reported_snapshot FOREIGN KEY(source_id,source_snapshot_sha256)
  REFERENCES wds.source_snapshots(source_id,snapshot_sha256),
 CONSTRAINT CK_incentive_utilization_reported_value CHECK(value>=0),
 CONSTRAINT CK_incentive_utilization_reported_unit CHECK(unit IN('bookings','EUR','EUR million','percent','fraction')),
 CONSTRAINT CK_incentive_utilization_reported_qualifier CHECK(value_qualifier IN('EXACT','QUASI','OLTRE','CIRCA')),
 CONSTRAINT CK_incentive_utilization_reported_refdate CHECK((reference_date IS NULL AND reference_date_basis='NOT_STATED')
  OR (reference_date IS NOT NULL AND reference_date_basis IN('STATED','STATED_DAY_MONTH_YEAR_FROM_PAGE_DATE')))
);
GO
-- Leakage-safe: a figure is known from the end of its publication day. 00:00 UTC of the next day is after
-- the end of the Europe/Rome calendar day, so no figure is exposed before it was public.
CREATE OR ALTER FUNCTION wds.incentive_utilization_reported_known_at(@as_of_utc datetime2(0)) RETURNS TABLE AS RETURN
SELECT * FROM wds.incentive_utilization_reported
WHERE DATEADD(day,1,CAST(published_date AS datetime2(0))) <= @as_of_utc;
GO
