# A00 / P3-S01 — market data and EDA

Run `run_market.py --out <new external directory>` using dedicated reader and Python analysis environment. `--self-test` runs synthetic fixtures; no SQL. Runtime writes only files, never research tables. Query SQL is generated from fixed templates in the runner and saved verbatim per extraction. Output is a staged tree matching analysis folders; inspect and accept before committing. Do not copy local credentials or entire cache to Git.
