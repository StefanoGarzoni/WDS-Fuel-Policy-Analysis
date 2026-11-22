-- ECB daily original reference EUR/USD; verified only after S07 real-data CI.
-- Execute after 001_provenance.sql. Does not mutate legacy dbo tables.
IF SCHEMA_ID(N'wds') IS NULL THROW 51031, 'Initialize wds provenance before ECB', 1;

IF OBJECT_ID(N'wds.exchange_rates', N'U') IS NULL
BEGIN
    CREATE TABLE wds.exchange_rates (
        source_id VARCHAR(64) NOT NULL,
        source_snapshot_sha256 CHAR(64) NOT NULL,
        quote_date DATE NOT NULL,
        base_currency CHAR(3) NOT NULL,
        quote_currency CHAR(3) NOT NULL,
        usd_per_eur DECIMAL(18,10) NOT NULL,
        eur_per_usd DECIMAL(22,14) NOT NULL,
        CONSTRAINT PK_wds_exchange_rates PRIMARY KEY
          (source_id, quote_date, base_currency, quote_currency),
        CONSTRAINT FK_wds_exchange_rates_snapshot FOREIGN KEY
          (source_id, source_snapshot_sha256)
          REFERENCES wds.source_snapshots(source_id, snapshot_sha256),
        CONSTRAINT CK_wds_exchange_rates_pair CHECK
          (base_currency='EUR' AND quote_currency='USD'),
        CONSTRAINT CK_wds_exchange_rates_amount CHECK
          (usd_per_eur > 0 AND eur_per_usd > 0)
    );
    CREATE INDEX IX_wds_exchange_rates_date ON wds.exchange_rates (quote_date)
      INCLUDE (usd_per_eur, eur_per_usd, source_id);
END;
