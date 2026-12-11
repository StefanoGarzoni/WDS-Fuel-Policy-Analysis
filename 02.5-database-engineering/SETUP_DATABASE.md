# Setup and usage — interface contract

**OPT08A backup candidate implemented; setup/restore CLI still planned. Do not run proposed setup commands until OPT08B and release manifests exist.**

Manual prerequisites: Git, authenticated GitHub CLI access to private Releases, supported Python (baseline 3.11), pinned project Python dependencies, Docker (Linux containers), SQL Server 2022 Developer for academic nonproduction use, Microsoft ODBC Driver 18 and host free-space check. Actual version pins and step-by-step Windows/Linux commands to be verified during OPT08. No automatic installation of system prerequisites.

The root `setup_database.py` will delegate to `analytical/build_database.py` or `full/build_database.py` (planned paths). Default restore mode downloads only the selected profile backup chunks, checks identity/size/SHA, joins chunks, restores to a distinct database and verifies the actual restored database. `--rebuild` recreates from certified inputs, `--verify` does not mutate data. Reject conflicting target identities; never overwrite existing databases without explicit operator decision. Cache/resume and machine-readable evidence are mandatory.

Separate guides `SQL_GUI_GUIDE.md` (SSMS installation and queries) and `PYTHON_DB_GUIDE.md` (read-only pyodbc/SQLAlchemy/Pandas and Jupyter) will be written and verified at OPT08. Each profile README must include its own schema, analyses, resource requirements, setup and limitations. No password committed; use local secrets and a documented read-only login.


**2026-12-11 OPT07B runtime PASS:** 42 dataset routes, exact live inventories, 564 national / 11,796 regional monthly groups, 287,541,095 comparable MIMIT observations, 336 unique smoke-panel rows over 84 months. Independent ZIP SHA/CRC and eight additive-statistic CSV reconciliation PASS. Core semantic gate accepted within documented limits; OPT08A backup candidate implemented, runtime pending. See [backup gate](analytical/OPT08A_BACKUP.md). Final release and independent restore remain open; Full not certified.
