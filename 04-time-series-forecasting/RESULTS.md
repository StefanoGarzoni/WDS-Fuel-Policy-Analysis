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

[Benchmark evidence](01-forecast-benchmark/README.md). Exact 36-file S01 import/push PASS at 4429d77. Next P4-S02: monthly net price conditional SARIMAX, fiscal reconstruction, market/supply sensitivity and calibrated uncertainty; retrospective follow-up, not independent untouched test.

## P4-S02

Implemented, runtime pending. Conditional SARIMAX and gross reconstruction, comparison with S01, empirical interval sensitivity, illustrative oil/stock/fiscal paths. No measured findings yet.

## S02 reviewed findings

**REVIEWED — 2026-12-12.** Archive SHA-256 `ac4200bdb8a84651b7e00028703fca75b10cc6b4ec932a7ff053302b6de4e74a`. 36 files, 34 manifest artifacts, eight figure triples. 1,540 prediction rows, 168 scenarios, 112 origins (56 per fuel), zero fits failed after retry, 11.493 s. All 120 metric rows independently reconciled from CSV (max error 1.42e-14). S01 comparison uses S02 common dates (notably diesel monthly h1 n=21). 

All six validation selections among S02 candidates are gross naive. Validation-selected S01 petrol h6 seasonal naive is separately retained, with better validation MAE than S02 gross naive (10.07 vs 11.66 cent/L). Do not reinterpret S02 selection as replacing the S01 champion. Test common MAE cent/L, naive / market SARIMAX / stock SARIMAX:
- Petrol h1 4.818 / 5.192 / 5.244; h3 8.484 / 8.804 / 8.829; h6 13.795 / 12.172 / 12.229.
- Diesel h1 5.895 / 6.380 / 6.467; h3 12.272 / 16.502 / 16.559; h6 18.825 / 17.761 / 17.732.

Neither market nor stock model beats naive in validation; stocks do not consistently improve the market variant. Test h6 gains exploratory, no reselection. Fixed interval 84/112 covered (75.0%), mean width .26680 EUR/L; adaptive 73/112 (65.18%), width .18021. Adaptive narrower but undercovers, not recommended as final. 

All 168 scenario accounting identities independently verified (max residual 7.77e-16 EUR/L); tax-only ±.10 EUR/L yields ±12.2 cent/L gross mechanically at fixed net/VAT. Final market log-oil lag-2 coefficients negative (petrol −.02609, diesel −.05031), likewise stock variant (−.02710/−.05065); at h6 +20% unknown oil implies market scenario −.543/−1.240 cent/L. Do not interpret as structural oil response: lag-only model omits contemporaneous transmission; convergence does not establish economic validity. Retain all scenarios as diagnostics; not endorsed as economically credible directional oil scenarios. Stock coefficients positive in this specification; not comparable with Phase 3 YoY regression estimands. Frozen reference-period origin and assumed availability lags, not verified historical public-release times. No live forecast or causal claim.

Next S03: conditional dynamic log-change ARX including contemporaneous oil scenario and lagged oil, plus fixed forecast combination and settled-residual interval sensitivity. Test already inspected, exploratory follow-up. Exact artifact publication pending checked import.

## P4-S03

Implemented, runtime pending. Frozen equal blend, annual stress metrics, settled-residual intervals and dynamic conditional oil scenario sensitivity. No measured results accepted yet.
