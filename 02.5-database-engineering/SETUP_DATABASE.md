# Setup and usage — analytical delivery candidate

OPT08A backup PASS (5,335,990,272 bytes, 10 parts). Root `setup_database.py` and private Release publication/restore candidate implemented. **Not yet runtime-certified:** do not call the release final before OPT09. Full and source rebuild explicitly fail closed; no analytical substitution.

## Manual prerequisites

Git, GitHub CLI (`gh auth login`, authenticated access to private repository), Python 3.11, Docker Desktop Linux containers / Linux Docker Engine, Microsoft ODBC Driver 18 for SQL Server, SQL Server 2022 Developer image ID `sha256:548ecf4a83632020d95dfc744bac431f91e31458c2a785b61275941abae7c2bf` (version 16.0.4325.4). Install manually: `python -m pip install -r 02.5-database-engineering/requirements-delivery.txt`. Image registry digest to be recorded from the fixed PC publication receipt; manually pull that exact digest when available, do not substitute a different image silently. At least 40 GiB free host disk before download/restore; container filesystem headroom checked separately. No system auto-install. Developer edition is for development/testing, not production.

## Analytical installation

From a clean checkout after candidate assets are published:

```powershell
python setup_database.py --mode analytical --work-dir "$HOME\WDS-delivery"
python setup_database.py --mode analytical --work-dir "$HOME\WDS-delivery" --verify
```

Default mode is analytical. A new named container and owned volume are created only when requested installation runs without an existing container. For the fixed-PC independent test, use `--existing-container <owned SQL container ID>` to avoid a second memory-heavy SQL Server instance. A new unique database and distinct MDF/LDF paths are always used; existing databases never overwritten. The verification proves clean-clone download/restore to an independent database, not independent host/server recovery if the same SQL instance is reused. Keep workdir, downloaded chunks, and state. --verify reuses local evidence and restores nothing. Existing conflicting/partial targets fail closed. No auto-delete, no REPLACE.

Release is private and pinned by tag, commit, asset name/size and local SHA-256; chunks are downloaded into local cache and assembled into a verified backup. SQL VERIFYONLY and checksum restore then exact schema, all 107 table counts, source census, prior receipts, 182 MIMIT partitions, moments, native inventories, and exact three semantic CSV digests. Source and Full untouched; SQL backup/restore history is server metadata. The printed host/port and restored database name are for query access; use a read-only login as documented.

[SQL GUI guide](SQL_GUI_GUIDE.md) · [Python guide](PYTHON_DB_GUIDE.md) · [profile scope](analytical/ANALYSIS_SCOPE.md) · [delivery gate](analytical/OPT08B_DELIVERY.md)
