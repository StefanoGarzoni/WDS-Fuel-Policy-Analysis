Status: BLOCKED (not REVIEWED) - regional BEV stock/registrations and regional income are not in the delivered DB; only a coverage audit was run, no regional analysis

# A05.6 - Territorio EV

**Owner:** Colleague - **Priority:** P1.

[Research design](../../RESEARCH_DESIGN.md) - [Output contract](../../OUTPUT_CONTRACT.md) - [Method](METHODOLOGY.md) - [Results](RESULTS.md).

Entry point: `scripts/run_a056_coverage.py` (read-only queries through the reader login). Output: `outputs/coverage.csv`, `qa.json`, `run_manifest.json`. No `regional_panel.csv` or `associations.csv`: they would require data the DB does not contain, and the method forbids imputation to force coverage.
