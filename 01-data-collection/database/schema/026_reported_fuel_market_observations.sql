-- S04/S06: common report observation contract for distinct CIF MED / retail margin source IDs.
-- Run after 001_provenance.sql. Existing daily Brent table 012 is unchanged.
IF SCHEMA_ID(N'wds') IS NULL THROW 52601, 'Initialize provenance first', 1;
IF OBJECT_ID(N'wds.reported_fuel_market_observations', N'U') IS NULL
BEGIN
    CREATE TABLE wds.reported_fuel_market_observations (
        observation_id CHAR(64) NOT NULL PRIMARY KEY,
        source_id VARCHAR(64) NOT NULL,
        source_snapshot_sha256 CHAR(64) NOT NULL,
        dataset VARCHAR(12) NOT NULL,
        series VARCHAR(64) NOT NULL,
        product VARCHAR(16) NOT NULL,
        market NVARCHAR(64) NOT NULL,
        service VARCHAR(24) NOT NULL,
        frequency VARCHAR(12) NOT NULL,
        period_start DATE NOT NULL,
        period_end DATE NOT NULL,
        unit VARCHAR(24) NOT NULL,
        value DECIMAL(19,6) NOT NULL,
        original_text NVARCHAR(40) NOT NULL,
        original_label NVARCHAR(200) NOT NULL,
        source_path NVARCHAR(500) NOT NULL,
        source_url NVARCHAR(1000) NOT NULL,
        report_label NVARCHAR(200) NOT NULL,
        pdf_page INT NOT NULL,
        locator VARCHAR(100) NOT NULL,
        CONSTRAINT FK_wds_reported_fuel_source FOREIGN KEY (source_id,source_snapshot_sha256)
            REFERENCES wds.source_snapshots(source_id,snapshot_sha256),
        CONSTRAINT CK_wds_reported_fuel_measure CHECK (
           (source_id='FUEL_MARKET__REFINED_WHOLESALE' AND dataset='wholesale' AND value>0)
           OR (source_id='FUEL_MARKET__RETAIL_MARGINS' AND dataset='margin')),
        CONSTRAINT CK_wds_reported_fuel_unit CHECK (unit IN ('EUR/L','USD/t','USD/bbl')),
        CONSTRAINT CK_wds_reported_fuel_product CHECK (product IN ('petrol','diesel')),
        CONSTRAINT CK_wds_reported_fuel_frequency CHECK (frequency IN ('M','Y','PARTIAL_Y')),
        CONSTRAINT CK_wds_reported_fuel_dates CHECK (period_start<=period_end),
        CONSTRAINT CK_wds_reported_fuel_page CHECK (pdf_page>0),
        CONSTRAINT CK_wds_reported_fuel_id CHECK (LEN(observation_id)=64 AND observation_id COLLATE Latin1_General_BIN2 NOT LIKE '%[^0-9a-f]%')
    );
    CREATE INDEX IX_wds_reported_fuel_series ON wds.reported_fuel_market_observations
        (source_id,series,product,period_start,period_end,unit);
END;
