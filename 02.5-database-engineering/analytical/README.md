# Analytical database

[Restore and verify](../SETUP_DATABASE.md) · [Database diagram](ER.md) · [Analysis coverage](ANALYSIS_SCOPE.md) · [Aggregation rules](AGGREGATION_METHODOLOGY.md)

All 42 active datasets are accounted for. The verified database has 43,069,215 rows in 107 tables, 70 views and 23 inline table-valued functions. The [compressed backup](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/releases/tag/wds-analytical-opt08-20261211) contains 5,335,990,272 bytes in ten parts. [Restore checks](OPT09_RESTORE.md) · [Final certificate](DELIVERY_FINAL.md)

Historical MIMIT data include 287,541,095 comparable petrol and diesel observations plus 98,394,059 observations retained separately because classification was uncertain. The current station feed remains separate. Only aggregate histories are available in this profile. HICP data can be expanded without loss.

The verified restore used a separate database on the same SQL Server instance. A new container, cross-host recovery and a full source rebuild have separate validation requirements.
