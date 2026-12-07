-- EU energy-sanctions provisions and act regimes (Category 5 eu-sanctions). Additive: the act events live in
-- wds.policy_events (049, unchanged); these tables only reference them. Text, product terms, CN codes and dated
-- phrases stay as printed. application_date / transition_end_date are read from the provision's own text and are
-- always stored with the verbatim phrase they come from; they are legal dates, never publication dates.
IF OBJECT_ID(N'wds.sanction_energy_provisions',N'U') IS NULL
CREATE TABLE wds.sanction_energy_provisions (
 source_id varchar(64) NOT NULL,
 source_snapshot_sha256 char(64) NOT NULL,
 event_code varchar(128) NOT NULL,
 provision_ref varchar(64) NOT NULL, -- ELI unit id as in the act (art_N, art_N.pnt_K, anx_N; #2 for a repeated id)
 measure_type varchar(128) NOT NULL, -- keyword classes separated by ';'
 product_terms nvarchar(512) NOT NULL,
 cn_codes nvarchar(1024) NULL,
 dated_phrases nvarchar(4000) NULL,
 application_date date NULL,
 application_date_phrase nvarchar(512) NULL,
 transition_end_date date NULL, -- end of a contract-execution, wind-down or derogation window (owner decision 2026-12-04)
 transition_end_date_phrase nvarchar(512) NULL,
 quoted_text nvarchar(max) NOT NULL,
 CONSTRAINT PK_sanction_energy_provisions PRIMARY KEY (source_id, source_snapshot_sha256, event_code, provision_ref),
 CONSTRAINT FK_sanction_energy_provisions_snapshot FOREIGN KEY (source_id, source_snapshot_sha256)
  REFERENCES wds.source_snapshots(source_id, snapshot_sha256),
 CONSTRAINT FK_sanction_energy_provisions_event FOREIGN KEY (source_id, source_snapshot_sha256, event_code)
  REFERENCES wds.policy_events(source_id, source_snapshot_sha256, event_code),
 CONSTRAINT CK_sanction_energy_provisions_application CHECK ((application_date IS NULL AND application_date_phrase IS NULL)
  OR (application_date IS NOT NULL AND application_date_phrase IS NOT NULL)),
 CONSTRAINT CK_sanction_energy_provisions_transition CHECK ((transition_end_date IS NULL AND transition_end_date_phrase IS NULL)
  OR (transition_end_date IS NOT NULL AND transition_end_date_phrase IS NOT NULL)),
 CONSTRAINT CK_sanction_energy_provisions_text CHECK (LEN(quoted_text) > 0 AND LEN(product_terms) > 0)
);
GO
-- One row per act event and sanctions regime (EUS-008, owner decision 2026-12-04): the principal regime is the one
-- in event_code; further regimes come from the relation lists of the other regime's base act.
IF OBJECT_ID(N'wds.sanction_act_regimes',N'U') IS NULL
CREATE TABLE wds.sanction_act_regimes (
 source_id varchar(64) NOT NULL,
 source_snapshot_sha256 char(64) NOT NULL,
 event_code varchar(128) NOT NULL,
 regime varchar(16) NOT NULL,
 is_principal bit NOT NULL,
 basis varchar(32) NOT NULL,
 CONSTRAINT PK_sanction_act_regimes PRIMARY KEY (source_id, source_snapshot_sha256, event_code, regime),
 CONSTRAINT FK_sanction_act_regimes_event FOREIGN KEY (source_id, source_snapshot_sha256, event_code)
  REFERENCES wds.policy_events(source_id, source_snapshot_sha256, event_code),
 CONSTRAINT CK_sanction_act_regimes_basis CHECK ((is_principal = 1 AND basis = 'principal')
  OR (is_principal = 0 AND basis = 'base_act_relation_list')),
 CONSTRAINT CK_sanction_act_regimes_regime CHECK (LEN(regime) > 0)
);
GO
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'UX_sanction_act_regimes_principal' AND object_id = OBJECT_ID(N'wds.sanction_act_regimes'))
CREATE UNIQUE INDEX UX_sanction_act_regimes_principal ON wds.sanction_act_regimes (source_id, source_snapshot_sha256, event_code)
 WHERE is_principal = 1;
GO
-- S08 (2026-12-04): publication-safe reads. Visibility is the Official Journal date only (public_known_date):
-- effective_date may precede publication (CFSP decisions applying on adoption; EUS-009 retroactive entry into force),
-- so it is never a filter. Act, signature, publication, effective, application and retrieval times are separate columns;
-- retrieved_at_utc is provenance (when the text was downloaded), never a visibility filter.
CREATE OR ALTER FUNCTION wds.sanction_events_known_at (@as_of date)
RETURNS TABLE AS RETURN
SELECT e.source_id, e.source_snapshot_sha256, e.event_code, g.regime AS principal_regime, e.event_type, e.event_title,
       e.event_url, e.document_date AS act_date, e.enacted_date AS signature_date, e.gazette_publication_date AS published_date,
       e.public_known_date, e.public_date_basis, e.effective_date, s.retrieved_at AS retrieved_at_utc
FROM wds.policy_events e
JOIN wds.source_snapshots s ON s.source_id = e.source_id AND s.snapshot_sha256 = e.source_snapshot_sha256
JOIN wds.sanction_act_regimes g ON g.source_id = e.source_id AND g.source_snapshot_sha256 = e.source_snapshot_sha256
 AND g.event_code = e.event_code AND g.is_principal = 1
WHERE e.source_id = 'EVENTS_AND_NEWS__EU_SANCTIONS' AND e.public_known_date <= @as_of;
GO
-- Provisions visible on @as_of: only through an act already published. Application and transition-end dates are the
-- legal dates printed in the provision (with their phrases); they can lie before or after publication.
CREATE OR ALTER FUNCTION wds.sanction_energy_provisions_known_at (@as_of date)
RETURNS TABLE AS RETURN
SELECT p.source_id, p.source_snapshot_sha256, p.event_code, p.provision_ref, p.measure_type, p.product_terms, p.cn_codes,
       p.application_date, p.application_date_phrase, p.transition_end_date, p.transition_end_date_phrase,
       e.gazette_publication_date AS published_date, e.public_known_date, e.effective_date
FROM wds.sanction_energy_provisions p
JOIN wds.policy_events e ON e.source_id = p.source_id AND e.source_snapshot_sha256 = p.source_snapshot_sha256
 AND e.event_code = p.event_code
WHERE p.source_id = 'EVENTS_AND_NEWS__EU_SANCTIONS' AND e.public_known_date <= @as_of;
GO
CREATE OR ALTER FUNCTION wds.sanction_act_regimes_known_at (@as_of date)
RETURNS TABLE AS RETURN
SELECT g.source_id, g.source_snapshot_sha256, g.event_code, g.regime, g.is_principal, g.basis, e.public_known_date
FROM wds.sanction_act_regimes g
JOIN wds.policy_events e ON e.source_id = g.source_id AND e.source_snapshot_sha256 = g.source_snapshot_sha256
 AND e.event_code = g.event_code
WHERE g.source_id = 'EVENTS_AND_NEWS__EU_SANCTIONS' AND e.public_known_date <= @as_of;
GO
-- Event study alignment with EIA Brent spot (FUEL_MARKET__BRENT_CRUDE, 012): for each act, the last quote dated strictly
-- before its OJ publication and the first quote dated on or after it. Descriptive: EIA quote dates are not release
-- times (Brent certification), so this view is not a forecasting feature table. No interpolation; NULL where none.
CREATE OR ALTER VIEW wds.v_sanction_events_brent AS
SELECT e.event_code, e.public_known_date AS published_date, e.effective_date,
       b0.observation_date AS brent_last_date_before, b0.price_per_unit AS brent_last_usd_bbl_before,
       b1.observation_date AS brent_first_date_on_or_after, b1.price_per_unit AS brent_first_usd_bbl_on_or_after
FROM wds.policy_events e
OUTER APPLY (SELECT TOP (1) o.observation_date, o.price_per_unit FROM wds.oil_market_prices o
             WHERE o.source_id = 'FUEL_MARKET__BRENT_CRUDE' AND o.commodity_code = 'BRENT_EUROPE' AND o.quote_currency = 'USD'
               AND o.observation_date < e.public_known_date ORDER BY o.observation_date DESC) b0
OUTER APPLY (SELECT TOP (1) o.observation_date, o.price_per_unit FROM wds.oil_market_prices o
             WHERE o.source_id = 'FUEL_MARKET__BRENT_CRUDE' AND o.commodity_code = 'BRENT_EUROPE' AND o.quote_currency = 'USD'
               AND o.observation_date >= e.public_known_date ORDER BY o.observation_date) b1
WHERE e.source_id = 'EVENTS_AND_NEWS__EU_SANCTIONS';
GO
-- MASE monthly pump prices with EU sanctions acts as of each month, by OJ publication date only: acts published before
-- the month starts are usable as forecasting features; acts published in the month describe the same month only.
-- energy_acts_* count only acts with at least one energy provision row. Effective and application dates are not used.
CREATE OR ALTER VIEW wds.v_sanction_monthly_mase AS
SELECT p.source_id AS price_source_id, p.period_start, p.fuel_type, p.retail_price_eur_l,
       b.acts_published_before_month, n.energy_acts_published_before_month, b.last_published_before_month,
       m.acts_published_in_month
FROM wds.fuel_prices p
OUTER APPLY (SELECT COUNT(*) AS acts_published_before_month, MAX(e.public_known_date) AS last_published_before_month
             FROM wds.policy_events e
             WHERE e.source_id = 'EVENTS_AND_NEWS__EU_SANCTIONS' AND e.public_known_date < p.period_start) b
OUTER APPLY (SELECT COUNT(*) AS energy_acts_published_before_month FROM wds.policy_events e
             WHERE e.source_id = 'EVENTS_AND_NEWS__EU_SANCTIONS' AND e.public_known_date < p.period_start
               AND EXISTS (SELECT 1 FROM wds.sanction_energy_provisions x WHERE x.source_id = e.source_id
                 AND x.source_snapshot_sha256 = e.source_snapshot_sha256 AND x.event_code = e.event_code)) n
OUTER APPLY (SELECT COUNT(*) AS acts_published_in_month FROM wds.policy_events e
             WHERE e.source_id = 'EVENTS_AND_NEWS__EU_SANCTIONS' AND e.public_known_date >= p.period_start
               AND e.public_known_date <= EOMONTH(p.period_start)) m
WHERE p.source_id = 'MASE_MONTHLY_FUEL_PRICES' AND p.frequency = 'month';
GO
