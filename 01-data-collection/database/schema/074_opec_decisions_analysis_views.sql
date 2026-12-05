-- OPEC decision analysis views (Category 5 opec-decisions, S08 2026-12-05). Additive: reads 073 (wds.market_events,
-- wds.market_event_decisions, wds.market_event_quantities) and 020 (wds.oil_production); changes no table, row or earlier
-- object. Object names start with opec_ / v_opec_ so that they never match the 073 name patterns.
-- Leakage rule (D21): a release, its decisions and its cells are usable only from available_from_date (the Europe/Rome day
-- after publication). event_date, effective_from, table periods and retrieved_at_utc are never join times.
-- Units as printed (D20): nothing is converted; a column name states the unit it holds.

-- Repeated decisions (OD-020 limit, S01 deduplication rule "counts of decisions use the first publication").
-- repeat_rule_v1: a decision repeats an earlier one when both have the same decision_type, the earlier one became available
-- on the same day or the day before (same release included), and either the clause text is identical or the same quantity,
-- unit text and effective_from are stated. Earlier = (available_from_date, release_key, decision_index). Only rows available
-- on @as_of are compared, so the flag of a row never depends on a later release. No row is deleted.
CREATE OR ALTER FUNCTION wds.opec_decisions_first_publication_known_at (@as_of date)
RETURNS TABLE AS RETURN
WITH k AS (
 SELECT d.source_id, d.release_key, d.decision_index, d.decision_type, d.statement_text, d.quantity_text, d.unit_text,
        d.quantity_value, d.effective_from, d.certifiable, e.published_date, e.available_from_date
 FROM wds.market_event_decisions d
 JOIN wds.market_events e ON e.source_id = d.source_id AND e.release_key = d.release_key
 WHERE d.source_id = 'EVENTS_AND_NEWS__OPEC_DECISIONS' AND e.available_from_date <= @as_of)
SELECT k.source_id, k.release_key, k.decision_index, k.decision_type, k.quantity_text, k.unit_text, k.quantity_value,
       k.effective_from, k.certifiable, k.published_date, k.available_from_date,
       f.release_key AS repeat_of_release_key, f.decision_index AS repeat_of_decision_index,
       CAST(IIF(f.release_key IS NULL, 1, 0) AS bit) AS is_first_publication,
       CAST('repeat_rule_v1' AS varchar(16)) AS repeat_rule
FROM k
OUTER APPLY (
 SELECT TOP (1) a.release_key, a.decision_index
 FROM k a
 WHERE a.decision_type = k.decision_type
   AND DATEDIFF(day, a.available_from_date, k.available_from_date) BETWEEN 0 AND 1
   AND (a.available_from_date < k.available_from_date
        OR (a.available_from_date = k.available_from_date
            AND (a.release_key < k.release_key COLLATE Latin1_General_BIN2
                 OR (a.release_key = k.release_key AND a.decision_index < k.decision_index))))
   AND (a.statement_text = k.statement_text COLLATE Latin1_General_BIN2
        OR (k.quantity_value IS NOT NULL AND a.quantity_value = k.quantity_value
            AND a.unit_text = k.unit_text COLLATE Latin1_General_BIN2
            AND (a.effective_from = k.effective_from OR (a.effective_from IS NULL AND k.effective_from IS NULL))))
 ORDER BY a.available_from_date, a.release_key COLLATE Latin1_General_BIN2, a.decision_index) f;
GO
CREATE OR ALTER VIEW wds.v_opec_decisions_first_publication AS
SELECT * FROM wds.opec_decisions_first_publication_known_at('9999-12-31');
GO
-- Monthly decision features, one row per calendar month from the month of the first available_from_date to the month of
-- the last (no row outside the source range). available_month = month of available_from_date: a release published on the
-- last day of a month counts in the next month. A month's row is complete only at its end, so it may feed a target of the
-- next month or later; next to a same-month average price it is contemporaneous (event study), not a forecast.
-- Counts use certifiable rows; decision counts by type use first publications only (repeat_rule_v1). Signed changes:
-- increase +, decrease -, summed only within one printed unit text (no conversion, D20); other directed decisions counted.
-- A month with 0 releases means no release of the selected series in the snapshot (coverage limits: OD-005, OD-008).
CREATE OR ALTER VIEW wds.v_opec_decisions_monthly AS
WITH r AS (
 SELECT DATEFROMPARTS(YEAR(MIN(available_from_date)), MONTH(MIN(available_from_date)), 1) AS m0,
        DATEDIFF(month, MIN(available_from_date), MAX(available_from_date)) AS n
 FROM wds.market_events WHERE source_id = 'EVENTS_AND_NEWS__OPEC_DECISIONS'),
d AS (SELECT v FROM (VALUES (0),(1),(2),(3),(4),(5),(6),(7),(8),(9)) x(v)),
m AS (SELECT DATEADD(month, a.v * 100 + b.v * 10 + c.v, r.m0) AS available_month
      FROM r CROSS JOIN d a CROSS JOIN d b CROSS JOIN d c WHERE a.v * 100 + b.v * 10 + c.v <= r.n)
SELECT m.available_month, ev.releases_available,
       dc.decisions_certifiable, dc.decisions_first_publication, dc.decisions_repeat, dc.decisions_restricted_excluded,
       dc.first_increase, dc.first_decrease, dc.first_level, dc.first_maintain, dc.first_extension, dc.first_compensation,
       dc.first_reaffirmation, dc.first_adjustment,
       dc.signed_change_mb_d_as_printed, dc.signed_change_thousand_barrels_per_day_as_printed, dc.directed_other_unit_or_no_quantity,
       qc.table_cells_certifiable, qc.table_cells_restricted
FROM m
CROSS APPLY (SELECT COUNT(*) AS releases_available FROM wds.market_events e
             WHERE e.source_id = 'EVENTS_AND_NEWS__OPEC_DECISIONS'
               AND e.available_from_date >= m.available_month AND e.available_from_date < DATEADD(month, 1, m.available_month)) ev
CROSS APPLY (
 SELECT COUNT(CASE WHEN f.certifiable = 1 THEN 1 END) AS decisions_certifiable,
        COUNT(CASE WHEN f.certifiable = 1 AND f.is_first_publication = 1 THEN 1 END) AS decisions_first_publication,
        COUNT(CASE WHEN f.certifiable = 1 AND f.is_first_publication = 0 THEN 1 END) AS decisions_repeat,
        COUNT(CASE WHEN f.certifiable = 0 THEN 1 END) AS decisions_restricted_excluded,
        COUNT(CASE WHEN g.ok = 1 AND f.decision_type = 'increase' THEN 1 END) AS first_increase,
        COUNT(CASE WHEN g.ok = 1 AND f.decision_type = 'decrease' THEN 1 END) AS first_decrease,
        COUNT(CASE WHEN g.ok = 1 AND f.decision_type = 'level' THEN 1 END) AS first_level,
        COUNT(CASE WHEN g.ok = 1 AND f.decision_type = 'maintain' THEN 1 END) AS first_maintain,
        COUNT(CASE WHEN g.ok = 1 AND f.decision_type = 'extension' THEN 1 END) AS first_extension,
        COUNT(CASE WHEN g.ok = 1 AND f.decision_type = 'compensation' THEN 1 END) AS first_compensation,
        COUNT(CASE WHEN g.ok = 1 AND f.decision_type = 'reaffirmation' THEN 1 END) AS first_reaffirmation,
        COUNT(CASE WHEN g.ok = 1 AND f.decision_type = 'adjustment' THEN 1 END) AS first_adjustment,
        ISNULL(SUM(CASE WHEN g.ok = 1 AND f.unit_text = N'mb/d' COLLATE Latin1_General_BIN2 THEN g.sign * f.quantity_value END), 0)
          AS signed_change_mb_d_as_printed,
        ISNULL(SUM(CASE WHEN g.ok = 1 AND f.unit_text = N'thousand barrels per day' COLLATE Latin1_General_BIN2 THEN g.sign * f.quantity_value END), 0)
          AS signed_change_thousand_barrels_per_day_as_printed,
        COUNT(CASE WHEN g.ok = 1 AND g.sign <> 0 AND (f.quantity_value IS NULL
              OR f.unit_text NOT IN (N'mb/d' COLLATE Latin1_General_BIN2, N'thousand barrels per day' COLLATE Latin1_General_BIN2)) THEN 1 END)
          AS directed_other_unit_or_no_quantity
 FROM wds.v_opec_decisions_first_publication f
 CROSS APPLY (SELECT IIF(f.certifiable = 1 AND f.is_first_publication = 1, 1, 0) AS ok,
                     CASE f.decision_type WHEN 'increase' THEN 1 WHEN 'decrease' THEN -1 ELSE 0 END AS sign) g
 WHERE f.available_from_date >= m.available_month AND f.available_from_date < DATEADD(month, 1, m.available_month)) dc
CROSS APPLY (
 SELECT COUNT(CASE WHEN q.certifiable = 1 THEN 1 END) AS table_cells_certifiable,
        COUNT(CASE WHEN q.certifiable = 0 THEN 1 END) AS table_cells_restricted
 FROM wds.market_event_quantities q
 JOIN wds.market_events e ON e.source_id = q.source_id AND e.release_key = q.release_key
 WHERE q.source_id = 'EVENTS_AND_NEWS__OPEC_DECISIONS'
   AND e.available_from_date >= m.available_month AND e.available_from_date < DATEADD(month, 1, m.available_month)) qc;
GO
-- Country-month production targets: certifiable table cells (no OD-013 / OD-018 row) of a country (ISO 3166-1 alpha-3, groups
-- never), measure required_production or production_level, unit exactly tb/d (printed or inferred by D20; kbd, b/d and t/b
-- are left out, nothing converted), period stated by the table as one month (ranges, years, effective-from and undated
-- headers are left out, OD-021). One row per cell; several releases can state a target for the same month.
-- known_at_month_start: available on the first day of target_month. latest_known_at_month_start: the last such release for
-- the country, month and measure (order available_from_date, release_key, table_ref, row, col); uses no later release.
CREATE OR ALTER VIEW wds.v_opec_target_production_country_month AS
WITH t AS (
 SELECT q.source_id, q.country_code, CONVERT(date, q.period_start + '-01', 23) AS target_month, q.measure,
        q.value_numeric AS target_tbd_as_printed, q.value_text, q.unit, q.unit_source, q.period_label,
        q.release_key, q.table_ref, q.row, q.col, e.published_date, e.available_from_date
 FROM wds.market_event_quantities q
 JOIN wds.market_events e ON e.source_id = q.source_id AND e.release_key = q.release_key
 WHERE q.source_id = 'EVENTS_AND_NEWS__OPEC_DECISIONS' AND q.certifiable = 1 AND q.entity_type = 'country'
   AND q.measure IN ('required_production', 'production_level') AND q.unit = N'tb/d' COLLATE Latin1_General_BIN2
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
-- Targets next to EIA actual production of the same country and month (020, monthly series only; EIA crude oil including
-- lease condensate, thousand barrels per day; not OPEC-published). Descriptive comparison, not a forecasting feature: the
-- EIA rows carry no release date, only the snapshot of 2026-11-23. Groups are never joined (EIA aggregates such as OPEC are
-- provider-defined). ratio_eia_to_target = EIA value / printed target; NULL when either side is missing or the target is 0.
CREATE OR ALTER VIEW wds.v_opec_target_vs_eia_country_month AS
SELECT t.country_code, t.target_month, t.measure, t.target_tbd_as_printed, t.unit, t.unit_source, t.release_key, t.table_ref,
       t.row, t.col, t.published_date, t.available_from_date, t.known_at_month_start, t.latest_known_at_month_start,
       p.original_series_id AS eia_series_id, p.original_value_text AS eia_value_text,
       p.quantity_thousand_bpd_derived AS eia_crude_incl_condensate_thousand_bpd,
       CASE WHEN p.source_is_numeric = 1 AND t.target_tbd_as_printed > 0
            THEN CAST(CAST(p.quantity_thousand_bpd_derived AS decimal(19,6)) / t.target_tbd_as_printed AS decimal(19,6)) END
         AS ratio_eia_to_target
FROM wds.v_opec_target_production_country_month t
LEFT JOIN wds.oil_production p ON p.source_id = 'FUEL_MARKET__OPEC_PRODUCTION' AND p.frequency = 'M'
 AND p.geo_code = t.country_code AND p.period_start = t.target_month;
GO
