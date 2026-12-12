Status: RUN_PASS (not REVIEWED) - associative [A]; tax and market components not distinguishable from zero or from each other; excise identified from 6 months only; 2026 extension RUN_PASS

# A04.3 - Tasse vs mercato

**Owner:** Colleague - **Priority:** P1.

[Research design](../../RESEARCH_DESIGN.md) - [Output contract](../../OUTPUT_CONTRACT.md) - [Method](METHODOLOGY.md) - [Results](RESULTS.md).

Shared inputs: `colleague-common/outputs/demand_it_monthly.parquet` (and `demand_it_monthly_2026.parquet` for the extension). Entry points: `scripts/run_a043.py` (main 2019-2025), `extensions/2026/scripts/run_a043_2026.py`; library `scripts/a043_lib.py`.

Outputs: `outputs/{coefficients,diagnostics,excise_change_months}.csv`, `tax_market_sample.parquet`, `chart_data/`, `figures/`, `qa.json`, `run_manifest.json`; extension in `extensions/2026/`.
