-- Historical MIMIT original 2015/2026 source contains Gestore strings longer
-- than original S04 provisional NVARCHAR(300) design; preserve exact text.
-- This is a lossless, widening-only SQL Server schema migration.
IF SCHEMA_ID(N'wds') IS NULL THROW 51024, 'WDS schema not initialized', 1;
IF OBJECT_ID(N'wds.station_registry_snapshots', N'U') IS NULL
    THROW 51025, 'Create station registry snapshots before migration 024', 1;
IF EXISTS (
    SELECT 1 FROM sys.columns
    WHERE object_id=OBJECT_ID(N'wds.station_registry_snapshots')
      AND name=N'source_manager' AND max_length<>-1
)
    ALTER TABLE wds.station_registry_snapshots
        ALTER COLUMN source_manager NVARCHAR(MAX) NULL;
