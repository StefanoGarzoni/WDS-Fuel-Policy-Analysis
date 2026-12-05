-- OPEC releases, decision statements and production-table cells (Category 5 opec-decisions, S07 2026-12-05).
-- Additive: depends only on 001 (wds.data_sources, wds.source_snapshots) and changes nothing there; wds.policy_events is
-- not used (OPEC decisions are not legal acts of a jurisdiction in this study). D19: only minimal attributed facts, no full
-- text; every row carries the attribution "Source: OPEC. (c) OPEC (...)". The OPEC files stay on the owner's PC; snapshot
-- rows hold only their SHA-256, path, URL and size (wds.market_event_snapshot_lineage, storage owner_local_only (D19)).
-- Times stay separate: published_date (listing card date), available_from_date (published_date + 1 day, Europe/Rome, D21:
-- the only time a forecasting join may use), event_date (meeting, only by event_date_rule_v1, D20), effective_from and
-- table periods (as printed, month or day precision kept as text), retrieved_at_utc (owner's save time, provenance only).
-- Values and units as printed (D20): value_text / quantity_text verbatim, value_numeric / quantity_value the printed number,
-- unit printed or inferred tb/d (unit_source); nothing converted.
IF OBJECT_ID(N'wds.market_events',N'U') IS NULL
CREATE TABLE wds.market_events (
 source_id varchar(64) NOT NULL,
 release_key varchar(64) NOT NULL,                  -- URL slug
 url nvarchar(400) NOT NULL,
 series varchar(32) NOT NULL,                       -- selection series (D18 O1)
 headline nvarchar(512) NOT NULL,                   -- verbatim
 meeting_body varchar(16) NOT NULL,
 meeting_number int NULL,                           -- as found in the headline
 extraordinary bit NOT NULL,
 published_date date NOT NULL,
 available_from_date date NOT NULL,
 event_date date NULL,
 event_date_phrase nvarchar(128) NULL,              -- verbatim
 event_date_rule varchar(32) NOT NULL,
 place nvarchar(128) NOT NULL,
 retrieved_at_utc datetime2(0) NOT NULL,
 source_snapshot_sha256 char(64) NOT NULL,          -- release page
 snapshot_file nvarchar(500) NOT NULL,              -- path inside the local snapshot (D19)
 attribution nvarchar(128) NOT NULL,
 CONSTRAINT PK_market_events PRIMARY KEY (source_id, release_key),
 CONSTRAINT UQ_market_events_page UNIQUE (source_id, source_snapshot_sha256),
 CONSTRAINT FK_market_events_snapshot FOREIGN KEY (source_id, source_snapshot_sha256)
  REFERENCES wds.source_snapshots(source_id, snapshot_sha256),
 CONSTRAINT CK_market_events_available CHECK (available_from_date = DATEADD(day, 1, published_date)),
 CONSTRAINT CK_market_events_event_date CHECK ((event_date IS NULL AND event_date_phrase IS NULL)
  OR (event_date IS NOT NULL AND event_date_phrase IS NOT NULL AND event_date <= published_date)),
 CONSTRAINT CK_market_events_rule CHECK (event_date_rule = 'event_date_rule_v1'),
 CONSTRAINT CK_market_events_body CHECK (meeting_body IN ('conference', 'onomm', 'jmmc', 'other')),
 CONSTRAINT CK_market_events_text CHECK (LEN(release_key) > 0 AND LEN(url) > 0 AND LEN(headline) > 0
  AND attribution = N'Source: OPEC. ' + NCHAR(169) + N' OPEC (Organization of the Petroleum Exporting Countries)')
);
GO
-- One row per decision clause of a release text (normalization_rules_v2, D22 item 1). statement_text is one verbatim
-- clause of at most 240 characters (D19). certifiable follows the owner's review of the v2 sample (OD-020).
IF OBJECT_ID(N'wds.market_event_decisions',N'U') IS NULL
CREATE TABLE wds.market_event_decisions (
 source_id varchar(64) NOT NULL,
 release_key varchar(64) NOT NULL,
 decision_index int NOT NULL,
 decision_type varchar(16) NOT NULL,
 statement_text nvarchar(240) NOT NULL,
 quantity_text nvarchar(64) NULL,                   -- as printed
 unit_text nvarchar(64) NULL,                       -- as printed
 quantity_value decimal(19,4) NULL,                 -- printed number, not converted
 effective_from_phrase nvarchar(128) NULL,          -- verbatim
 effective_from varchar(10) NULL,                   -- YYYY-MM or YYYY-MM-DD, only when the phrase prints the year
 published_date date NOT NULL,
 source_snapshot_sha256 char(64) NOT NULL,
 extraction_rule varchar(32) NOT NULL,
 owner_review varchar(32) NOT NULL,
 certifiable bit NOT NULL,
 attribution nvarchar(128) NOT NULL,
 CONSTRAINT PK_market_event_decisions PRIMARY KEY (source_id, release_key, decision_index),
 CONSTRAINT FK_market_event_decisions_event FOREIGN KEY (source_id, release_key)
  REFERENCES wds.market_events(source_id, release_key),
 CONSTRAINT FK_market_event_decisions_snapshot FOREIGN KEY (source_id, source_snapshot_sha256)
  REFERENCES wds.source_snapshots(source_id, snapshot_sha256),
 CONSTRAINT CK_market_event_decisions_type CHECK (decision_type IN ('increase', 'decrease', 'level', 'maintain', 'extension',
  'compensation', 'reaffirmation', 'adjustment', 'other')),
 CONSTRAINT CK_market_event_decisions_index CHECK (decision_index >= 1),
 CONSTRAINT CK_market_event_decisions_quantity CHECK ((quantity_text IS NULL AND unit_text IS NULL AND quantity_value IS NULL)
  OR (quantity_text IS NOT NULL AND unit_text IS NOT NULL AND quantity_value IS NOT NULL)),
 CONSTRAINT CK_market_event_decisions_effective CHECK (effective_from IS NULL OR (effective_from_phrase IS NOT NULL
  AND (effective_from LIKE '[12][0-9][0-9][0-9]-[01][0-9]' OR effective_from LIKE '[12][0-9][0-9][0-9]-[01][0-9]-[0-3][0-9]')
  AND TRY_CONVERT(date, IIF(LEN(effective_from) = 7, effective_from + '-01', effective_from), 23) IS NOT NULL)),
 CONSTRAINT CK_market_event_decisions_review CHECK (owner_review IN ('not_reviewed', 'sample_checked_ok', 'accepted_by_sample', 'checked_not_ok')
  AND certifiable = IIF(owner_review IN ('sample_checked_ok', 'accepted_by_sample'), 1, 0)),
 CONSTRAINT CK_market_event_decisions_text CHECK (LEN(statement_text) > 0 AND extraction_rule = 'normalization_rules_v2'
  AND attribution = N'Source: OPEC. ' + NCHAR(169) + N' OPEC (Organization of the Petroleum Exporting Countries)')
);
GO
-- One row per production-table value cell (S04 cell key: table_ref, row, col). Labels, headers and values as printed;
-- country_code (ISO 3166-1 alpha-3) or group_code by normalization_rules_v1, membership not reconstructed. Periods only
-- when the header states them (OD-021). certifiable = 0 exactly where flag is set (OD-013 row, OD-018 tables, D22 item 2).
IF OBJECT_ID(N'wds.market_event_quantities',N'U') IS NULL
CREATE TABLE wds.market_event_quantities (
 source_id varchar(64) NOT NULL,
 release_key varchar(64) NOT NULL,
 table_ref nvarchar(128) NOT NULL,
 row int NOT NULL,
 col int NOT NULL,                                  -- value column, 0 = first after the row label
 page int NULL,
 table_role varchar(40) NOT NULL,
 row_label nvarchar(128) NOT NULL,                  -- as printed
 entity_type varchar(16) NOT NULL,
 country_code char(3) NULL,
 group_code varchar(16) NULL,
 column_label nvarchar(256) NOT NULL,               -- as printed
 measure varchar(32) NOT NULL,
 period_label nvarchar(128) NULL,                   -- verbatim part of the header
 period_start char(7) NULL,                         -- YYYY-MM
 period_end char(7) NULL,                           -- YYYY-MM
 effective_from varchar(10) NULL,                   -- YYYY-MM or YYYY-MM-DD as printed
 period_rule varchar(32) NULL,
 value_text nvarchar(64) NOT NULL,                  -- as printed
 value_numeric decimal(19,4) NULL,                  -- printed number; NULL for '-' and 'na.'
 unit nvarchar(16) NOT NULL,
 unit_source varchar(8) NOT NULL,
 reading varchar(32) NOT NULL,
 file_sha256 char(64) NOT NULL,                     -- HTML page, PDF or image the cell was read from
 flag nvarchar(128) NULL,
 note nvarchar(256) NULL,
 certifiable bit NOT NULL,
 attribution nvarchar(128) NOT NULL,
 CONSTRAINT PK_market_event_quantities PRIMARY KEY (source_id, release_key, table_ref, row, col),
 CONSTRAINT FK_market_event_quantities_event FOREIGN KEY (source_id, release_key)
  REFERENCES wds.market_events(source_id, release_key),
 CONSTRAINT FK_market_event_quantities_file FOREIGN KEY (source_id, file_sha256)
  REFERENCES wds.source_snapshots(source_id, snapshot_sha256),
 CONSTRAINT CK_market_event_quantities_cell CHECK (row >= 0 AND col >= 0 AND (page IS NULL OR page >= 1)),
 CONSTRAINT CK_market_event_quantities_entity CHECK ((entity_type = 'country' AND country_code IS NOT NULL AND group_code IS NULL)
  OR (entity_type = 'group' AND country_code IS NULL AND group_code IS NOT NULL)),
 CONSTRAINT CK_market_event_quantities_measure CHECK (measure IN ('required_production', 'reference_production', 'adjustment',
  'production_level', 'voluntary_adjustment', 'compensation', 'quota', 'increase', 'decrease', 'other')),
 -- months stay YYYY-MM text (no invented day); each must still be a real month or date
 CONSTRAINT CK_market_event_quantities_period CHECK ((period_start IS NULL OR (period_start LIKE '[12][0-9][0-9][0-9]-[01][0-9]'
   AND TRY_CONVERT(date, period_start + '-01', 23) IS NOT NULL))
  AND (period_end IS NULL OR (period_end LIKE '[12][0-9][0-9][0-9]-[01][0-9]' AND TRY_CONVERT(date, period_end + '-01', 23) IS NOT NULL))
  AND (period_start IS NULL OR period_end IS NULL OR period_start <= period_end)
  AND (effective_from IS NULL OR ((effective_from LIKE '[12][0-9][0-9][0-9]-[01][0-9]' OR effective_from LIKE '[12][0-9][0-9][0-9]-[01][0-9]-[0-3][0-9]')
   AND TRY_CONVERT(date, IIF(LEN(effective_from) = 7, effective_from + '-01', effective_from), 23) IS NOT NULL))
  AND ((period_label IS NULL AND period_rule IS NULL AND period_start IS NULL AND period_end IS NULL AND effective_from IS NULL)
   OR (period_label IS NOT NULL AND period_rule IS NOT NULL))),
 CONSTRAINT CK_market_event_quantities_unit CHECK (unit_source IN ('printed', 'inferred') AND (unit_source = 'printed' OR unit = N'tb/d')),
 CONSTRAINT CK_market_event_quantities_reading CHECK (reading IN ('html_cells', 'pdf_words', 'pdf_words_paired_by_order', 'transcribed_from_image')),
 CONSTRAINT CK_market_event_quantities_certifiable CHECK ((flag IS NULL AND certifiable = 1) OR (flag IS NOT NULL AND certifiable = 0)),
 CONSTRAINT CK_market_event_quantities_text CHECK (LEN(value_text) > 0
  AND attribution = N'Source: OPEC. ' + NCHAR(169) + N' OPEC (Organization of the Petroleum Exporting Countries)')
);
GO
-- Companion lineage of the snapshot rows in wds.source_snapshots (001, unchanged) for opec-decisions: original URL (none
-- for page images), manifest kind, the release page that holds or links the file, size, the committed raw manifest that
-- lists it, and where the bytes are: only on the owner's PC (D19, opec.org terms 6.ii/6.iii); no GitHub Release asset.
IF OBJECT_ID(N'wds.market_event_snapshot_lineage',N'U') IS NULL
CREATE TABLE wds.market_event_snapshot_lineage (
 source_id varchar(64) NOT NULL,
 snapshot_sha256 char(64) NOT NULL,
 url nvarchar(1024) NULL,
 kind varchar(16) NOT NULL,
 linked_from nvarchar(500) NULL,
 bytes bigint NOT NULL,
 saved_by nvarchar(128) NOT NULL,
 saving_method varchar(64) NOT NULL,
 snapshot_manifest nvarchar(256) NOT NULL,
 storage varchar(32) NOT NULL,
 CONSTRAINT PK_market_event_snapshot_lineage PRIMARY KEY (source_id, snapshot_sha256),
 CONSTRAINT FK_market_event_snapshot_lineage_snapshot FOREIGN KEY (source_id, snapshot_sha256)
  REFERENCES wds.source_snapshots(source_id, snapshot_sha256),
 CONSTRAINT CK_market_event_snapshot_lineage_kind CHECK (kind IN ('release_page', 'attachment', 'page_asset')
  AND (kind = 'page_asset' OR url IS NOT NULL) AND (kind = 'release_page' OR linked_from IS NOT NULL)),
 CONSTRAINT CK_market_event_snapshot_lineage_values CHECK (bytes > 0 AND storage = 'owner_local_only (D19)'
  AND snapshot_manifest LIKE N'SNAPSHOT[_]MANIFEST[_]%.csv')
);
GO
-- Publication-safe reads (D21). A release, its decisions and its table cells are visible on @as_of only from its
-- available_from_date (the Europe/Rome day after the publication date). event_date, effective_from, table periods and
-- retrieved_at_utc are never filters.
CREATE OR ALTER FUNCTION wds.market_events_known_at (@as_of date)
RETURNS TABLE AS RETURN
SELECT e.source_id, e.release_key, e.url, e.series, e.headline, e.meeting_body, e.meeting_number, e.extraordinary,
       e.published_date, e.available_from_date, e.event_date, e.event_date_phrase, e.retrieved_at_utc,
       e.source_snapshot_sha256, e.attribution
FROM wds.market_events e
WHERE e.available_from_date <= @as_of;
GO
CREATE OR ALTER FUNCTION wds.market_event_decisions_known_at (@as_of date)
RETURNS TABLE AS RETURN
SELECT d.source_id, d.release_key, d.decision_index, d.decision_type, d.statement_text, d.quantity_text, d.unit_text,
       d.quantity_value, d.effective_from_phrase, d.effective_from, d.certifiable, e.published_date, e.available_from_date,
       d.attribution
FROM wds.market_event_decisions d
JOIN wds.market_events e ON e.source_id = d.source_id AND e.release_key = d.release_key
WHERE e.available_from_date <= @as_of;
GO
CREATE OR ALTER FUNCTION wds.market_event_quantities_known_at (@as_of date)
RETURNS TABLE AS RETURN
SELECT q.source_id, q.release_key, q.table_ref, q.row, q.col, q.row_label, q.entity_type, q.country_code, q.group_code,
       q.column_label, q.measure, q.period_label, q.period_start, q.period_end, q.effective_from, q.value_text,
       q.value_numeric, q.unit, q.unit_source, q.certifiable, e.published_date, e.available_from_date, q.attribution
FROM wds.market_event_quantities q
JOIN wds.market_events e ON e.source_id = q.source_id AND e.release_key = q.release_key
WHERE e.available_from_date <= @as_of;
GO
