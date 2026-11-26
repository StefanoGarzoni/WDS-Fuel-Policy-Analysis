-- Only explicit compatible source labels. Preserve PDF/page/cell identity and duplicate
-- current-period observations from different comparison tables. No vintage collapse.
CREATE OR ALTER VIEW wds.v_unrae_monthly_ev_counts AS
SELECT o.source_id,o.source_snapshot_sha256,o.cell_id,o.page,o.geo,o.period_start,o.report_month,
 CAST(CASE WHEN o.role='market_total' THEN N'All drivetrains'
      WHEN o.label=N'Elettriche (BEV)' THEN N'Battery electric'
      WHEN o.label=N'Ibride elettriche plug-in (PHEV+REx)' THEN N'Plug-in hybrid'
      WHEN o.label=N'Totale ECV (BEV+PHEV+REx)' THEN N'Electric vehicle (BEV+PHEV)' END AS NVARCHAR(80)) COLLATE Latin1_General_100_BIN2 AS drivetrain,
 o.value AS registrations,s.published_date,o.quality_flag
FROM wds.unrae_registration_observations o
JOIN wds.unrae_report_snapshots s ON s.source_id=o.source_id AND s.snapshot_sha256=o.source_snapshot_sha256
WHERE o.family='indexed' AND o.market_scope='whole_market_as_reported' AND o.metric='monthly_count'
 AND o.period_start=o.report_month AND o.cell_state='numeric'
 AND (o.role='market_total' OR o.label IN (N'Elettriche (BEV)',N'Ibride elettriche plug-in (PHEV+REx)',N'Totale ECV (BEV+PHEV+REx)'));
