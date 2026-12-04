-- MIMIT press items (Category 5 official-press, S07 2026-12-04). Additive: depends on 001 and 049 and changes neither;
-- legal acts stay in wds.policy_events and are only referenced. A press item is the publisher's statement, not a
-- confirmed event. Text and dates stay as published; published_date is the visible page date (precision 'day', D15)
-- and available_from_date (published_date + 1 day, Europe/Rome) is the only time a forecasting join may use.
-- event_date is a photo-caption statement (event_date_rule_v1), published_at_source a verbatim markup attribute:
-- neither is a release time. Retrieval time is wds.source_snapshots.retrieved_at of the item page.
-- item_url is nvarchar(400), not the S06 proposal nvarchar(1024): with 1024 the keys below exceed the 1700-byte
-- index key limit (D16 types proven on the disposable database; longest URL 253 characters). Keys that carry
-- item_url are NONCLUSTERED because they exceed the 900-byte clustered limit.
IF OBJECT_ID(N'wds.news_events',N'U') IS NULL
CREATE TABLE wds.news_events (
 source_id varchar(64) NOT NULL,
 source_snapshot_sha256 char(64) NOT NULL,          -- item page
 publisher nvarchar(128) NOT NULL,
 publisher_country char(2) NOT NULL,
 item_url nvarchar(400) NOT NULL,
 source_item_id int NOT NULL,                        -- Joomla article id
 title nvarchar(1024) NOT NULL,
 body_text nvarchar(max) NOT NULL,
 body_utf8_valid bit NOT NULL,                       -- 0 only where the stored page is not valid UTF-8 (OP-005)
 section nvarchar(128) NOT NULL,
 tags nvarchar(512) NULL,
 attachment_urls nvarchar(max) NULL,                 -- as linked, not downloaded
 published_text nvarchar(64) NOT NULL,
 published_date date NOT NULL,
 published_at_source varchar(32) NOT NULL,           -- markup datetime attribute verbatim; not used for timing (D15)
 published_at_precision varchar(8) NOT NULL,
 available_from_date date NOT NULL,
 modified_text nvarchar(64) NULL,
 modified_at_source varchar(32) NULL,
 listing_date date NOT NULL,
 listing_snapshot_sha256 char(64) NOT NULL,
 event_date date NULL,
 event_date_status varchar(32) NOT NULL,
 event_date_quoted nvarchar(256) NULL,
 event_date_rule_version varchar(32) NOT NULL,
 snapshot_file nvarchar(500) NOT NULL,
 CONSTRAINT PK_news_events PRIMARY KEY NONCLUSTERED (source_id, source_snapshot_sha256, item_url),
 CONSTRAINT UQ_news_events_natural UNIQUE NONCLUSTERED (source_id, publisher, item_url, published_date),
 CONSTRAINT FK_news_events_snapshot FOREIGN KEY (source_id, source_snapshot_sha256)
  REFERENCES wds.source_snapshots(source_id, snapshot_sha256),
 CONSTRAINT FK_news_events_listing_snapshot FOREIGN KEY (source_id, listing_snapshot_sha256)
  REFERENCES wds.source_snapshots(source_id, snapshot_sha256),
 CONSTRAINT CK_news_events_precision CHECK (published_at_precision = 'day'),
 CONSTRAINT CK_news_events_available CHECK (available_from_date = DATEADD(day, 1, published_date)),
 CONSTRAINT CK_news_events_event_date CHECK ((event_date IS NULL AND event_date_status <> 'extracted')
  OR (event_date IS NOT NULL AND event_date_status = 'extracted' AND event_date_quoted IS NOT NULL AND event_date <= published_date)),
 CONSTRAINT CK_news_events_modified CHECK ((modified_text IS NULL AND modified_at_source IS NULL)
  OR (modified_text IS NOT NULL AND modified_at_source IS NOT NULL)),
 CONSTRAINT CK_news_events_text CHECK (LEN(item_url) > 0 AND LEN(title) > 0 AND LEN(body_text) > 0 AND LEN(publisher) > 0)
);
GO
-- Confirmed press item -> act links only (D15). The act and its legal dates are read from the linked 049 row, never
-- from press text; the link is act-level (OP-011).
IF OBJECT_ID(N'wds.news_event_act_links',N'U') IS NULL
CREATE TABLE wds.news_event_act_links (
 source_id varchar(64) NOT NULL,
 source_snapshot_sha256 char(64) NOT NULL,
 item_url nvarchar(400) NOT NULL,
 citation_where varchar(16) NOT NULL,
 citation_kind varchar(16) NOT NULL,
 quoted_text nvarchar(512) NOT NULL,
 act_key varchar(64) NOT NULL,
 match_basis varchar(64) NOT NULL,
 linked_source_id varchar(64) NOT NULL,
 linked_source_snapshot_sha256 char(64) NOT NULL,
 linked_event_code varchar(128) NOT NULL,
 linked_event_title nvarchar(1024) NOT NULL,
 link_status varchar(16) NOT NULL,
 evidence_basis varchar(64) NOT NULL,
 evidence nvarchar(max) NOT NULL,
 CONSTRAINT PK_news_event_act_links PRIMARY KEY NONCLUSTERED
  (source_id, source_snapshot_sha256, item_url, act_key, linked_source_id, linked_event_code),
 CONSTRAINT FK_news_event_act_links_item FOREIGN KEY (source_id, source_snapshot_sha256, item_url)
  REFERENCES wds.news_events(source_id, source_snapshot_sha256, item_url),
 CONSTRAINT FK_news_event_act_links_act FOREIGN KEY (linked_source_id, linked_source_snapshot_sha256, linked_event_code)
  REFERENCES wds.policy_events(source_id, source_snapshot_sha256, event_code),
 CONSTRAINT CK_news_event_act_links_status CHECK (link_status = 'confirmed'),
 CONSTRAINT CK_news_event_act_links_text CHECK (LEN(quoted_text) > 0 AND LEN(evidence) > 0 AND linked_source_id <> source_id)
);
GO
-- Derived relevance class per rule version (D10 keyword rule); one adopted rule per item (D15: v2).
IF OBJECT_ID(N'wds.news_event_relevance',N'U') IS NULL
CREATE TABLE wds.news_event_relevance (
 source_id varchar(64) NOT NULL,
 source_snapshot_sha256 char(64) NOT NULL,
 item_url nvarchar(400) NOT NULL,
 rule_version varchar(32) NOT NULL,
 rule_file_sha256 char(64) NOT NULL,
 is_adopted_rule bit NOT NULL,
 relevance_class varchar(16) NOT NULL,
 fuel_terms nvarchar(512) NULL,
 ignored_fuel_terms nvarchar(512) NULL,
 energy_terms nvarchar(512) NULL,
 energy_terms_body_only nvarchar(512) NULL,
 matched_in varchar(32) NULL,
 exclusion_reason nvarchar(256) NULL,
 owner_review varchar(32) NOT NULL,
 CONSTRAINT PK_news_event_relevance PRIMARY KEY NONCLUSTERED (source_id, source_snapshot_sha256, item_url, rule_version),
 CONSTRAINT FK_news_event_relevance_item FOREIGN KEY (source_id, source_snapshot_sha256, item_url)
  REFERENCES wds.news_events(source_id, source_snapshot_sha256, item_url),
 CONSTRAINT CK_news_event_relevance_class CHECK (relevance_class IN ('fuel', 'energy', 'not_relevant')),
 CONSTRAINT CK_news_event_relevance_exclusion CHECK ((relevance_class = 'not_relevant' AND exclusion_reason IS NOT NULL)
  OR (relevance_class <> 'not_relevant' AND exclusion_reason IS NULL)),
 CONSTRAINT CK_news_event_relevance_rule_sha CHECK (rule_file_sha256 COLLATE Latin1_General_BIN2 NOT LIKE '%[^0-9a-f]%')
);
GO
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'UX_news_event_relevance_adopted' AND object_id = OBJECT_ID(N'wds.news_event_relevance'))
CREATE UNIQUE INDEX UX_news_event_relevance_adopted ON wds.news_event_relevance (source_id, source_snapshot_sha256, item_url)
 WHERE is_adopted_rule = 1;
GO
-- Companion lineage of the snapshot rows in wds.source_snapshots (001, unchanged): original URL, file kind and size,
-- the raw manifest that lists the file and the GitHub Release asset that stores it (D14, D16).
IF OBJECT_ID(N'wds.news_snapshot_lineage',N'U') IS NULL
CREATE TABLE wds.news_snapshot_lineage (
 source_id varchar(64) NOT NULL,
 snapshot_sha256 char(64) NOT NULL,
 url nvarchar(1024) NOT NULL,
 kind varchar(16) NOT NULL,
 bytes bigint NOT NULL,
 snapshot_manifest nvarchar(256) NOT NULL,
 release_tag nvarchar(128) NOT NULL,
 release_asset_name nvarchar(256) NOT NULL,
 release_asset_id bigint NOT NULL,
 release_asset_sha256 char(64) NOT NULL,
 CONSTRAINT PK_news_snapshot_lineage PRIMARY KEY (source_id, snapshot_sha256),
 CONSTRAINT FK_news_snapshot_lineage_snapshot FOREIGN KEY (source_id, snapshot_sha256)
  REFERENCES wds.source_snapshots(source_id, snapshot_sha256),
 CONSTRAINT CK_news_snapshot_lineage_kind CHECK (kind IN ('item', 'listing')),
 CONSTRAINT CK_news_snapshot_lineage_values CHECK (bytes > 0 AND release_asset_id > 0
  AND release_asset_sha256 COLLATE Latin1_General_BIN2 NOT LIKE '%[^0-9a-f]%')
);
GO
-- Publication-safe reads. An item is visible on @as_of only from its available_from_date (the Europe/Rome day after
-- the visible publication date). event_date, published_at_source, modified_* and listing_date are never filters;
-- retrieved_at_utc is provenance (when the page was downloaded), not a visibility time.
CREATE OR ALTER FUNCTION wds.news_events_known_at (@as_of date)
RETURNS TABLE AS RETURN
SELECT n.source_id, n.source_snapshot_sha256, n.item_url, n.publisher, n.publisher_country, n.title, n.published_date,
       n.published_at_precision, n.available_from_date, n.event_date, n.event_date_status, s.retrieved_at AS retrieved_at_utc
FROM wds.news_events n
JOIN wds.source_snapshots s ON s.source_id = n.source_id AND s.snapshot_sha256 = n.source_snapshot_sha256
WHERE n.available_from_date <= @as_of;
GO
-- Adopted relevance class (is_adopted_rule = 1) of the items visible on @as_of.
CREATE OR ALTER FUNCTION wds.news_event_relevance_known_at (@as_of date)
RETURNS TABLE AS RETURN
SELECT r.source_id, r.source_snapshot_sha256, r.item_url, r.rule_version, r.relevance_class, r.matched_in,
       n.published_date, n.available_from_date
FROM wds.news_event_relevance r
JOIN wds.news_events n ON n.source_id = r.source_id AND n.source_snapshot_sha256 = r.source_snapshot_sha256
 AND n.item_url = r.item_url
WHERE r.is_adopted_rule = 1 AND n.available_from_date <= @as_of;
GO
-- A link is visible only when both the press item and the linked act are public on @as_of; the act's effective date
-- comes from 049 (it may lie before or after either date and is never a filter).
CREATE OR ALTER FUNCTION wds.news_event_act_links_known_at (@as_of date)
RETURNS TABLE AS RETURN
SELECT l.source_id, l.source_snapshot_sha256, l.item_url, l.act_key, l.linked_source_id, l.linked_event_code,
       n.available_from_date, e.public_known_date AS act_public_known_date, e.effective_date AS act_effective_date
FROM wds.news_event_act_links l
JOIN wds.news_events n ON n.source_id = l.source_id AND n.source_snapshot_sha256 = l.source_snapshot_sha256
 AND n.item_url = l.item_url
JOIN wds.policy_events e ON e.source_id = l.linked_source_id AND e.source_snapshot_sha256 = l.linked_source_snapshot_sha256
 AND e.event_code = l.linked_event_code
WHERE n.available_from_date <= @as_of AND e.public_known_date <= @as_of;
GO
