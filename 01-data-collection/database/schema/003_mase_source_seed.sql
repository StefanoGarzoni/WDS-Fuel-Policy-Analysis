-- SQL Server: idempotent MASE source + raw snapshot registration.
-- Apply AFTER 001_provenance.sql. This does not insert fuel-price observations.
-- Snapshot SHA-256 is copied from processed/validation_report.json.

IF NOT EXISTS (
    SELECT 1 FROM dbo.data_sources WHERE source_id = 'MASE_MONTHLY_FUEL_PRICES'
)
BEGIN
    INSERT INTO dbo.data_sources (source_id, category, dataset_slug, official_url)
    VALUES (
        'MASE_MONTHLY_FUEL_PRICES',
        'fuel-market',
        'mase-monthly-prices',
        N'https://sisen.mase.gov.it/dgsaie/prezzi-mensili-carburanti'
    );
END;

IF NOT EXISTS (
    SELECT 1 FROM dbo.source_snapshots
    WHERE source_id = 'MASE_MONTHLY_FUEL_PRICES'
      AND snapshot_sha256 = '6e8a0b94197409f92bda62aeb7c2ff4ad58a78847c89c1f32613216ecd5c4f79'
)
BEGIN
    INSERT INTO dbo.source_snapshots (
        source_id, snapshot_sha256, raw_file_path, retrieved_at, published_at
    )
    VALUES (
        'MASE_MONTHLY_FUEL_PRICES',
        '6e8a0b94197409f92bda62aeb7c2ff4ad58a78847c89c1f32613216ecd5c4f79',
        N'01-data-collection/fuel-market/mase-monthly-prices/raw/prezzi_carburanti_mensili_dati_completi_dal_1996_a_20261118.json',
        NULL, NULL
    );
END;
