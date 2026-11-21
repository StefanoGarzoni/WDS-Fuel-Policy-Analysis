-- SQL Server canonical source registry. Never touches existing dbo tables.
IF SCHEMA_ID(N'wds') IS NULL EXEC(N'CREATE SCHEMA wds');

IF OBJECT_ID(N'wds.data_sources', N'U') IS NULL
BEGIN
    CREATE TABLE wds.data_sources (
        source_id VARCHAR(64) NOT NULL,
        category VARCHAR(64) NOT NULL,
        dataset_slug VARCHAR(100) NOT NULL,
        official_url NVARCHAR(1000) NULL,
        CONSTRAINT PK_wds_data_sources PRIMARY KEY (source_id),
        CONSTRAINT UQ_wds_data_sources_path UNIQUE (category, dataset_slug)
    );
END;

IF OBJECT_ID(N'wds.source_snapshots', N'U') IS NULL
BEGIN
    CREATE TABLE wds.source_snapshots (
        source_id VARCHAR(64) NOT NULL,
        snapshot_sha256 CHAR(64) NOT NULL,
        raw_file_path NVARCHAR(500) NOT NULL,
        retrieved_at DATETIME2(0) NULL,
        published_at DATETIME2(0) NULL,
        CONSTRAINT PK_wds_source_snapshots PRIMARY KEY (source_id, snapshot_sha256),
        CONSTRAINT FK_wds_snapshot_source FOREIGN KEY (source_id)
            REFERENCES wds.data_sources(source_id),
        CONSTRAINT CK_wds_snapshot_sha CHECK (
            LEN(snapshot_sha256) = 64
            AND snapshot_sha256 COLLATE Latin1_General_BIN2 NOT LIKE '%[^0-9a-f]%'
        )
    );
END;
