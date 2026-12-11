# Setup and usage — analytical database

OPT08A backup PASS (5,335,990,272 bytes, 10 parts). Root `setup_database.py` implemented. **PASS_ANALYTICAL_DELIVERY:** OPT09 clean-clone download and distinct-database restore, read-only smoke test and final private Release promotion passed. [Final certificate](analytical/DELIVERY_FINAL.md). Full and source rebuild explicitly fail closed; no analytical substitution.

## Manual prerequisites

Git, GitHub CLI (`gh auth login`, authenticated access to private repository), Python 3.11, Docker Desktop Linux containers / Linux Docker Engine, Microsoft ODBC Driver 18 for SQL Server, SQL Server 2022 Developer image ID `sha256:548ecf4a83632020d95dfc744bac431f91e31458c2a785b61275941abae7c2bf` (version 16.0.4325.4). Install manually: `python -m pip install -r 02.5-database-engineering/requirements-delivery.txt`. Manually pull the exact registry digest: `docker pull mcr.microsoft.com/mssql/server@sha256:4525e3efac9f3e241cb003bb2ff2a82818b502f37e12049d788b1a9fa7e13b7f`. Verify `docker image inspect` matches the image ID above. Do not silently substitute another image. At least 40 GiB free host disk before download/restore; container filesystem headroom checked separately. No system auto-install. Developer edition is for development/testing, not production.

## Analytical installation

From a clean checkout of current main (not the older backup tag or 8125e95), after installing the prerequisites:

```powershell
python setup_database.py --mode analytical --work-dir "$HOME\WDS-delivery"
python setup_database.py --mode analytical --work-dir "$HOME\WDS-delivery" --verify
```

Default mode is analytical. A new named container and owned volume are created only when requested installation runs without an existing container. For the fixed-PC independent test, use `--existing-container <owned SQL container ID>` to avoid a second memory-heavy SQL Server instance. A new unique database and distinct MDF/LDF paths are always used; existing databases never overwritten. The owner test passed on the same SQL instance with a distinct restored database. The new-container default path and cross-host restore remain untested; the explicit existing-container path is the tested route. Keep workdir, downloaded chunks, and state. --verify reuses local evidence and restores nothing. Existing conflicting/partial targets fail closed. No auto-delete, no REPLACE.

Release is private and pinned by tag, commit, asset name/size and local SHA-256; chunks are downloaded into local cache and assembled into a verified backup. SQL VERIFYONLY and checksum restore then exact schema, all 107 table counts, source census, prior receipts, 182 MIMIT partitions, moments, native inventories, and exact three semantic CSV digests. Source and Full untouched; SQL backup/restore history is server metadata. The printed host/port and restored database name are for query access; use a read-only login as documented.

[SQL GUI guide](SQL_GUI_GUIDE.md) · [Python guide](PYTHON_DB_GUIDE.md) · [profile scope](analytical/ANALYSIS_SCOPE.md) · [delivery gate](analytical/OPT08B_DELIVERY.md)

## Accepted release and limits

[Private Release](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/releases/tag/wds-analytical-opt08-20261211) · [OPT09 acceptance](analytical/OPT09_RESTORE.md). 16 final assets: 15 original backup/manifest/evidence assets and the exact OPT09 restore evidence. Backup manifest is immutable and records creation-time candidate status; current certification is in OPT09 review, not a modified backup manifest. 16 min 16 s measured clean-clone download/restore/validation on the fixed PC. Full/rebuild remain guarded. The original source candidate and the restored database are distinct; never remove either automatically.

## Already installed on the fixed PC

No restore needed to start Phase 3. Last successful endpoint: `127.0.0.1,61581`, database `WDS_analytical_restore_a83b59ef93d66d1f`, schema `wds`. Confirm container/endpoint availability and create a dedicated permanent reader using the GUI guide. Temporary test login removed; never archive passwords. No need to rerun final promotion.
