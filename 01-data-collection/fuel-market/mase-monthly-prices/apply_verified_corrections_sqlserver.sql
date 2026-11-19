-- Optional, manual legacy SQL Server correction for MASE January 2002 petrol.
-- Data source values use original units (EUR / 1000 litres), NOT EUR/litre.
-- Verified NETTO value 285.16: historic Italian Parliament Appendix B1.14.
-- https://documenti.camera.it/_dati/leg14/lavori/documentiparlamentari/indiceetesti/011/003v3/INTERO.pdf
-- Raw JSON and versioned corrected analytical CSV are never edited by this SQL.
-- This script is NOT executed automatically. Review target DB and backup first.

SET XACT_ABORT ON;
BEGIN TRY
    BEGIN TRANSACTION;

    IF (
        SELECT COUNT(*)
        FROM dbo.FuelPrices
        WHERE [year] = 2002 AND [month] = 1 AND product_code = 1
          AND ABS(price - 992.39) < 0.001
          AND ABS(iva - 165.40) < 0.001
          AND ABS(accisa - 541.83) < 0.001
          AND ABS(netto - 285.30) < 0.001
    ) <> 1
        THROW 51001, 'Expected exactly one unchanged original petrol 2002-01 row; no update applied.', 1;

    UPDATE dbo.FuelPrices
    SET netto = 285.16
    WHERE [year] = 2002 AND [month] = 1 AND product_code = 1
      AND ABS(price - 992.39) < 0.001
      AND ABS(iva - 165.40) < 0.001
      AND ABS(accisa - 541.83) < 0.001
      AND ABS(netto - 285.30) < 0.001;

    IF @@ROWCOUNT <> 1
        THROW 51002, 'Unexpected row count; rolling back correction.', 1;

    COMMIT TRANSACTION;
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
    THROW;
END CATCH;
