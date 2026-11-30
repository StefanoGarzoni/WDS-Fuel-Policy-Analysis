-- Preserve full native share precision in existing EAFO companion fact.
-- Existing decimal(20,4) values fit exactly in decimal(38,20).
-- Run transactionally; same table/keys and blank/sign contract.
IF NOT EXISTS (
 SELECT 1 FROM sys.columns WHERE object_id=OBJECT_ID(N'wds.eafo_companion_observations')
 AND name=N'value' AND system_type_id=106 AND precision=38 AND scale=20
)
BEGIN
 ALTER TABLE wds.eafo_companion_observations DROP CONSTRAINT CK_eafo_companion_cell;
 ALTER TABLE wds.eafo_companion_observations ALTER COLUMN value decimal(38,20) NULL;
 ALTER TABLE wds.eafo_companion_observations WITH CHECK ADD CONSTRAINT CK_eafo_companion_cell
 CHECK(row_no>0 AND column_no>0 AND ((cell_state='numeric' AND value IS NOT NULL AND value>=0) OR (cell_state='blank' AND value IS NULL AND DATALENGTH(original_value)=0)));
END;
GO
IF NOT EXISTS (SELECT 1 FROM sys.check_constraints WHERE parent_object_id=OBJECT_ID(N'wds.eafo_companion_observations') AND name=N'CK_eafo_companion_share_fraction')
 ALTER TABLE wds.eafo_companion_observations WITH CHECK ADD CONSTRAINT CK_eafo_companion_share_fraction
 CHECK(metric<>'companion_fleet_share_fraction' OR value IS NULL OR value<=1);
GO
