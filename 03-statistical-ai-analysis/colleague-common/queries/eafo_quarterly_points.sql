-- EAFO AFIR public charging points at quarter end (stock). One document per country; 2026 is flagged partial and excluded.
SELECT geography, observation_year, observation_quarter, ac_points, dc_points, total_points,
       document_id, source_snapshot_sha256, quality_flag
FROM wds.v_eafo_quarterly_public_points
WHERE geography IN ('italy','germany','france','spain') AND observation_year BETWEEN 2020 AND 2025;
