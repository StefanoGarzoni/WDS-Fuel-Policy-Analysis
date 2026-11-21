-- S08 source-aware analytical view; never collapses different source IDs or frequencies.
CREATE OR ALTER VIEW wds.v_fuel_prices_monthly AS
SELECT p.source_id, s.category, s.dataset_slug, p.source_snapshot_sha256,
       p.country_code, p.period_start, p.frequency,
       p.fuel_type, p.fuel_grade, p.service_mode, p.source_product_code,
       p.retail_price_eur_l, p.net_price_eur_l,
       p.vat_eur_l, p.excise_eur_l
FROM wds.fuel_prices AS p
INNER JOIN wds.data_sources AS s ON s.source_id = p.source_id
INNER JOIN wds.source_snapshots AS snap
    ON snap.source_id = p.source_id
   AND snap.snapshot_sha256 = p.source_snapshot_sha256
WHERE p.frequency = 'month';
