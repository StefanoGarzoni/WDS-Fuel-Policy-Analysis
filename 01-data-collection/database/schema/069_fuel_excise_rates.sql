-- Italian excise rate phrases as printed in a legal provision (Category 5 policy-timeline). Additive: the setting
-- event lives in wds.policy_events (049, unchanged). Values and units stay as printed (e.g. 'lire 513.693',
-- 'mille litri'): no unit or lire/euro conversion here; derived values belong in named view columns.
-- Also defines the policy-timeline publication-safe reads (events and rates known at a date) and the monthly
-- join view with MASE prices (S08). Nothing in 049 or in other sources' rows is changed.
IF OBJECT_ID(N'wds.fuel_excise_rates',N'U') IS NULL
CREATE TABLE wds.fuel_excise_rates (
 source_id varchar(64) NOT NULL,
 source_snapshot_sha256 char(64) NOT NULL,
 event_code varchar(128) NOT NULL,
 rate_index smallint NOT NULL, -- order of the rate phrase within the provision text
 rate_value_as_printed nvarchar(64) NOT NULL,
 rate_unit_as_printed nvarchar(64) NOT NULL,
 context_as_printed nvarchar(1024) NOT NULL,
 CONSTRAINT PK_fuel_excise_rates PRIMARY KEY (source_id, source_snapshot_sha256, event_code, rate_index),
 CONSTRAINT FK_fuel_excise_rates_snapshot FOREIGN KEY (source_id, source_snapshot_sha256)
  REFERENCES wds.source_snapshots(source_id, snapshot_sha256),
 CONSTRAINT FK_fuel_excise_rates_event FOREIGN KEY (source_id, source_snapshot_sha256, event_code)
  REFERENCES wds.policy_events(source_id, source_snapshot_sha256, event_code),
 CONSTRAINT CK_fuel_excise_rates_index CHECK (rate_index > 0),
 CONSTRAINT CK_fuel_excise_rates_text CHECK (LEN(rate_value_as_printed) > 0 AND LEN(rate_unit_as_printed) > 0)
);
GO
-- Forecast-safe read of the policy-timeline events: only what was published (Gazzetta date) on @as_of.
-- Act, publication, effective and retrieval times stay separate. retrieved_at_utc is provenance (when the
-- consolidated text was downloaded), never a visibility filter; effective_date is printed in the published act.
CREATE OR ALTER FUNCTION wds.policy_timeline_events_known_at (@as_of date)
RETURNS TABLE AS RETURN
SELECT e.source_id, e.source_snapshot_sha256, e.event_code, e.event_type, e.event_title, e.event_url,
       e.document_date AS act_date, e.gazette_publication_date AS published_date, e.public_known_date,
       e.public_date_basis, e.effective_date, s.retrieved_at AS retrieved_at_utc
FROM wds.policy_events e
JOIN wds.source_snapshots s ON s.source_id = e.source_id AND s.snapshot_sha256 = e.source_snapshot_sha256
WHERE e.source_id = 'EVENTS_AND_NEWS__POLICY_TIMELINE' AND e.public_known_date <= @as_of;
GO
-- Rate phrases visible on @as_of: only through an event already published.
CREATE OR ALTER FUNCTION wds.fuel_excise_rates_known_at (@as_of date)
RETURNS TABLE AS RETURN
SELECT r.source_id, r.source_snapshot_sha256, r.event_code, r.rate_index, r.rate_value_as_printed,
       r.rate_unit_as_printed, r.context_as_printed, e.public_known_date, e.effective_date
FROM wds.fuel_excise_rates r
JOIN wds.policy_events e ON e.source_id = r.source_id AND e.source_snapshot_sha256 = r.source_snapshot_sha256
 AND e.event_code = r.event_code
WHERE e.public_known_date <= @as_of;
GO
-- MASE monthly prices with policy-timeline excise events as of each month, by publication date only:
-- events_published_before_month are known before the month starts (usable as forecasting features);
-- events_published_in_month are known by the month's end (same-month description, not a forecast input).
-- Distinct acts are counted, so the articles of one act are one item. Effective dates are not used.
CREATE OR ALTER VIEW wds.v_policy_timeline_monthly_excise AS
SELECT p.source_id AS price_source_id, p.period_start, p.fuel_type, p.excise_eur_l, p.retail_price_eur_l,
       b.acts_published_before_month, b.last_published_before_month, m.acts_published_in_month
FROM wds.fuel_prices p
OUTER APPLY (SELECT COUNT(DISTINCT LEFT(e.event_code, CHARINDEX(':', e.event_code, 4) - 1)) AS acts_published_before_month,
                    MAX(e.public_known_date) AS last_published_before_month
             FROM wds.policy_events e
             WHERE e.source_id = 'EVENTS_AND_NEWS__POLICY_TIMELINE' AND e.public_known_date < p.period_start
               AND e.event_type IN ('excise_rate_change', 'excise_rate_reduction')) b
OUTER APPLY (SELECT COUNT(DISTINCT LEFT(e.event_code, CHARINDEX(':', e.event_code, 4) - 1)) AS acts_published_in_month
             FROM wds.policy_events e
             WHERE e.source_id = 'EVENTS_AND_NEWS__POLICY_TIMELINE' AND e.public_known_date >= p.period_start
               AND e.public_known_date <= EOMONTH(p.period_start)
               AND e.event_type IN ('excise_rate_change', 'excise_rate_reduction')) m
WHERE p.source_id = 'MASE_MONTHLY_FUEL_PRICES' AND p.frequency = 'month';
GO
