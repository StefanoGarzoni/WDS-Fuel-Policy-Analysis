-- S04 design grounded in the real MIMIT 2019 Q1 registry CSV fields.
-- Execute after 001_provenance.sql, and before 009_station_price_registry_view.sql.
-- Historical registry snapshots preserve changes in Gestore, Bandiera, address,
-- province and coordinates. No inferred effective-date intervals or future joins.

IF SCHEMA_ID(N'wds') IS NULL THROW 51021, 'Initialize canonical schema first', 1;

IF OBJECT_ID(N'wds.stations', N'U') IS NULL
BEGIN
    CREATE TABLE wds.stations (
        station_id INT NOT NULL,
        CONSTRAINT PK_wds_stations PRIMARY KEY (station_id),
        CONSTRAINT CK_wds_stations_id CHECK (station_id > 0)
    );
END;

IF OBJECT_ID(N'wds.station_registry_snapshots', N'U') IS NULL
BEGIN
    CREATE TABLE wds.station_registry_snapshots (
        source_id VARCHAR(64) NOT NULL,
        source_snapshot_sha256 CHAR(64) NOT NULL,
        archive_member NVARCHAR(260) NOT NULL,
        snapshot_date DATE NOT NULL,
        station_id INT NOT NULL,
        source_manager NVARCHAR(300) NULL,          -- Gestore
        source_brand NVARCHAR(160) NULL,            -- Bandiera
        source_station_type NVARCHAR(120) NULL,     -- Tipo Impianto
        source_station_name NVARCHAR(350) NULL,     -- Nome Impianto
        source_address NVARCHAR(500) NULL,          -- Indirizzo
        source_municipality NVARCHAR(180) NULL,     -- Comune
        source_province NVARCHAR(10) NULL,          -- Provincia (e.g. MI)
        source_latitude NVARCHAR(64) NULL,          -- exact original text
        source_longitude NVARCHAR(64) NULL,         -- exact original text
        latitude DECIMAL(19,15) NULL,               -- validated coordinate or NULL
        longitude DECIMAL(19,15) NULL,
        coordinate_anomaly BIT NOT NULL
            CONSTRAINT DF_wds_station_registry_geo_anomaly DEFAULT (0),
        CONSTRAINT PK_wds_station_registry_snapshots PRIMARY KEY
            (source_id, snapshot_date, station_id),
        CONSTRAINT FK_wds_station_registry_source_snapshot FOREIGN KEY
            (source_id, source_snapshot_sha256)
            REFERENCES wds.source_snapshots(source_id, snapshot_sha256),
        CONSTRAINT FK_wds_station_registry_station FOREIGN KEY (station_id)
            REFERENCES wds.stations(station_id),
        CONSTRAINT CK_wds_station_registry_geo CHECK (
            (latitude IS NULL OR latitude BETWEEN -90 AND 90)
            AND (longitude IS NULL OR longitude BETWEEN -180 AND 180)
        )
    );
    CREATE INDEX IX_wds_station_registry_station_date
        ON wds.station_registry_snapshots (station_id, snapshot_date)
        INCLUDE (source_brand, source_municipality, source_province, latitude, longitude);
    CREATE INDEX IX_wds_station_registry_province_date
        ON wds.station_registry_snapshots (source_province, snapshot_date, station_id);
END;
