-- No base row is rewritten or copied into recovery storage. Unified observation view retains both vintages.
EXEC(N'CREATE OR ALTER VIEW wds.v_fuel_market_all_reported AS
 SELECT observation_id,source_id,source_snapshot_sha256,
 CAST(''ce236d714fa0d67cfba20f9ceb2441bced85a74dade049cc093a8ec0056fbc9d'' AS CHAR(64)) AS source_archive_sha256,
 dataset,series COLLATE Latin1_General_100_BIN2 AS series,product COLLATE Latin1_General_100_BIN2 AS product,
 market COLLATE Latin1_General_100_BIN2 AS market,service COLLATE Latin1_General_100_BIN2 AS service,
 CAST(N''not_specified'' AS NVARCHAR(100)) COLLATE Latin1_General_100_BIN2 AS network,
 CAST(CASE WHEN series LIKE ''MIMIT_%_CIF_MED'' THEN N''CIF MED 10ppm'' WHEN series LIKE ''MIMIT_%_THEORETICAL_MARGIN'' THEN N''gross theoretical distribution'' ELSE N''not_specified'' END AS NVARCHAR(200)) COLLATE Latin1_General_100_BIN2 AS measure_basis,
 CAST(CASE WHEN series LIKE ''MIMIT_%_CIF_MED'' THEN N''CIF'' WHEN dataset=''margin'' THEN N''not_applicable'' ELSE N''not_specified'' END AS NVARCHAR(100)) COLLATE Latin1_General_100_BIN2 AS delivery_basis,
 frequency COLLATE Latin1_General_100_BIN2 AS frequency,period_start,period_end,unit COLLATE Latin1_General_100_BIN2 AS unit,value,
 CAST(NULL AS VARCHAR(24)) COLLATE Latin1_General_100_BIN2 AS original_unit,original_text,original_label,source_path,source_url,report_label,report_label AS publication_vintage,pdf_page,CAST(locator AS NVARCHAR(150)) AS locator,
 CAST(''base'' AS VARCHAR(12)) AS corpus FROM wds.reported_fuel_market_observations
 UNION ALL
 SELECT observation_id,source_id,source_snapshot_sha256,source_archive_sha256,dataset,series,product,market,service,network,measure_basis,delivery_basis,frequency,period_start,period_end,unit,value,original_unit,original_text,original_label,source_path,source_url,report_label,publication_vintage,pdf_page,locator,CAST(''recovery'' AS VARCHAR(12)) FROM wds.reported_fuel_market_recovery_observations;');
EXEC(N'CREATE OR ALTER VIEW wds.v_fuel_market_all_series AS
 SELECT source_id,series,product,market,service,network,measure_basis,delivery_basis,frequency,period_start,period_end,unit,
 COUNT_BIG(*) AS evidence_count,MIN(value) AS minimum_reported_value,MAX(value) AS maximum_reported_value,
 CASE WHEN MIN(value)=MAX(value) THEN MIN(value) ELSE NULL END AS agreed_value
 FROM wds.v_fuel_market_all_reported
 GROUP BY source_id,series,product,market,service,network,measure_basis,delivery_basis,frequency,period_start,period_end,unit;');
EXEC(N'CREATE OR ALTER VIEW wds.v_recovery_report_components AS
 SELECT q.observation_id AS quote_id,m.observation_id AS margin_id,q.source_snapshot_sha256,q.product,q.period_start,q.period_end,q.series AS quote_series,m.series AS margin_series,q.value AS quote_eur_l,m.value AS margin_eur_l
 FROM wds.reported_fuel_market_recovery_observations q JOIN wds.reported_fuel_market_recovery_observations m
 ON q.source_snapshot_sha256=m.source_snapshot_sha256 AND q.product=m.product AND q.period_start=m.period_start AND q.period_end=m.period_end AND q.frequency=m.frequency AND q.service=m.service AND q.network=m.network AND q.unit=m.unit
 WHERE q.dataset=''wholesale'' AND m.dataset=''margin'' AND q.unit=''EUR/L'' AND
 ((q.series=''MIMIT_MONTHLY_CIF_MED'' AND m.series=''MIMIT_MONTHLY_THEORETICAL_MARGIN'') OR
 (q.series=''FIGISC_MONTHLY_CIF_MED_COMPONENT'' AND m.series=''FIGISC_MONTHLY_GROSS_MARGIN'') OR
 (q.series=''FIGISC_ANNUAL_CIF_MED_COMPONENT'' AND m.series=''FIGISC_ANNUAL_INDUSTRIAL_MARGIN''));');
