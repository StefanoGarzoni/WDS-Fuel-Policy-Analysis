-- Official European Commission weekly consumer-price matrices, no unit conflation.
-- Exact source workbook FK, country/aggregate + product + tax status + week key.
IF SCHEMA_ID(N'wds') IS NULL THROW 51501, 'Initialize wds provenance before EU Oil Bulletin', 1;

IF OBJECT_ID(N'wds.eu_oil_bulletin_prices', N'U') IS NULL
BEGIN
    CREATE TABLE wds.eu_oil_bulletin_prices (
        source_id VARCHAR(64) NOT NULL,
        source_snapshot_sha256 CHAR(64) NOT NULL,
        period_start DATE NOT NULL,
        geography_code VARCHAR(3) NOT NULL,
        product_code VARCHAR(24) NOT NULL,
        tax_status VARCHAR(16) NOT NULL,
        original_unit VARCHAR(24) NOT NULL,
        original_price_text VARCHAR(70) NOT NULL,
        price_per_original_unit DECIMAL(38,24) NOT NULL,
        source_header VARCHAR(90) NOT NULL,
        original_excel_row INT NOT NULL,
        quality_status VARCHAR(24) NOT NULL,
        CONSTRAINT PK_wds_eu_oil_bulletin_prices PRIMARY KEY
         (source_id,period_start,geography_code,product_code,tax_status),
        CONSTRAINT FK_wds_eu_oil_bulletin_prices_snapshot FOREIGN KEY
         (source_id,source_snapshot_sha256)
         REFERENCES wds.source_snapshots(source_id,snapshot_sha256),
        CONSTRAINT CK_wds_eu_oil_products CHECK (
          product_code IN ('euro95','diesel','heating_oil','fuel_oil_1','fuel_oil_2','LPG')
        ),
        CONSTRAINT CK_wds_eu_oil_tax_status CHECK
         (tax_status IN ('with_tax','without_tax')),
        CONSTRAINT CK_wds_eu_oil_units CHECK (
          (product_code IN ('euro95','diesel','heating_oil','LPG') AND original_unit='EUR_PER_1000_L')
          OR (product_code IN ('fuel_oil_1','fuel_oil_2') AND original_unit='EUR_PER_TONNE')
        ),
        CONSTRAINT CK_wds_eu_oil_value CHECK (
          price_per_original_unit>=0 AND original_excel_row>=4 AND
          quality_status IN ('observed_zero','observed_positive','suspect_tax_inversion')
        )
    );
    CREATE INDEX IX_wds_eu_oil_country_week
      ON wds.eu_oil_bulletin_prices
      (geography_code,period_start,product_code,tax_status)
      INCLUDE (price_per_original_unit,source_snapshot_sha256);
END;

IF OBJECT_ID(N'wds.eu_oil_bulletin_fx_references', N'U') IS NULL
BEGIN
    CREATE TABLE wds.eu_oil_bulletin_fx_references (
        source_id VARCHAR(64) NOT NULL,
        source_snapshot_sha256 CHAR(64) NOT NULL,
        period_start DATE NOT NULL,
        geography_code VARCHAR(3) NOT NULL,
        source_price_sheet VARCHAR(16) NOT NULL,
        original_exchange_rate_text VARCHAR(70) NOT NULL,
        original_exchange_rate DECIMAL(38,24) NOT NULL,
        source_header VARCHAR(90) NOT NULL,
        original_excel_row INT NOT NULL,
        CONSTRAINT PK_wds_eu_oil_fx_refs PRIMARY KEY
          (source_id,period_start,geography_code,source_price_sheet),
        CONSTRAINT FK_wds_eu_oil_fx_refs_snapshot FOREIGN KEY
          (source_id,source_snapshot_sha256)
          REFERENCES wds.source_snapshots(source_id,snapshot_sha256),
        CONSTRAINT CK_wds_eu_oil_fx_value CHECK (
          original_exchange_rate>0 AND original_excel_row>=4
          AND source_price_sheet IN ('with_tax','without_tax')
        )
    );
END;
