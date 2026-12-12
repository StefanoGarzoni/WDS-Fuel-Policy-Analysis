-- EAFO public recharging points, 2025Q4 (link check) to 2026Q4, four countries; same view as the 2020-2025 series
SELECT geography, observation_year AS y, observation_quarter AS q, ac_points, dc_points, total_points, quality_flag, document_id, source_snapshot_sha256
FROM wds.v_eafo_quarterly_public_points
WHERE geography IN ('italy','germany','france','spain') AND (observation_year = 2026 OR (observation_year = 2025 AND observation_quarter = 4));
