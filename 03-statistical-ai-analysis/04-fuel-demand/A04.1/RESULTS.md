# A04.1 RESULTS - consumption evolution and seasonality

## 1. Question
How did Italian petrol and diesel consumption evolve in 2019-2025, what is seasonal, and how do price changes line up with consumption changes at lags 0-3 months?

## 2. Data and real coverage
MASE definitive consumption, 84 months x 2 fuels = 168 rows, complete; prices MASE and MIMIT complete (`colleague-common/outputs/demand_it_monthly.parquet`). Units: tonnes/month (values are multiples of 1000 t).

## 3. Method
See METHODOLOGY.md. [D] for levels, YoY, index, seasonality; [A] for correlations.

## 4. Results (numbers from `outputs/*.csv`)
- [D] Annual totals (`annual_totals.csv`): diesel 23.80 Mt (2019) -> 19.93 Mt (2020, -16.2%) -> 23.26 Mt (2025, 97.7% of 2019). Petrol 7.34 Mt (2019) -> 5.79 Mt (2020, -21.2%) -> 8.94 Mt (2025, 121.8% of 2019).
- [D] Divergence: petrol grew every year since 2021 (+3.9% in 2025); diesel stayed flat-to-down (-1.1% in 2025). Petrol share of petrol+diesel tonnes rose from 23.6% (2019) to 27.8% (2025), +4.2 pp.
- [D] Pandemic: lowest YoY in April 2020, diesel -58.5%, petrol -73.9% (relative to April 2019). 2021 YoY (+16.1% diesel, +21.9% petrol) is a base effect.
- [D] Seasonality: July is the peak month for both fuels (diesel ratio 1.13, petrol 1.20 of the moving average) and April the trough (0.89 and 0.85). Petrol's seasonal amplitude is larger.
- [A] Lag correlations on deseasonalised log MoM changes (n = 80-83): all within the naive interval around zero. Petrol r = +0.10 (k=0, 95% [-0.12, 0.31]), +0.07 (k=1), -0.01 (k=2), -0.12 (k=3, [-0.33, 0.10]); diesel +0.08 (k=0), +0.14 (k=1, [-0.08, 0.34]), -0.01 (k=2), -0.14 (k=3). Without Mar-Dec 2020 the k=1 diesel value is +0.25 and petrol +0.16. No robust negative contemporaneous co-movement.
- [A] Misleading specifications: YoY log changes show positive r (petrol +0.49, diesel +0.44 at k=0) and log levels r = +0.56 / +0.39: both are driven by the 2020 collapse and 2021-22 recovery (activity moves price and consumption together) and by shared trends, not by a demand response.

## 5. Economic meaning
Fuel consumption is dominated by activity shocks (2020), a steady shift towards petrol (fleet composition, petrol cars/hybrids) and a strong summer season. Simple correlations between price and quantity do not reveal a demand curve; A04.2 handles that with controls.

## 6. Robustness and limits
Results with/without 2020 are in `lag_correlations.csv`. The Fisher intervals ignore autocorrelation and are too narrow. Diesel includes freight; petrol is `petrol_auto_total`. 84 months give low power.

## 7. Literature
Benchmark only: ST016 (BVAR, 2002-2020, impact elasticities -0.22 to -0.31) is the comparison for A04.2; A04.1 is descriptive and replicates no study.

## 8. Links
`outputs/monthly_trends.csv`, `annual_totals.csv`, `seasonality.csv`, `lag_correlations.csv`, `outputs/chart_data/`, `figures/A04.1_fig01..06`, `scripts/run_a041.py`, `outputs/run_manifest.json`, `outputs/qa.json`. 2026 extension: `extensions/2026/RESULTS.md`.
