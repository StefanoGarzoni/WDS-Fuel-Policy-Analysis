-- Historical EU Weekly Oil Bulletin road fuels: original source weeks,
-- tax-inclusive and tax-exclusive EUR/litre derived only from original
-- euro per 1000-litre values; missing and zero observations become NULL.
CREATE OR ALTER VIEW wds.v_eu_oil_bulletin_road_fuels AS
SELECT source_id, source_snapshot_sha256, period_start,
       geography_code, product_code,
       CAST(MAX(CASE WHEN tax_status='with_tax' AND price_per_original_unit>0 AND quality_status='observed_positive'
            THEN price_per_original_unit/1000 ELSE NULL END) AS DECIMAL(22,12))
            AS with_tax_eur_l,
       CAST(MAX(CASE WHEN tax_status='without_tax' AND price_per_original_unit>0 AND quality_status='observed_positive'
            THEN price_per_original_unit/1000 ELSE NULL END) AS DECIMAL(22,12))
            AS without_tax_eur_l,
       CAST(MAX(CASE WHEN tax_status='with_tax' AND price_per_original_unit>0 AND quality_status='observed_positive'
            THEN price_per_original_unit/1000 ELSE NULL END)
          - MAX(CASE WHEN tax_status='without_tax' AND price_per_original_unit>0 AND quality_status='observed_positive'
            THEN price_per_original_unit/1000 ELSE NULL END) AS DECIMAL(22,12))
            AS tax_component_eur_l,
       COUNT(*) AS observed_source_tax_rows
FROM wds.eu_oil_bulletin_prices
WHERE product_code IN ('euro95','diesel') AND original_unit='EUR_PER_1000_L'
GROUP BY source_id,source_snapshot_sha256,period_start,geography_code,product_code;
