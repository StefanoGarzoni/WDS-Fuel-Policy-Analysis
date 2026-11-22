-- Canonical original market commodity observations; MASE and ECB schemas unaffected.
-- S07 requires executing and reconciling actual FRED/EIA Brent data, not synthetic fixtures alone.
IF SCHEMA_ID(N'wds') IS NULL THROW 51201, 'Initialize wds provenance', 1;

IF OBJECT_ID(N'wds.oil_market_prices', N'U') IS NULL
BEGIN
    CREATE TABLE wds.oil_market_prices (
        source_id VARCHAR(64) NOT NULL,
        source_snapshot_sha256 CHAR(64) NOT NULL,
        observation_date DATE NOT NULL,
        commodity_code VARCHAR(48) NOT NULL,
        quote_currency CHAR(3) NOT NULL,
        quote_unit VARCHAR(24) NOT NULL,
        source_quote_text VARCHAR(40) NOT NULL,
        price_per_unit DECIMAL(15,5) NOT NULL,
        CONSTRAINT PK_wds_oil_market_prices PRIMARY KEY
          (source_id, observation_date, commodity_code, quote_currency, quote_unit),
        CONSTRAINT FK_wds_oil_market_prices_snapshot FOREIGN KEY
          (source_id, source_snapshot_sha256)
          REFERENCES wds.source_snapshots(source_id, snapshot_sha256),
        CONSTRAINT CK_wds_oil_market_price_positive CHECK (price_per_unit > 0)
    );
    CREATE INDEX IX_wds_oil_market_date
      ON wds.oil_market_prices (observation_date, commodity_code, source_id)
      INCLUDE (price_per_unit, quote_currency, quote_unit);
END;
