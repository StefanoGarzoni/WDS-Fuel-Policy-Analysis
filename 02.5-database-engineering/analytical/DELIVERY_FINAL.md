# Analytical delivery — final acceptance (2026-12-11)

**PASS_ANALYTICAL_DELIVERY.** Analytical Phase 2.5 completed within its declared scope. [Private final Release](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/releases/tag/wds-analytical-opt08-20261211) · [Setup](../SETUP_DATABASE.md) · [Physical ER](ER.md) · [Analysis scope](ANALYSIS_SCOPE.md).

- 42 active dataset routes, 107 tables, 43,069,215 physical rows; 70 views, 23 inline table-valued functions, 124 foreign keys.
- 5,335,990,272-byte compressed SQL backup, ten checksum-pinned chunks. Release ID 477946296: all 16 assets uploaded; final non-draft/non-prerelease status directly verified. Original 15 asset IDs, sizes and digests unchanged; OPT09_EVIDENCE.zip asset 865037528 added.
- Clean-clone download, assembly, actual restore into a distinct database on the same SQL Server instance and logical regression PASS in 975.701 s. Exact schema, table counts, source census, prior receipts, partition checks and three semantic CSV digests. [OPT09 acceptance](OPT09_RESTORE.md).
- Final reader and promotion gate PASS in 6.95 s: SELECT allowed; INSERT/UPDATE/DELETE/ALTER/CONTROL denied on tested table; actual no-op UPDATE rejected; 423,402 monthly rows readable. Temporary reader removed; research tables unchanged.
- [Exact final owner ZIP](evidence/WDS_DELIVERY_FINAL_EVIDENCE.zip), 953 bytes, SHA-256 `1c7f83388d9e1c36039e9ff08f91a0e9a21052a27b49c084e4634b7ae8f086b4`, CRC PASS. [Final machine-readable review](evidence/delivery_final_review_20261211.json).

## Phase 3 handoff

Aggregate research can begin using the existing accepted restored database. Last working endpoint: `127.0.0.1,61581`, database `WDS_analytical_restore_a83b59ef93d66d1f`, schema `wds`. The endpoint may change on later installations. Create a permanent reader as documented; the smoke-test login was deliberately removed. Never commit secrets.

Respect source scope, reporting units, service mode, geography, time, and vintage. Do not mix daily, weekly and monthly grains or sum quantiles/distinct counts. Use eligible exact moments for weighted statistics. Unresolved geography and unclassified fuel populations remain preserved. The 336-row integration smoke panel is a regression fixture across 84 months, two fuels and two EV vintages, not a forecasting-ready or causal dataset.

## Explicit non-certified scope

Full historical microdata and integrated from-sources rebuild are separate incomplete routes. Fresh-container and cross-host restore have not been runtime-tested. Actual SSMS GUI interaction has not been tested; ODBC reader access passed. The accepted restore used a distinct database in the existing SQL instance. No additional heavy import, download or restore is required to begin aggregate research on that instance. Deferred Actions artifact cleanup remains a separate maintenance task; no deletion authorized or performed. No scientific results or forecasts claimed.
