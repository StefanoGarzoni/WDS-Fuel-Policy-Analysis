-- Canonical MIMIT CURRENT 08:00 price snapshot joined to independently
-- snapshotted CURRENT station registry, never to later-day metadata.
-- Historical 2015–2026 quarterly source's distinct source_id and original
-- same-day historical view (009) remain untouched/unmodified.
CREATE OR ALTER VIEW wds.v_mimit_current_daily_price_registry AS
SELECT p.source_id,p.source_snapshot_sha256 AS original_price_sha256,
       r.source_snapshot_sha256 AS original_registry_sha256,
       p.snapshot_date,p.station_id,p.source_fuel_label,p.fuel_type,
       p.price_eur_per_unit,p.price_unit,p.is_self,p.last_communicated_at,
       p.price_anomaly,
       r.source_manager,r.source_brand,r.source_station_type,
       r.source_station_name,r.source_address,r.source_municipality,
       r.source_province,r.source_latitude,r.source_longitude,
       r.latitude,r.longitude,r.coordinate_anomaly,
       CAST(CASE WHEN r.station_id IS NULL THEN 0 ELSE 1 END AS BIT)
          AS has_same_day_station_registry
FROM wds.station_fuel_prices AS p
LEFT JOIN wds.station_registry_snapshots AS r
  ON r.source_id=p.source_id AND r.snapshot_date=p.snapshot_date
 AND r.station_id=p.station_id
WHERE p.source_id='FUEL_MARKET__MIMIT_DAILY_PRICES';
