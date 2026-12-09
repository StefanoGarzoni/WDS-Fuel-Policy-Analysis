# OPT03/04 — executable MIMIT quarter pilot

**Status: code candidate committed, owner runtime/self-test and benchmark pending.** No database connection, no modification of DB02, no final aggregation certification. Uses the pinned Phase 1 normalized files at source commit e85cda202976db76ccf9fabd025a7d8edf4eac9d. Reuses valid normalized gzip pairs when available or downloads original archive pair and reruns the two certified normalizers. SHA-256 must match the pinned normalized outputs exactly; no silent normalization drift. This pilot uses DuckDB 1.4.3, explicit source headers and integer price moments, left join with unique keys, count and full summary Parquet readback gates. It retains all fuel labels and marks anomalies/missing registry. Output contains daily, weekly-preview, monthly and exact boundary observations. It does NOT finalize cross-quarter weeks or harmonize territory/brand labels yet.

Expected real 2019Q1: 8,398,152 price facts; 2,010,651 registry facts; 8,395,992 exact-day matches; 2,160 unmatched; 90 price days. The source quarter and output pins are in the machine-readable manifest. Output evidence ZIP contains JSON receipts, no massive Parquet files. Preserve entire output directory for subsequent audit; share ZIP first.

Use a new local venv, authenticated gh and 20 GiB minimum physical free on cache/output volumes. Run on fixed PC only, after DB02 has stopped. If reusing fixed-PC B03F0 work, verify both normalized SHA-256 pins before passing --normalized-dir. Otherwise reuse the existing B01 release cache. Example from repo root (PowerShell 5.1):

```powershell
python -m pip install -r 02.5-database-engineering/analytical/requirements-pilot.txt
python -B 02.5-database-engineering/analytical/aggregate_mimit.py --self-test
python -B 02.5-database-engineering/analytical/aggregate_mimit.py --repo . --cache "$env:LOCALAPPDATA\WDS\opt-mimit-cache" --out "$HOME\Downloads\WDS_OPT_MIMIT_PILOT" --quarter 2019Q1 --threads 6 --memory-gib 8
```

Owner execution must return OPT_MIMIT_SELF_TEST_PASS and OPT_MIMIT_QUARTER_PILOT_PASS. Pilot summary reports timing and group counts, exact input totals, matched/unmatched, raw and eligible integer moments, artifact hashes and limits. On failure keep partial evidence and cache. No claim of successful execution merely from commit. Full SQL candidate migration and final mapping/merge/load tests are separate next gates.

**Current execution decision:** run on fixed PC only, reuse pinned B03F0 normalized CSV gzip pair if available (or B01 original archive cache). DB02 voluntary stop confirmed; preserve all volume/cache/checkpoint data. No laptop benchmark required.

[Fixed-PC orchestrator](run_fixed_pilots.ps1) runs MIMIT and HICP pilots sequentially with pinned files and an evidence bundle. SQL Server remains untouched. It is not the final database builder.
