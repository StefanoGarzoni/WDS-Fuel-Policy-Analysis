-- S08 checks for EVENTS_AND_NEWS__OPEC_DECISIONS (073 + 074 + 075) with the partner rows loaded (MASE monthly and Brent through
-- the certified eu-sanctions S08 loader, EIA production through eia_production_s08_loader.sql). One row per hard check
-- (PASS/FAIL, THROW at the end on any FAIL); the D* result sets are descriptive evidence, not checks and not causal claims.
-- Joins use available_from_date only (D21).
SET NOCOUNT ON;
DECLARE @s varchar(64) = 'EVENTS_AND_NEWS__OPEC_DECISIONS', @m varchar(64) = 'MASE_MONTHLY_FUEL_PRICES',
        @eia varchar(64) = 'FUEL_MARKET__OPEC_PRODUCTION', @b varchar(64) = 'FUEL_MARKET__BRENT_CRUDE';
DECLARE @r TABLE (check_name varchar(80), result varchar(4));
-- Boundaries: the first day of every month from the first available month to the month after the last, and every
-- publication date and the day after it.
DECLARE @mb TABLE (d date PRIMARY KEY);
DECLARE @x date = (SELECT MIN(available_month) FROM wds.v_opec_decisions_monthly),
        @xe date = (SELECT DATEADD(month, 1, MAX(available_month)) FROM wds.v_opec_decisions_monthly);
WHILE @x <= @xe BEGIN INSERT @mb VALUES (@x); SET @x = DATEADD(month, 1, @x); END;
DECLARE @bd TABLE (d date PRIMARY KEY);
INSERT @bd SELECT d FROM @mb UNION SELECT published_date FROM wds.market_events WHERE source_id=@s
 UNION SELECT available_from_date FROM wds.market_events WHERE source_id=@s;

INSERT @r SELECT 'partners_loaded_mase_740_brent_9132_eia_522_117527',
 IIF((SELECT COUNT(*) FROM wds.fuel_prices WHERE source_id=@m AND frequency='month')=740
 AND (SELECT COUNT(*) FROM wds.oil_market_prices WHERE source_id=@b)=9132
 AND (SELECT COUNT(*) FROM wds.oil_production_series WHERE source_id=@eia)=522
 AND (SELECT COUNT(*) FROM wds.oil_production WHERE source_id=@eia)=117527
 AND (SELECT COUNT(*) FROM wds.v_eia_opec_world_production WHERE world_thousand_bpd IS NOT NULL)=696,'PASS','FAIL');
INSERT @r SELECT 'objects_074_present_and_reference_no_price_table',
 IIF((SELECT COUNT(*) FROM sys.objects WHERE schema_id=SCHEMA_ID('wds') AND name IN ('opec_decisions_first_publication_known_at',
      'v_opec_decisions_first_publication','v_opec_decisions_monthly','v_opec_target_production_country_month','v_opec_target_vs_eia_country_month'))=5
 AND NOT EXISTS (SELECT 1 FROM sys.sql_modules m JOIN sys.objects o ON o.object_id=m.object_id
      WHERE o.name LIKE '%opec[_]%' AND o.name NOT LIKE '%eia%world%'
        AND (m.definition LIKE '%fuel[_]prices%' OR m.definition LIKE '%oil[_]market[_]prices%' OR m.definition LIKE '%brent%')),'PASS','FAIL');

-- Deduplication (repeat_rule_v1): the three repeats found by the rule, nothing deleted.
INSERT @r SELECT 'dedup_142_rows_3_repeats_139_first_publications',
 IIF((SELECT COUNT(*) FROM wds.v_opec_decisions_first_publication)=142
 AND (SELECT COUNT(*) FROM wds.market_event_decisions WHERE source_id=@s)=142
 AND (SELECT COUNT(*) FROM wds.v_opec_decisions_first_publication WHERE is_first_publication=1)=139
 AND NOT EXISTS (SELECT release_key, decision_index, repeat_of_release_key, repeat_of_decision_index FROM wds.v_opec_decisions_first_publication
      WHERE is_first_publication=0
      EXCEPT SELECT * FROM (VALUES ('182-24-apr-2003',2,'182-24-apr-2003',1),('320-06-dec-2019',1,'319-06-dec-2019',1),
                                  ('307-06-jun-2020',1,'306-06-jun-2020',1)) v(a,b,c,d)),'PASS','FAIL');
INSERT @r SELECT 'dedup_repeat_points_to_earlier_available_row',
 IIF(NOT EXISTS (SELECT 1 FROM wds.v_opec_decisions_first_publication f JOIN wds.v_opec_decisions_first_publication a
      ON a.release_key=f.repeat_of_release_key AND a.decision_index=f.repeat_of_decision_index
      WHERE a.available_from_date>f.available_from_date OR DATEDIFF(day,a.available_from_date,f.available_from_date)>1
         OR a.decision_type<>f.decision_type OR a.is_first_publication=0),'PASS','FAIL');

-- Leakage. (1) The first-publication function on every boundary equals the view restricted to rows available by then
-- (a repeat flag never depends on a later release). (2) Each monthly row equals the difference of the 073 as-of functions
-- at the month's last day and the day before its first day. (3) The target view equals the 073 quantities function.
INSERT @r SELECT 'first_publication_known_at_equals_view_every_boundary',
 IIF(NOT EXISTS (SELECT 1 FROM @bd b WHERE EXISTS (
      SELECT release_key, decision_index, is_first_publication, repeat_of_release_key, repeat_of_decision_index
      FROM wds.opec_decisions_first_publication_known_at(b.d)
      EXCEPT SELECT release_key, decision_index, is_first_publication, repeat_of_release_key, repeat_of_decision_index
      FROM wds.v_opec_decisions_first_publication WHERE available_from_date<=b.d)
   OR (SELECT COUNT(*) FROM wds.opec_decisions_first_publication_known_at(b.d))
      <>(SELECT COUNT(*) FROM wds.v_opec_decisions_first_publication WHERE available_from_date<=b.d)),'PASS','FAIL');
INSERT @r SELECT 'monthly_view_equals_known_at_every_month_boundary',
 IIF((SELECT COUNT(*) FROM wds.v_opec_decisions_monthly)=(SELECT COUNT(*) FROM @mb)-1
 AND NOT EXISTS (SELECT 1 FROM wds.v_opec_decisions_monthly v
   CROSS APPLY (SELECT EOMONTH(v.available_month) AS hi, DATEADD(day,-1,v.available_month) AS lo) z
   WHERE v.releases_available<>(SELECT COUNT(*) FROM wds.market_events_known_at(z.hi) WHERE source_id=@s)
                                -(SELECT COUNT(*) FROM wds.market_events_known_at(z.lo) WHERE source_id=@s)
      OR v.decisions_certifiable<>(SELECT COUNT(*) FROM wds.market_event_decisions_known_at(z.hi) WHERE source_id=@s AND certifiable=1)
                                -(SELECT COUNT(*) FROM wds.market_event_decisions_known_at(z.lo) WHERE source_id=@s AND certifiable=1)
      OR v.decisions_first_publication<>(SELECT COUNT(*) FROM wds.opec_decisions_first_publication_known_at(z.hi) WHERE certifiable=1 AND is_first_publication=1)
                                -(SELECT COUNT(*) FROM wds.opec_decisions_first_publication_known_at(z.lo) WHERE certifiable=1 AND is_first_publication=1)
      OR v.table_cells_certifiable+v.table_cells_restricted<>(SELECT COUNT(*) FROM wds.market_event_quantities_known_at(z.hi) WHERE source_id=@s)
                                -(SELECT COUNT(*) FROM wds.market_event_quantities_known_at(z.lo) WHERE source_id=@s)),'PASS','FAIL');
INSERT @r SELECT 'monthly_view_cumulative_equals_known_at_every_boundary',
 IIF(NOT EXISTS (SELECT 1 FROM @mb b WHERE
      (SELECT ISNULL(SUM(releases_available),0) FROM wds.v_opec_decisions_monthly WHERE available_month<b.d)
      <>(SELECT COUNT(*) FROM wds.market_events_known_at(DATEADD(day,-1,b.d)) WHERE source_id=@s)
   OR (SELECT ISNULL(SUM(decisions_first_publication),0) FROM wds.v_opec_decisions_monthly WHERE available_month<b.d)
      <>(SELECT COUNT(*) FROM wds.opec_decisions_first_publication_known_at(DATEADD(day,-1,b.d)) WHERE certifiable=1 AND is_first_publication=1)),'PASS','FAIL');
INSERT @r SELECT 'month_end_publication_counted_in_next_month_only',
 IIF((SELECT COUNT(*) FROM wds.market_events WHERE source_id=@s AND published_date=EOMONTH(published_date))>0
 AND NOT EXISTS (SELECT 1 FROM wds.market_events e WHERE e.source_id=@s AND e.published_date=EOMONTH(e.published_date)
      AND DATEFROMPARTS(YEAR(e.available_from_date),MONTH(e.available_from_date),1)<>DATEADD(day,1,e.published_date))
 -- the view's count for a month with a month-end publication excludes it: equals releases available in that month
 AND NOT EXISTS (SELECT 1 FROM wds.v_opec_decisions_monthly v WHERE v.available_month IN
      (SELECT DATEFROMPARTS(YEAR(published_date),MONTH(published_date),1) FROM wds.market_events WHERE source_id=@s AND published_date=EOMONTH(published_date))
      AND v.releases_available<>(SELECT COUNT(*) FROM wds.market_events WHERE source_id=@s
          AND available_from_date>=v.available_month AND available_from_date<DATEADD(month,1,v.available_month))),'PASS','FAIL');
INSERT @r SELECT 'negative_published_month_alignment_detected',  -- counting by publication month would differ (PASS = detected)
 IIF(EXISTS (SELECT 1 FROM wds.v_opec_decisions_monthly v WHERE v.releases_available<>(SELECT COUNT(*) FROM wds.market_events
      WHERE source_id=@s AND published_date>=v.available_month AND published_date<DATEADD(month,1,v.available_month))),'PASS','FAIL');
INSERT @r SELECT 'target_view_equals_quantities_known_at_every_boundary',
 IIF(NOT EXISTS (SELECT 1 FROM @bd b WHERE EXISTS (
      SELECT release_key, table_ref, row, col FROM wds.market_event_quantities_known_at(b.d)
      WHERE source_id=@s AND certifiable=1 AND entity_type='country' AND measure IN ('required_production','production_level')
        AND unit=N'tb/d' COLLATE Latin1_General_BIN2 AND period_start IS NOT NULL AND period_start=period_end AND value_numeric IS NOT NULL
      EXCEPT SELECT release_key, table_ref, row, col FROM wds.v_opec_target_production_country_month WHERE available_from_date<=b.d)
   OR (SELECT COUNT(*) FROM wds.market_event_quantities_known_at(b.d)
      WHERE source_id=@s AND certifiable=1 AND entity_type='country' AND measure IN ('required_production','production_level')
        AND unit=N'tb/d' COLLATE Latin1_General_BIN2 AND period_start IS NOT NULL AND period_start=period_end AND value_numeric IS NOT NULL)
      <>(SELECT COUNT(*) FROM wds.v_opec_target_production_country_month WHERE available_from_date<=b.d)),'PASS','FAIL');
INSERT @r SELECT 'latest_known_at_month_start_uses_only_rows_known_then',
 IIF(NOT EXISTS (SELECT 1 FROM wds.v_opec_target_production_country_month WHERE latest_known_at_month_start=1
      AND (known_at_month_start=0 OR available_from_date>target_month))
 AND NOT EXISTS (SELECT country_code, target_month, measure FROM wds.v_opec_target_production_country_month
      WHERE known_at_month_start=1 GROUP BY country_code, target_month, measure HAVING SUM(CAST(latest_known_at_month_start AS int))<>1)
 AND NOT EXISTS (SELECT 1 FROM wds.v_opec_target_production_country_month t WHERE t.latest_known_at_month_start=1
      AND EXISTS (SELECT 1 FROM wds.market_event_quantities_known_at(t.target_month) k JOIN wds.v_opec_target_production_country_month o
        ON o.release_key=k.release_key AND o.table_ref=k.table_ref AND o.row=k.row AND o.col=k.col
        WHERE o.country_code=t.country_code AND o.target_month=t.target_month AND o.measure=t.measure
          AND k.available_from_date>t.available_from_date)),'PASS','FAIL');
INSERT @r SELECT 'negative_latest_overall_differs_from_latest_known',  -- a revision published after the month start exists (PASS = detected)
 IIF(EXISTS (SELECT 1 FROM wds.v_opec_target_production_country_month a JOIN wds.v_opec_target_production_country_month l
      ON l.country_code=a.country_code AND l.target_month=a.target_month AND l.measure=a.measure
      WHERE a.latest_known_at_month_start=1 AND l.available_from_date>a.target_month),'PASS','FAIL');

-- Geography: ISO codes of the cells against the EIA monthly series; groups never joined.
INSERT @r SELECT 'every_cell_country_code_is_an_eia_monthly_geo',
 IIF(NOT EXISTS (SELECT DISTINCT country_code FROM wds.market_event_quantities WHERE source_id=@s AND country_code IS NOT NULL
      EXCEPT SELECT geo_code FROM wds.oil_production_series WHERE source_id=@eia AND frequency='M'),'PASS','FAIL');
INSERT @r SELECT 'groups_never_joined_as_countries',
 IIF(NOT EXISTS (SELECT 1 FROM wds.v_opec_target_production_country_month t JOIN wds.market_event_quantities q
      ON q.source_id=@s AND q.release_key=t.release_key AND q.table_ref=t.table_ref AND q.row=t.row AND q.col=t.col
      WHERE q.entity_type<>'country' OR q.group_code IS NOT NULL)
 AND NOT EXISTS (SELECT 1 FROM wds.v_opec_target_vs_eia_country_month WHERE LEN(country_code)<>3
      OR country_code IN (SELECT geo_code FROM wds.oil_production_series WHERE source_id=@eia AND LEN(geo_code)<>3)),'PASS','FAIL');
INSERT @r SELECT 'eia_join_one_monthly_row_per_target',
 IIF((SELECT COUNT(*) FROM wds.v_opec_target_vs_eia_country_month)=(SELECT COUNT(*) FROM wds.v_opec_target_production_country_month)
 AND NOT EXISTS (SELECT geo_code FROM wds.oil_production_series WHERE source_id=@eia AND frequency='M' GROUP BY geo_code HAVING COUNT(*)>1)
 AND NOT EXISTS (SELECT 1 FROM wds.v_opec_target_vs_eia_country_month v JOIN wds.oil_production_series s ON s.source_id=@eia
      AND s.original_series_id=v.eia_series_id WHERE s.frequency<>'M' OR s.geo_code<>v.country_code),'PASS','FAIL');

-- Grain: month grain only; MASE monthly rows and the Brent monthly mean (014, named rule) join one month row each.
INSERT @r SELECT 'monthly_view_contiguous_first_of_month_unique',
 IIF(NOT EXISTS (SELECT 1 FROM wds.v_opec_decisions_monthly WHERE DAY(available_month)<>1)
 AND NOT EXISTS (SELECT available_month FROM wds.v_opec_decisions_monthly GROUP BY available_month HAVING COUNT(*)>1)
 AND NOT EXISTS (SELECT d FROM @mb WHERE d<@xe EXCEPT SELECT available_month FROM wds.v_opec_decisions_monthly),'PASS','FAIL');
INSERT @r SELECT 'mase_monthly_join_month_grain_one_to_one',
 IIF(NOT EXISTS (SELECT 1 FROM wds.fuel_prices WHERE source_id=@m AND frequency<>'month')
 AND NOT EXISTS (SELECT 1 FROM wds.fuel_prices WHERE source_id=@m AND DAY(period_start)<>1)
 AND (SELECT COUNT(*) FROM wds.fuel_prices p JOIN wds.v_opec_decisions_monthly v ON v.available_month=p.period_start
      WHERE p.source_id=@m AND p.frequency='month')
    =(SELECT COUNT(*) FROM wds.fuel_prices p WHERE p.source_id=@m AND p.frequency='month'
      AND p.period_start BETWEEN (SELECT MIN(available_month) FROM wds.v_opec_decisions_monthly) AND (SELECT MAX(available_month) FROM wds.v_opec_decisions_monthly)),'PASS','FAIL');
INSERT @r SELECT 'brent_join_via_monthly_mean_view_one_to_one',
 IIF(NOT EXISTS (SELECT period_start FROM wds.v_brent_monthly GROUP BY period_start HAVING COUNT(*)>1)
 AND (SELECT COUNT(*) FROM wds.v_brent_monthly b JOIN wds.v_opec_decisions_monthly v ON v.available_month=b.period_start)
    =(SELECT COUNT(*) FROM wds.v_opec_decisions_monthly v WHERE v.available_month BETWEEN (SELECT MIN(period_start) FROM wds.v_brent_monthly)
      AND (SELECT MAX(period_start) FROM wds.v_brent_monthly))
 AND NOT EXISTS (SELECT 1 FROM wds.v_brent_monthly WHERE observed_quote_days<1),'PASS','FAIL');
INSERT @r SELECT 'target_cells_single_month_eia_monthly_only',
 IIF(NOT EXISTS (SELECT 1 FROM wds.v_opec_target_production_country_month t JOIN wds.market_event_quantities q
      ON q.source_id=@s AND q.release_key=t.release_key AND q.table_ref=t.table_ref AND q.row=t.row AND q.col=t.col
      WHERE q.period_start<>q.period_end OR DAY(t.target_month)<>1 OR CONVERT(char(7),t.target_month,23)<>q.period_start)
 AND NOT EXISTS (SELECT 1 FROM wds.v_opec_target_vs_eia_country_month v JOIN wds.oil_production p ON p.source_id=@eia
      AND p.original_series_id=v.eia_series_id AND p.period_start=v.target_month WHERE p.frequency<>'M'),'PASS','FAIL');

-- Restricted rows (OD-013, OD-018, certifiable = 0) and units other than tb/d never enter the certified views.
INSERT @r SELECT 'restricted_and_non_tbd_cells_excluded',
 IIF(NOT EXISTS (SELECT 1 FROM wds.v_opec_target_production_country_month t JOIN wds.market_event_quantities q
      ON q.source_id=@s AND q.release_key=t.release_key AND q.table_ref=t.table_ref AND q.row=t.row AND q.col=t.col
      WHERE q.certifiable=0 OR q.flag IS NOT NULL OR q.unit<>N'tb/d' COLLATE Latin1_General_BIN2)
 AND NOT EXISTS (SELECT 1 FROM wds.v_opec_target_production_country_month WHERE release_key IN ('458-30-nov-2016','557-03-april-2025',
      '563-03-may-2025','566-31-may-2025','569-5-july-2025','583-30-november-2025','587-4-january-2026') AND
      (release_key<>'458-30-nov-2016' OR country_code='IRN'))
 AND (SELECT SUM(decisions_restricted_excluded) FROM wds.v_opec_decisions_monthly)=(SELECT COUNT(*) FROM wds.market_event_decisions WHERE source_id=@s AND certifiable=0)
 AND (SELECT SUM(table_cells_restricted) FROM wds.v_opec_decisions_monthly)=75,'PASS','FAIL');
INSERT @r SELECT 'monthly_totals_240_142_139_2175_75_target_732',
 IIF((SELECT SUM(releases_available) FROM wds.v_opec_decisions_monthly)=240
 AND (SELECT SUM(decisions_certifiable) FROM wds.v_opec_decisions_monthly)=142
 AND (SELECT SUM(decisions_first_publication) FROM wds.v_opec_decisions_monthly)=139
 AND (SELECT SUM(decisions_repeat) FROM wds.v_opec_decisions_monthly)=3
 AND (SELECT SUM(first_increase+first_decrease+first_level+first_maintain+first_extension+first_compensation+first_reaffirmation+first_adjustment)
      FROM wds.v_opec_decisions_monthly)=139
 AND (SELECT SUM(table_cells_certifiable) FROM wds.v_opec_decisions_monthly)=2175
 AND (SELECT COUNT(*) FROM wds.v_opec_target_production_country_month)=732,'PASS','FAIL');

-- Scale: EIA actual / printed target for the same country and month must be of the same order (a b/d vs tb/d mix-up
-- would give about 1,000 or 0.001). Outliers are listed in D3, not fixed.
INSERT @r SELECT 'target_vs_eia_same_scale_median_0_5_to_2',
 IIF((SELECT TOP 1 PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY ratio_eia_to_target) OVER ()
      FROM wds.v_opec_target_vs_eia_country_month WHERE ratio_eia_to_target IS NOT NULL) BETWEEN 0.5 AND 2
 AND NOT EXISTS (SELECT 1 FROM wds.v_opec_target_vs_eia_country_month WHERE ratio_eia_to_target>10 OR ratio_eia_to_target<0.1),'PASS','FAIL');
-- D23 item 2 (075): the v2 target views add the kbd cells (read as tb/d, the printed number unchanged); t/b, b/d, ranges,
-- undated headers and restricted cells stay out (D23 item 3). Same leakage rules as v1.
INSERT @r SELECT 'objects_075_v2_views_present',
 IIF((SELECT COUNT(*) FROM sys.views WHERE schema_id=SCHEMA_ID('wds') AND name IN ('v_opec_target_production_country_month_v2',
      'v_opec_target_vs_eia_country_month_v2'))=2,'PASS','FAIL');
INSERT @r SELECT 'target_v2_equals_quantities_known_at_every_boundary',
 IIF(NOT EXISTS (SELECT 1 FROM @bd b WHERE EXISTS (
      SELECT release_key, table_ref, row, col FROM wds.market_event_quantities_known_at(b.d)
      WHERE source_id=@s AND certifiable=1 AND entity_type='country' AND measure IN ('required_production','production_level')
        AND unit IN (N'tb/d' COLLATE Latin1_General_BIN2, N'kbd' COLLATE Latin1_General_BIN2)
        AND period_start IS NOT NULL AND period_start=period_end AND value_numeric IS NOT NULL
      EXCEPT SELECT release_key, table_ref, row, col FROM wds.v_opec_target_production_country_month_v2 WHERE available_from_date<=b.d)
   OR (SELECT COUNT(*) FROM wds.market_event_quantities_known_at(b.d)
      WHERE source_id=@s AND certifiable=1 AND entity_type='country' AND measure IN ('required_production','production_level')
        AND unit IN (N'tb/d' COLLATE Latin1_General_BIN2, N'kbd' COLLATE Latin1_General_BIN2)
        AND period_start IS NOT NULL AND period_start=period_end AND value_numeric IS NOT NULL)
      <>(SELECT COUNT(*) FROM wds.v_opec_target_production_country_month_v2 WHERE available_from_date<=b.d)),'PASS','FAIL');
INSERT @r SELECT 'target_v2_is_v1_plus_64_kbd_cells_as_printed',
 IIF((SELECT COUNT(*) FROM wds.v_opec_target_production_country_month_v2)=796
 AND (SELECT COUNT(*) FROM wds.v_opec_target_production_country_month_v2 WHERE unit_as_printed=N'kbd' COLLATE Latin1_General_BIN2)=64
 AND (SELECT COUNT(*) FROM wds.v_opec_target_production_country_month_v2 WHERE unit_as_printed=N'tb/d' COLLATE Latin1_General_BIN2)=732
 AND NOT EXISTS (SELECT release_key, table_ref, row, col, country_code, target_month, measure, target_tbd_as_printed, known_at_month_start
      FROM wds.v_opec_target_production_country_month_v2 WHERE unit_as_printed=N'tb/d' COLLATE Latin1_General_BIN2
      EXCEPT SELECT release_key, table_ref, row, col, country_code, target_month, measure, target_tbd_as_printed, known_at_month_start
      FROM wds.v_opec_target_production_country_month)
 AND NOT EXISTS (SELECT release_key, table_ref, row, col, country_code, target_month, measure, target_tbd_as_printed, known_at_month_start
      FROM wds.v_opec_target_production_country_month
      EXCEPT SELECT release_key, table_ref, row, col, country_code, target_month, measure, target_tbd_as_printed, known_at_month_start
      FROM wds.v_opec_target_production_country_month_v2 WHERE unit_as_printed=N'tb/d' COLLATE Latin1_General_BIN2)
 -- no conversion: the value and the unit are the stored cell's
 AND NOT EXISTS (SELECT 1 FROM wds.v_opec_target_production_country_month_v2 t JOIN wds.market_event_quantities q
      ON q.source_id=@s AND q.release_key=t.release_key AND q.table_ref=t.table_ref AND q.row=t.row AND q.col=t.col
      WHERE t.target_tbd_as_printed<>q.value_numeric OR t.unit_as_printed<>q.unit COLLATE Latin1_General_BIN2
         OR t.value_text<>q.value_text COLLATE Latin1_General_BIN2),'PASS','FAIL');
INSERT @r SELECT 'target_v2_excludes_tb_b_d_ranges_undated_restricted',
 IIF(NOT EXISTS (SELECT 1 FROM wds.v_opec_target_production_country_month_v2 t JOIN wds.market_event_quantities q
      ON q.source_id=@s AND q.release_key=t.release_key AND q.table_ref=t.table_ref AND q.row=t.row AND q.col=t.col
      WHERE q.certifiable=0 OR q.flag IS NOT NULL OR q.entity_type<>'country' OR q.group_code IS NOT NULL
         OR q.unit NOT IN (N'tb/d' COLLATE Latin1_General_BIN2, N'kbd' COLLATE Latin1_General_BIN2)
         OR q.period_start IS NULL OR q.period_start<>q.period_end)
 -- the excluded kinds exist among the candidate cells, so the exclusion is tested, not vacuous
 AND (SELECT COUNT(*) FROM wds.market_event_quantities WHERE source_id=@s AND certifiable=1 AND entity_type='country'
      AND measure IN ('required_production','production_level') AND unit=N't/b' COLLATE Latin1_General_BIN2)=20
 AND (SELECT COUNT(*) FROM wds.market_event_quantities WHERE source_id=@s AND certifiable=1 AND entity_type='country'
      AND measure IN ('required_production','production_level') AND unit=N'kbd' COLLATE Latin1_General_BIN2 AND period_start IS NULL)=65
 AND (SELECT COUNT(*) FROM wds.market_event_quantities WHERE source_id=@s AND certifiable=1 AND entity_type='country'
      AND measure IN ('required_production','production_level') AND period_start<>period_end)=86,'PASS','FAIL');
INSERT @r SELECT 'latest_known_v2_uses_only_rows_known_then',
 IIF(NOT EXISTS (SELECT 1 FROM wds.v_opec_target_production_country_month_v2 WHERE latest_known_at_month_start=1
      AND (known_at_month_start=0 OR available_from_date>target_month))
 AND NOT EXISTS (SELECT country_code, target_month, measure FROM wds.v_opec_target_production_country_month_v2
      WHERE known_at_month_start=1 GROUP BY country_code, target_month, measure HAVING SUM(CAST(latest_known_at_month_start AS int))<>1)
 AND NOT EXISTS (SELECT 1 FROM wds.v_opec_target_production_country_month_v2 t WHERE t.latest_known_at_month_start=1
      AND EXISTS (SELECT 1 FROM wds.market_event_quantities_known_at(t.target_month) k JOIN wds.v_opec_target_production_country_month_v2 o
        ON o.release_key=k.release_key AND o.table_ref=k.table_ref AND o.row=k.row AND o.col=k.col
        WHERE o.country_code=t.country_code AND o.target_month=t.target_month AND o.measure=t.measure
          AND k.available_from_date>t.available_from_date)),'PASS','FAIL');
INSERT @r SELECT 'eia_v2_join_one_monthly_row_per_target_same_scale',
 IIF((SELECT COUNT(*) FROM wds.v_opec_target_vs_eia_country_month_v2)=(SELECT COUNT(*) FROM wds.v_opec_target_production_country_month_v2)
 AND NOT EXISTS (SELECT 1 FROM wds.v_opec_target_vs_eia_country_month_v2 v JOIN wds.oil_production_series s ON s.source_id=@eia
      AND s.original_series_id=v.eia_series_id WHERE s.frequency<>'M' OR s.geo_code<>v.country_code)
 AND (SELECT TOP 1 PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY ratio_eia_to_target) OVER ()
      FROM wds.v_opec_target_vs_eia_country_month_v2 WHERE ratio_eia_to_target IS NOT NULL AND unit_as_printed=N'kbd' COLLATE Latin1_General_BIN2) BETWEEN 0.5 AND 2
 AND NOT EXISTS (SELECT 1 FROM wds.v_opec_target_vs_eia_country_month_v2 WHERE ratio_eia_to_target>10 OR ratio_eia_to_target<0.1),'PASS','FAIL');
SELECT check_name, result FROM @r ORDER BY check_name;

-- D1: repeats (repeat_rule_v1).
SELECT 'D1' AS diag, f.release_key, f.decision_index, f.decision_type, ISNULL(f.quantity_text,'-') AS quantity_text, ISNULL(f.unit_text,'-') AS unit_text,
       f.repeat_of_release_key, f.repeat_of_decision_index, CONVERT(char(10),f.available_from_date,23) AS available_from
FROM wds.v_opec_decisions_first_publication f WHERE f.is_first_publication=0 ORDER BY f.available_from_date, f.release_key;
-- D2: target vs EIA ratio distribution by measure (rows with both values).
SELECT DISTINCT 'D2' AS diag, measure, COUNT(*) OVER (PARTITION BY measure) AS n,
       CAST(PERCENTILE_CONT(0.05) WITHIN GROUP (ORDER BY ratio_eia_to_target) OVER (PARTITION BY measure) AS decimal(9,4)) AS p05,
       CAST(PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY ratio_eia_to_target) OVER (PARTITION BY measure) AS decimal(9,4)) AS p25,
       CAST(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY ratio_eia_to_target) OVER (PARTITION BY measure) AS decimal(9,4)) AS p50,
       CAST(PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY ratio_eia_to_target) OVER (PARTITION BY measure) AS decimal(9,4)) AS p75,
       CAST(PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY ratio_eia_to_target) OVER (PARTITION BY measure) AS decimal(9,4)) AS p95,
       CAST(MIN(ratio_eia_to_target) OVER (PARTITION BY measure) AS decimal(9,4)) AS min_ratio,
       CAST(MAX(ratio_eia_to_target) OVER (PARTITION BY measure) AS decimal(9,4)) AS max_ratio
FROM wds.v_opec_target_vs_eia_country_month WHERE ratio_eia_to_target IS NOT NULL;
-- D3: outliers (ratio < 0.8 or > 1.25), by country: count, range and months (flagged, not fixed).
SELECT 'D3' AS diag, country_code, COUNT(*) AS cells, CAST(MIN(ratio_eia_to_target) AS decimal(9,4)) AS min_ratio,
       CAST(MAX(ratio_eia_to_target) AS decimal(9,4)) AS max_ratio, CONVERT(char(7),MIN(target_month),23) AS first_month,
       CONVERT(char(7),MAX(target_month),23) AS last_month
FROM wds.v_opec_target_vs_eia_country_month WHERE ratio_eia_to_target<0.8 OR ratio_eia_to_target>1.25
GROUP BY country_code ORDER BY country_code;
-- D4: targets without an EIA value (month after the EIA snapshot range, or EIA '--').
SELECT 'D4' AS diag, CONVERT(char(7),target_month,23) AS target_month, COUNT(*) AS cells, ISNULL(MIN(eia_value_text),'no EIA row') AS eia
FROM wds.v_opec_target_vs_eia_country_month WHERE ratio_eia_to_target IS NULL GROUP BY target_month, eia_value_text ORDER BY target_month;
-- D5: cells left out of the target view, by reason (all cells of countries with a required/level measure).
SELECT 'D5' AS diag, CASE WHEN q.certifiable=0 THEN 'restricted (OD-013/OD-018)' WHEN q.unit<>N'tb/d' COLLATE Latin1_General_BIN2 THEN 'unit ' + q.unit
       WHEN q.period_start IS NULL THEN 'no single stated month (OD-021 / effective-from)' WHEN q.period_start<>q.period_end THEN 'period range'
       ELSE 'in view' END AS reason, COUNT(*) AS cells
FROM wds.market_event_quantities q WHERE q.source_id=@s AND q.entity_type='country' AND q.measure IN ('required_production','production_level')
GROUP BY CASE WHEN q.certifiable=0 THEN 'restricted (OD-013/OD-018)' WHEN q.unit<>N'tb/d' COLLATE Latin1_General_BIN2 THEN 'unit ' + q.unit
       WHEN q.period_start IS NULL THEN 'no single stated month (OD-021 / effective-from)' WHEN q.period_start<>q.period_end THEN 'period range'
       ELSE 'in view' END ORDER BY reason;
-- D6: monthly features next to MASE (Italy, one fuel) and Brent, months with a first-publication decision; contemporaneous
-- (same month) and next-month price, to show the alignment only (no causal claim).
SELECT 'D6' AS diag, COUNT(*) AS months_with_decision, MIN(v.available_month) AS first_month, MAX(v.available_month) AS last_month,
       SUM(IIF(b.period_start IS NULL,0,1)) AS with_brent_same_month, SUM(IIF(p.period_start IS NULL,0,1)) AS with_mase_same_month_one_fuel
FROM wds.v_opec_decisions_monthly v
LEFT JOIN wds.v_brent_monthly b ON b.period_start=v.available_month
LEFT JOIN (SELECT period_start FROM wds.fuel_prices WHERE source_id=@m AND frequency='month'
           AND fuel_type=(SELECT MIN(fuel_type) FROM wds.fuel_prices WHERE source_id=@m)) p ON p.period_start=v.available_month
WHERE v.decisions_first_publication>0;
-- D7: v2 target view (075, D23 item 2) by printed unit: cells, months, with an EIA value, ratio distribution.
SELECT DISTINCT 'D7' AS diag, unit_as_printed, COUNT(*) OVER (PARTITION BY unit_as_printed) AS cells,
       CONVERT(char(7),MIN(target_month) OVER (PARTITION BY unit_as_printed),23) AS first_month,
       CONVERT(char(7),MAX(target_month) OVER (PARTITION BY unit_as_printed),23) AS last_month,
       COUNT(ratio_eia_to_target) OVER (PARTITION BY unit_as_printed) AS with_eia,
       CAST(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY ratio_eia_to_target) OVER (PARTITION BY unit_as_printed) AS decimal(9,4)) AS p50,
       CAST(MIN(ratio_eia_to_target) OVER (PARTITION BY unit_as_printed) AS decimal(9,4)) AS min_ratio,
       CAST(MAX(ratio_eia_to_target) OVER (PARTITION BY unit_as_printed) AS decimal(9,4)) AS max_ratio,
       SUM(CAST(latest_known_at_month_start AS int)) OVER (PARTITION BY unit_as_printed) AS latest_known
FROM wds.v_opec_target_vs_eia_country_month_v2;
-- D8: country cells of required_production / production_level left out of the v2 view, by reason (D23 items 2 and 3).
SELECT 'D8' AS diag, CASE WHEN q.certifiable=0 THEN 'restricted (OD-013/OD-018)'
       WHEN q.unit NOT IN (N'tb/d' COLLATE Latin1_General_BIN2, N'kbd' COLLATE Latin1_General_BIN2) THEN 'unit ' + q.unit
       WHEN q.period_start IS NULL THEN 'no single stated month (OD-021 / effective-from)' WHEN q.period_start<>q.period_end THEN 'period range'
       ELSE 'in v2 view, ' + q.unit END AS reason, COUNT(*) AS cells
FROM wds.market_event_quantities q WHERE q.source_id=@s AND q.entity_type='country' AND q.measure IN ('required_production','production_level')
GROUP BY CASE WHEN q.certifiable=0 THEN 'restricted (OD-013/OD-018)'
       WHEN q.unit NOT IN (N'tb/d' COLLATE Latin1_General_BIN2, N'kbd' COLLATE Latin1_General_BIN2) THEN 'unit ' + q.unit
       WHEN q.period_start IS NULL THEN 'no single stated month (OD-021 / effective-from)' WHEN q.period_start<>q.period_end THEN 'period range'
       ELSE 'in v2 view, ' + q.unit END ORDER BY reason;
IF EXISTS (SELECT 1 FROM @r WHERE result='FAIL') THROW 54000, 'S08 check failed', 1;
