# SQL GUI — analytical profile

Install SSMS manually on Windows, or use another SQL Server client with ODBC Driver 18. Restore via root setup first. Use the printed server endpoint `127.0.0.1,<port>` and restored database name; SQL authentication, encryption on, trust server certificate only for this local self-signed instance. Do not expose the port to the network. The setup uses local SA credentials solely for administrative restore; create a dedicated query login before ordinary analysis.

As administrator in SSMS, replace the example database identifier and password with the actual restored database and a strong unique secret. Never commit or paste secrets. Execute only once using a new login name:

```sql
USE master;
CREATE LOGIN wds_research_reader WITH PASSWORD = '<choose a strong password>';
GO
USE [WDS_analytical_restore_REPLACE_WITH_ACTUAL];
CREATE USER wds_research_reader FOR LOGIN wds_research_reader;
GRANT SELECT ON SCHEMA::wds TO wds_research_reader;
GO
```

Reconnect as reader, select the restored database. No insert/update/delete permissions are granted. Confirm with `SELECT DB_NAME(), USER_NAME();` and:

```sql
SELECT TOP (10) period_start, province_source, fuel_family,
       eligible_count,
       CAST(eligible_sum_milli AS decimal(38,6)) /
           NULLIF(eligible_count,0) / 1000 AS mean_price
FROM wds.fuel_prices_province_monthly
WHERE fuel_family = 'petrol' AND price_unit = 'L'
ORDER BY period_start, province_source;
```

The sample is an individual source-label group, not a regional/national mean. Never sum across daily/weekly/monthly grains or combine unknown units. Use [scope](analytical/ANALYSIS_SCOPE.md). ODBC runtime reader validation PASS (2026-12-11): 423,402 monthly rows readable; actual UPDATE denied; temporary login removed. Actual SSMS interaction was not tested. Create the permanent reader as documented; do not reuse SA for ordinary analysis. See [final certificate](analytical/DELIVERY_FINAL.md).
