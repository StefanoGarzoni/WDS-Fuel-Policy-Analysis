-- S04 same-day temporal join, protects source provenance and ALL prices.
-- Never uses current (future) registry attributes for historic price rows.
-- Missing same-day registry observations remain as unmatched price rows.
CREATE OR ALTER VIEW wds.v_station_prices_with_registry AS
SELECT p.source_id AS price_source_id,
       p.source_snapshot_sha256 AS price_archive_sha256,
       p.snapshot_date, p.station_id,
       p.source_fuel_label, p.fuel_type, p.price_unit,
       p.is_self, p.price_eur_per_unit, p.price_anomaly,
       p.last_communicated_at,
       r.source_id AS registry_source_id,
       r.source_snapshot_sha256 AS registry_archive_sha256,
       r.source_manager, r.source_brand, r.source_station_type,
       r.source_station_name, r.source_address,
       r.source_municipality, r.source_province,
       r.source_latitude, r.source_longitude,
       r.latitude, r.longitude, r.coordinate_anomaly,
       CASE WHEN r.station_id IS NULL THEN CAST(0 AS BIT) ELSE CAST(1 AS BIT) END
           AS has_same_day_registry
FROM wds.station_fuel_prices AS p
LEFT JOIN wds.station_registry_snapshots AS r
    ON r.station_id = p.station_id
   AND r.snapshot_date = p.snapshot_date
   AND r.source_id = 'FUEL_MARKET__MIMIT_STATION_REGISTRY'
WHERE p.source_id = 'FUEL_MARKET__MIMIT_STATION_PRICES';
