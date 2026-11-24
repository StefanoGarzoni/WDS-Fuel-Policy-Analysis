# MIMIT historical station prices — offline SQL 2022 evidence handoff

**State:** completed and independently reviewed on 2026-11-24; historical station prices are [S09](CERTIFICATION.md) for the certified 47-quarter original source vintage. This document preserves the original recovery procedure for reproducibility. This handoff runs **without GitHub Actions** or additional GitHub compute charges.

## Existing verified evidence

- SHA-pinned source: all 47 original price quarterly TARs, 2015 Q1–2026 Q3, stored as GitHub Release assets (with 47 historical registry archives). The original S06 ledger on `main` reports 385,935,353 price observations, 196 quarantined exceptions and 3 original identical duplicates.
- Successful real SQL jobs: 36 quarters from run `45190269813`, three independent label-collision repairs from `45203451590`, two repairs from `45203594473`, and 2020 Q3 from `45210145501` = **42 distinct previously successful quarters**. Failed jobs are not proof.
- Original recovery targets: **2020 Q4, 2025 Q4, 2026 Q1, 2026 Q2, 2026 Q3**. All five subsequently passed real local SQL Server 2022 Developer checks, covering 42,954,402 canonical observations.

## Prerequisites on an owner-controlled Windows PC

- Windows 11 with Docker Desktop **Linux containers** enabled; at least 16 GiB RAM recommended, several tens of GB free on the Docker disk and the working volume. Docker must be running; SQL Server image is approximately gigabytes.
- Python 3.11 or newer, Git, [GitHub CLI](https://cli.github.com/), [Microsoft ODBC Driver 18 for SQL Server](https://learn.microsoft.com/sql/connect/odbc/download-odbc-driver-for-sql-server) and `pyodbc==5.2.0`. These are local components, not GitHub Actions.
- Signed into GitHub CLI with access to the private repository and its original Releases; use `gh auth login` and verify with `gh auth status`. No token should be pasted into ChatGPT or committed. Docker SQL password is generated randomly for each test and not stored.
- Checkout the **`work/mimit-prices-s07-bounded-corrected-20261123`** branch. The `main` branch does *not* include this runner or the corrected day-bounded verifier yet.

```powershell
# In a PowerShell terminal, after installing the prerequisites and starting Docker:
gh auth login
gh repo clone StefanoGarzoni/WDS-Fuel-Policy-Analysis
cd WDS-Fuel-Policy-Analysis
git switch work/mimit-prices-s07-bounded-corrected-20261123
python -m pip install pyodbc==5.2.0
python -m unittest discover -s 01-data-collection/fuel-market/mimit-station-prices -p test_run_mimit_missing_sql_local.py -v
python 01-data-collection/fuel-market/mimit-station-prices/run_mimit_missing_sql_local.py
```

Default output directory is `%USERPROFILE%\WDS_MIMIT_SQL_PROOFS` outside Git. Run in a PowerShell console and keep the output/log. Each missing quarter is SHA-verified against immutable Releases, renormalized and compared to the independent S06 ledger, loaded into a fresh disposable SQL Server 2022 Docker database, checked row-by-row twice, deliberately modified/rolled back, and removed from disposable staging **one complete source day at a time**. The next quarter only begins if the previous one succeeds. Original TAR bytes are not edited. This SQL verification is **not a permanent WDS database deployment**.

### If interrupted

The tool refuses to overwrite previously written evidence. To run only the remaining quarters:

```powershell
python 01-data-collection/fuel-market/mimit-station-prices/run_mimit_missing_sql_local.py --quarter 2025Q4 --quarter 2026Q1 --quarter 2026Q2 --quarter 2026Q3 --no-collect
```

Adapt the list to the quarters that are still incomplete, retaining finished quarter output folders. If all five are complete, run:

```powershell
python 01-data-collection/fuel-market/mimit-station-prices/run_mimit_missing_sql_local.py --collect-only
```

A nonzero exit indicates **failure**, not a certified source: send the terminal error and the names of completed quarter folders for diagnosis. A failed quarter cannot enter the final S08 handoff.

## What to return

After successful completion, the output directory contains `WDS_MIMIT_LOCAL_SQL_PROOFS.zip` (five local reports) and **`WDS_MIMIT_47_ORIGINAL_SQL_S08_HANDOFF.zip`** (all 47 original SQL reports, each source QA, independent S06 reports, full reconciliation, provenance and SHA256SUMS).

The owner-supplied ZIP was independently reviewed and is now [retained byte-for-byte](processed/WDS_MIMIT_47_ORIGINAL_SQL_S08_HANDOFF.zip). [Reverification](verify_offline_s09_handoff.py) checks the immutable archive, all 196 file hashes, exact original source ledger, proof fields and local code SHA-256. `--check-github` additionally checks historical successful-job and artifact metadata while available. No hosted Actions execution is required. The old Actions-only S09 publisher is not applicable to this mixed-origin certificate.

## Security / billing

This procedure does not create or run any GitHub Actions workflow, does not enable paid GitHub services, does not push source archives to Git, and does not retain the disposable SQL database. The SQL Server Developer container is suitable for development and nonproduction testing, not a production WDS database.