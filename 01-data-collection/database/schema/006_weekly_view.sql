-- Source- and snapshot-preserving weekly analytical view. No resampling or imputation.
CREATE OR ALTER VIEW wds.v_fuel_prices_weekly AS
SELECT p.source_id, src.category, src.dataset_slug,
       p.source_snapshot_sha256, p.country_code, p.period_start,
       p.source_report_date, p.frequency, p.fuel_type, p.fuel_grade,
       p.service_mode, p.source_product_code, p.retail_price_eur_l,
       p.net_price_eur_l, p.vat_eur_l, p.excise_eur_l
FROM wds.fuel_prices AS p
JOIN wds.data_sources AS src ON src.source_id = p.source_id
JOIN wds.source_snapshots AS snap
  ON snap.source_id = p.source_id
 AND snap.snapshot_sha256 = p.source_snapshot_sha256
WHERE p.frequency = 'week';
