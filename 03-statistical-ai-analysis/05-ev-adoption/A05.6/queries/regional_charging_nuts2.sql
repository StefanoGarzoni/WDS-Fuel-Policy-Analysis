-- Eurostat road_if_rchtot: public recharging points (all power classes), Italian NUTS2 regions
SELECT geo, observation_year AS year, value AS recharging_points, source_flag
FROM wds.v_eurostat_regional_charging
WHERE dataset_code = 'road_if_rchtot' AND unit = 'NR' AND access_code = 'PUB' AND geo LIKE 'IT[C-I][1-9]' AND cell_state = 'numeric';
