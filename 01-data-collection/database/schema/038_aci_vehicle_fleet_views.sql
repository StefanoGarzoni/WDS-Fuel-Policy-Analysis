-- Execute view statements individually (GO batch separator).
CREATE OR ALTER VIEW wds.v_aci_source_cells AS
SELECT s.source_id,s.source_snapshot_sha256,s.member_path,s.sheet_name,s.family,s.edition_or_stock_year,r.sheet_id,r.row_no,
 TRY_CONVERT(int,JSON_VALUE(j.value,'$[0]')) AS column_no,JSON_VALUE(j.value,'$[1]') AS source_type,j.value AS original_cell_json
FROM wds.aci_source_rows r JOIN wds.aci_source_sheets s ON s.sheet_id=r.sheet_id
CROSS APPLY OPENJSON(r.cells_json) j;
GO
CREATE OR ALTER VIEW wds.v_aci_fleet_matrix_cells AS
SELECT s.source_id,s.source_snapshot_sha256,s.family,s.edition_or_stock_year,s.sheet_name,m.sheet_id,m.row_no,m.header_row,m.matrix_family,m.raw_context_json,
 TRY_CONVERT(int,JSON_VALUE(j.value,'$[0]')) AS column_no,JSON_VALUE(j.value,'$[1]') AS source_measure_label,JSON_VALUE(j.value,'$[2]') AS original_token,
 TRY_CONVERT(bigint,JSON_VALUE(j.value,'$[3]')) AS vehicle_count,JSON_VALUE(j.value,'$[4]') AS cell_state,m.residual,m.partial_check
FROM wds.aci_stock_matrix_rows m JOIN wds.aci_source_sheets s ON s.sheet_id=m.sheet_id
CROSS APPLY OPENJSON(m.measures_json) j;
GO
CREATE OR ALTER VIEW wds.v_aci_national_passenger_stock AS
SELECT source_id,source_snapshot_sha256,fact_id,period_start_year AS observation_year,geography_label,stock_basis,fuel_label,value AS vehicle_count,quality_flag
FROM wds.vehicle_fleet WHERE source_id='ELECTRIC_MOBILITY__ACI_FLEET' AND geography_level='national' AND vehicle_category='AUTOVETTURE' AND metric='vehicle_stock' AND cell_state='numeric';
