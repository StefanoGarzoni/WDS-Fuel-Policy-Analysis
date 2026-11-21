-- S04 design: original historical MIMIT station-level price snapshots (SQL Server).
-- S07 deployment NOT verified. Shared future target for current MIMIT station-price feed.
-- Historical registry metadata is separate (wds.stations, designed with that source).
-- Run after database/schema/001_provenance.sql; never touches dbo.* or wds.fuel_prices.
IF SCHEMA_ID(N'wds') IS NULL THROW 51011, 'wds schema not initialized', 1;

IF OBJECT_ID(N'wds.station_fuel_prices', N'U') IS NULL
BEGIN
    CREATE TABLE wds.station_fuel_prices (
        source_id VARCHAR(64) NOT NULL,
        source_snapshot_sha256 CHAR(64) NOT NULL,
        archive_member NVARCHAR(260) NOT NULL,
        snapshot_date DATE NOT NULL,              -- price at 08:00 on this day
        station_id INT NOT NULL,                  -- stable MIMIT idimpianto (not a geographic id)
        source_fuel_label NVARCHAR(100) NOT NULL, -- unchanged descCarburante, type-specific
        fuel_type VARCHAR(32) NULL,              -- petrol/diesel/LPG/methane/other; mapping versioned
        price_eur_per_unit DECIMAL(10,3) NOT NULL,
        price_unit VARCHAR(8) NULL,              -- L, KG; NULL until source mapping validated
        is_self BIT NOT NULL,                    -- 1 self, 0 served
        last_communicated_at DATETIME2(0) NULL,  -- original dtComu, may predate snapshot
        price_anomaly BIT NOT NULL CONSTRAINT DF_wds_station_prices_anomaly DEFAULT (0),
        CONSTRAINT PK_wds_station_fuel_prices PRIMARY KEY (
            source_id, snapshot_date, station_id, source_fuel_label, is_self
        ),
        CONSTRAINT FK_wds_station_prices_snapshot FOREIGN KEY
            (source_id, source_snapshot_sha256)
            REFERENCES wds.source_snapshots (source_id, snapshot_sha256),
        CONSTRAINT CK_wds_station_prices_amount CHECK (price_eur_per_unit >= 0),
        CONSTRAINT CK_wds_station_prices_unit CHECK (price_unit IS NULL OR price_unit IN ('L', 'KG'))
    );
    CREATE INDEX IX_wds_station_price_date_fuel
      ON wds.station_fuel_prices (snapshot_date, fuel_type, is_self)
      INCLUDE (price_eur_per_unit, station_id, source_id);
    CREATE INDEX IX_wds_station_price_station_date
      ON wds.station_fuel_prices (station_id, snapshot_date);
END;
