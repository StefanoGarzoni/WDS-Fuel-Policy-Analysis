-- SQL Server canonical provenance tables. Design only: apply explicitly at S07.
-- All source identifiers are stable and versioned in database/source_catalog.csv.

IF OBJECT_ID(N'dbo.data_sources', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.data_sources (
        source_id VARCHAR(64) NOT NULL,
        category VARCHAR(64) NOT NULL,
        dataset_slug VARCHAR(100) NOT NULL,
        official_url NVARCHAR(1000) NULL,
        CONSTRAINT PK_data_sources PRIMARY KEY (source_id),
        CONSTRAINT UQ_data_sources_path UNIQUE (category, dataset_slug)
    );
END;

IF OBJECT_ID(N'dbo.source_snapshots', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.source_snapshots (
        source_id VARCHAR(64) NOT NULL,
        snapshot_sha256 CHAR(64) NOT NULL,
        raw_file_path NVARCHAR(500) NOT NULL,
        retrieved_at DATETIME2(0) NULL,
        published_at DATETIME2(0) NULL,
        CONSTRAINT PK_source_snapshots PRIMARY KEY (source_id, snapshot_sha256),
        CONSTRAINT FK_source_snapshots_source FOREIGN KEY (source_id)
            REFERENCES dbo.data_sources (source_id),
        CONSTRAINT CK_source_snapshots_sha CHECK (
            LEN(snapshot_sha256) = 64
            AND snapshot_sha256 NOT LIKE '%[^0-9a-f]%' COLLATE Latin1_General_BIN2
        )
    );
END;
