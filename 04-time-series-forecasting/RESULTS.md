# Phase 4 — Results

## P4-S01 R2 — REVIEWED, 2026-12-12

Sparse-checkout recovery confirmed; successful execution at a51ec24ba96b5d1622b0a5f1b4cdffa4064e73db. Archive SHA-256 `a71f76fea0bf5d15f2f374fe98cf7af37c7e4d0e23994c1029e801143eaf4463`. 36 files, 34 manifest artifacts, eight PNG/SVG/chart CSV triples, 143.196 s. Four series, 5,622 observed predictions, 12 final archived-vintage predictions. Four nonconvergent ARIMA fits generate 12 horizon failure rows; no silent substitution. Monthly 142/142 observations each, weekly 601/620 each (19 missing). All 384 MAE/RMSE/bias rows independently reconstructed from CSV, max absolute difference 1.12e-14 cent/L. PNGs visually checked. Parquet bytes verified by SHA, not independently decoded.

| Frequency / horizon | Petrol selected / test MAE cent/L | Diesel selected / test MAE cent/L |
|---|---|---|
| Weekly 1 | Ridge Market / 1.4782 | Boost Market / 2.0329 |
| Weekly 4 | ARIMA / 3.8960 | ETS / 6.0893 |
| Weekly 12 | Boost Market / 10.7619 | Boost / 14.8233 |
| Monthly 1 | Naive / 4.8177 | Naive / 5.4526 |
| Monthly 3 | Naive / 8.4841 | Naive / 12.2716 |
| Monthly 6 | Seasonal Naive / 15.2231 | Naive / 18.8254 |

Validation selection preserved. Weekly one-step MAE improvement vs naive 24.1% petrol, 4.8% diesel, four-week 12.2%/3.0%; twelve-week chosen models worse than naive. Monthly simple baselines dominate validation. No re-selection on test. Pooled interval coverage 184/247 = 74.49%; descriptive pooling across heterogeneous horizons, not independent samples. Monthly six-month coverage 56.25% both fuels; systematic underprediction in 2026, especially diesel. Intervals not guaranteed. Weekly last origin 2026-11-16 and monthly 2026-10; no current live forecast claim. Reference-period timing and historical source vintages not point-in-time certified.

[Benchmark evidence](01-forecast-benchmark/README.md). Exact 36-file publication pending checked import. Next P4-S02: monthly net price conditional SARIMAX, fiscal reconstruction, market/supply sensitivity and calibrated uncertainty; retrospective follow-up, not independent untouched test.

## P4-S02

Implemented, runtime pending. Conditional SARIMAX and gross reconstruction, comparison with S01, empirical interval sensitivity, illustrative oil/stock/fiscal paths. No measured findings yet.
