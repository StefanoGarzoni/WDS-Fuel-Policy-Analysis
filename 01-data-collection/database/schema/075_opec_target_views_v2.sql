-- OPEC country-month target views v2 (Category 5 opec-decisions, owner decision D23 item 2, 2026-12-05). Additive: two new
-- views over 073 (wds.market_events, wds.market_event_quantities) and 020 (wds.oil_production); no table, row or earlier object
-- changes, the 074 views stay as they are (v1: tb/d only).
-- D23 item 2 (OD-025): the printed unit text `kbd` is read as another spelling of `tb/d` (thousand barrels per day). No numeric
-- conversion: target_tbd_as_printed is the printed number for both spellings; unit_as_printed keeps the unit as stored in the
-- facts (`tb/d` printed or inferred by D20, or `kbd`). `t/b` and `b/d` stay out. D23 item 3: cells with a period range or no
-- single stated month stay out (no expansion rule). D23 items 1 and 4 need no object here: wds.v_opec_decisions_monthly (074)
-- already counts first publications only (is_first_publication = 1) and sums signed changes per printed unit.
-- Leakage rule (D21): a cell is usable only from available_from_date of its release; known_at_month_start and
-- latest_known_at_month_start use no later release.

-- Country-month production targets, v2: as wds.v_opec_target_production_country_month (074) with unit tb/d or kbd. One row per
-- cell; latest_known_at_month_start orders all cells of both spellings for the same country, month and measure
-- (available_from_date, release_key, table_ref, row, col).
CREATE OR ALTER VIEW wds.v_opec_target_production_country_month_v2 AS
WITH t AS (
 SELECT q.source_id, q.country_code, CONVERT(date, q.period_start + '-01', 23) AS target_month, q.measure,
        q.value_numeric AS target_tbd_as_printed, q.value_text, q.unit AS unit_as_printed, q.unit_source, q.period_label,
        q.release_key, q.table_ref, q.row, q.col, e.published_date, e.available_from_date
 FROM wds.market_event_quantities q
 JOIN wds.market_events e ON e.source_id = q.source_id AND e.release_key = q.release_key
 WHERE q.source_id = 'EVENTS_AND_NEWS__OPEC_DECISIONS' AND q.certifiable = 1 AND q.entity_type = 'country'
   AND q.measure IN ('required_production', 'production_level')
   AND q.unit IN (N'tb/d' COLLATE Latin1_General_BIN2, N'kbd' COLLATE Latin1_General_BIN2)
   AND q.period_start IS NOT NULL AND q.period_start = q.period_end AND q.value_numeric IS NOT NULL)
SELECT t.*,
       CAST(IIF(t.available_from_date <= t.target_month, 1, 0) AS bit) AS known_at_month_start,
       CAST(IIF(t.available_from_date <= t.target_month AND NOT EXISTS (
         SELECT 1 FROM t l WHERE l.country_code = t.country_code AND l.target_month = t.target_month AND l.measure = t.measure
           AND l.available_from_date <= t.target_month
           AND (l.available_from_date > t.available_from_date
                OR (l.available_from_date = t.available_from_date AND (l.release_key > t.release_key COLLATE Latin1_General_BIN2
                    OR (l.release_key = t.release_key AND (l.table_ref > t.table_ref COLLATE Latin1_General_BIN2
                        OR (l.table_ref = t.table_ref AND (l.row > t.row OR (l.row = t.row AND l.col > t.col))))))))), 1, 0) AS bit)
         AS latest_known_at_month_start
FROM t;
GO
-- v2 targets next to EIA actual production of the same country and month (020, monthly series only), as
-- wds.v_opec_target_vs_eia_country_month (074). Descriptive comparison, not a forecasting feature (EIA rows carry no release
-- date). ratio_eia_to_target = EIA value / printed target; NULL when either side is missing or the target is 0.
CREATE OR ALTER VIEW wds.v_opec_target_vs_eia_country_month_v2 AS
SELECT t.country_code, t.target_month, t.measure, t.target_tbd_as_printed, t.unit_as_printed, t.unit_source, t.release_key,
       t.table_ref, t.row, t.col, t.published_date, t.available_from_date, t.known_at_month_start, t.latest_known_at_month_start,
       p.original_series_id AS eia_series_id, p.original_value_text AS eia_value_text,
       p.quantity_thousand_bpd_derived AS eia_crude_incl_condensate_thousand_bpd,
       CASE WHEN p.source_is_numeric = 1 AND t.target_tbd_as_printed > 0
            THEN CAST(CAST(p.quantity_thousand_bpd_derived AS decimal(19,6)) / t.target_tbd_as_printed AS decimal(19,6)) END
         AS ratio_eia_to_target
FROM wds.v_opec_target_production_country_month_v2 t
LEFT JOIN wds.oil_production p ON p.source_id = 'FUEL_MARKET__OPEC_PRODUCTION' AND p.frequency = 'M'
 AND p.geo_code = t.country_code AND p.period_start = t.target_month;
GO
