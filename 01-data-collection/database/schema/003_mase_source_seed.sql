-- Register original MASE 1996–2026 raw snapshot. Idempotent; no price rows written.
-- This script may also be executed by the Python canonical loader.
IF NOT EXISTS (
    SELECT 1 FROM wds.data_sources WHERE source_id = 'MASE_MONTHLY_FUEL_PRICES'
)
    INSERT INTO wds.data_sources (source_id, category, dataset_slug, official_url)
    VALUES ('MASE_MONTHLY_FUEL_PRICES', 'fuel-market', 'mase-monthly-prices',
        N'https://sisen.mase.gov.it/dgsaie/prezzi-mensili-carburanti');

IF NOT EXISTS (
    SELECT 1 FROM wds.source_snapshots
    WHERE source_id = 'MASE_MONTHLY_FUEL_PRICES'
      AND snapshot_sha256 = '272950f39020a0a9894a7786c3300d7eaaf4316b77bfbc75a20b4e42c370ddc0'
)
    INSERT INTO wds.source_snapshots (source_id, snapshot_sha256, raw_file_path, retrieved_at, published_at)
    VALUES ('MASE_MONTHLY_FUEL_PRICES',
        '272950f39020a0a9894a7786c3300d7eaaf4316b77bfbc75a20b4e42c370ddc0',
        N'01-data-collection/fuel-market/mase-monthly-prices/raw/prezzi_carburanti_mensili_dati_completi_dal_1996_a_20261118.json',
        NULL, NULL);
