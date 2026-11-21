-- Add the original source's reporting date without changing existing MASE monthly facts.
-- This date is NOT proof of exact publication time (published separately, often Tuesdays).
IF COL_LENGTH('wds.fuel_prices', 'source_report_date') IS NULL
BEGIN
    ALTER TABLE wds.fuel_prices ADD source_report_date DATE NULL;
END;
