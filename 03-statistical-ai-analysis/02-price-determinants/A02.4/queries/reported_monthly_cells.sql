SELECT observation_id,source_id,source_snapshot_sha256,source_archive_sha256,
 dataset,series,product,market,service,network,measure_basis,delivery_basis,
 frequency,period_start,period_end,unit,value,source_url,publication_vintage,pdf_page,locator,corpus
FROM wds.v_fuel_market_all_reported
WHERE frequency='M' AND unit='EUR/L' AND product IN ('petrol','diesel')
 AND series IN ('MIMIT_MONTHLY_CIF_MED','MIMIT_QUARTERLY_CIF_MED','FIGISC_MONTHLY_CIF_MED_COMPONENT',
 'MIMIT_MONTHLY_THEORETICAL_MARGIN','MIMIT_QUARTERLY_THEORETICAL_MARGIN','FIGISC_MONTHLY_GROSS_MARGIN')
 AND period_start >= '20190101' AND period_start < '20261101'
ORDER BY source_id,series,product,period_start,observation_id
