-- Canonical aggregate fuel prices, SQL Server. Run AFTER 001_provenance.sql.
-- Design only; rows must come from validated processed exports.
-- Individual station prices must use a separate station-grain table.

IF OBJECT_ID(N'dbo.fuel_prices', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.fuel_prices (
        source_id VARCHAR(64) NOT NULL,
        source_snapshot_sha256 CHAR(64) NOT NULL,
        country_code CHAR(2) NOT NULL,
        period_start DATE NOT NULL,
        frequency VARCHAR(12) NOT NULL,
        fuel_type VARCHAR(32) NOT NULL,
        fuel_grade VARCHAR(32) NOT NULL,
        service_mode VARCHAR(24) NOT NULL,
        source_product_code INT NULL,
        retail_price_eur_l DECIMAL(12,5) NULL,
        net_price_eur_l DECIMAL(12,5) NULL,
        vat_eur_l DECIMAL(12,5) NULL,
        excise_eur_l DECIMAL(12,5) NULL,
        CONSTRAINT PK_fuel_prices PRIMARY KEY
            (source_id, country_code, period_start, frequency,
             fuel_type, fuel_grade, service_mode),
        CONSTRAINT FK_fuel_prices_snapshot FOREIGN KEY
            (source_id, source_snapshot_sha256)
            REFERENCES dbo.source_snapshots (source_id, snapshot_sha256),
        CONSTRAINT CK_fuel_prices_frequency CHECK
            (frequency IN ('day','week','month','quarter','year')),
        CONSTRAINT CK_fuel_prices_amounts CHECK (
            (retail_price_eur_l IS NULL OR retail_price_eur_l >= 0)
            AND (net_price_eur_l IS NULL OR net_price_eur_l >= 0)
            AND (vat_eur_l IS NULL OR vat_eur_l >= 0)
            AND (excise_eur_l IS NULL OR excise_eur_l >= 0)
        ),
        CONSTRAINT CK_fuel_prices_components CHECK (
            retail_price_eur_l IS NULL OR net_price_eur_l IS NULL
            OR vat_eur_l IS NULL OR excise_eur_l IS NULL
            OR ABS(retail_price_eur_l - net_price_eur_l
                   - vat_eur_l - excise_eur_l) <= 0.00010
        )
    );

    CREATE INDEX IX_fuel_prices_country_period
        ON dbo.fuel_prices (country_code, period_start, frequency, fuel_type);
END;
