-- EU Oil Bulletin weekly road-fuel prices (EUR/l, verified range check in the script), IT/DE/FR/ES, euro95 and diesel, with and without tax.
SELECT source_id, source_snapshot_sha256, period_start, geography_code, product_code, with_tax_eur_l, without_tax_eur_l, tax_component_eur_l, observed_source_tax_rows
FROM wds.v_eu_oil_bulletin_road_fuels
WHERE geography_code IN ('IT','DE','FR','ES') AND product_code IN ('euro95','diesel') AND period_start >= '20190101';
