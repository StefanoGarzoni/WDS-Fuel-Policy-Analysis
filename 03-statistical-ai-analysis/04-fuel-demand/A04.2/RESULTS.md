# A04.2 RESULTS - price elasticity of fuel demand (associative [A])

## 1. Question
By how much does Italian petrol/diesel consumption change when the price moves 1%, and do the two fuels differ?

## 2. Data and real coverage
`demand_it_monthly.parquet`: 84 months per fuel (2019-01..2025-12), no missing. Differenced models use 81 months (3 lost to differencing and lags); levels use 84.

## 3. Method
See METHODOLOGY.md (M1 log-log levels with month effects and trend; M2 differenced distributed lag with lagged dependent; HAC 3).

## 4. Results (`outputs/elasticities.csv`, `dynamic_response.csv`, `robustness.csv`)
- [A] Differenced specification M2c, 2019-2025: sum of price terms +0.66 (HAC SE 1.22, 95% CI [-1.73, 3.06], N = 81) petrol; +0.58 (SE 0.76, CI [-0.91, 2.06]) diesel. Contemporaneous beta0 +0.43 (SE 0.55) petrol, +0.23 (SE 0.34) diesel; phi = 0.11 / 0.10. Long-run multiplier +0.74 [-2.02, 3.51] / +0.64 [-1.04, 2.32]. No coefficient is distinguishable from zero.
- [A] Levels M1: +1.06 (SE 0.43, CI [0.22, 1.90]) petrol and +0.55 (SE 0.22, CI [0.13, 0.98]) diesel - a positive "elasticity" that is not a demand response: levels residuals have Durbin-Watson 0.84/0.85, Ljung-Box p < 0.001, petrol log consumption and log price both fail to reject a unit root (ADF p = 0.75 and 0.51).
- [A] Excluding Mar-Dec 2020 removes the positive sign: M2c sum of price terms -0.09 [-0.64, 0.46] petrol (N = 69), -0.00 [-0.46, 0.46] diesel; levels +0.21 / +0.15. Restricting to 2021-2025 gives -0.08 [-0.68, 0.52] petrol and -0.02 [-0.54, 0.49] diesel (N = 57). A 2020 dummy alone does not remove it (+0.59 / +0.57), because the pandemic also moves prices and quantities in the following months.
- [A] Other sensitivities: MIMIT instead of MASE price +0.46 / +0.45; HAC 12 widens the petrol interval to [-0.67, 1.99] and diesel to [-0.25, 1.41]. 2019-2021 alone is not usable (N = 33; beta0 petrol 5.06 with CI [0.31, 9.80]).
- Summary: the data support no negative short-run price response at monthly frequency for 2019-2025; the point estimates are positive (common cause) or about zero once 2020 is excluded, with intervals wide enough to include the ST016/ST050 values (-0.2 to -0.3) as well as zero or positive values. This is an uninformative-to-null result, not evidence of zero elasticity.

## 5. Economic meaning
Monthly Italian aggregate consumption of fuels moves with activity and the calendar; price movements in 2019-2025 are dominated by the pandemic crash, the 2021-22 energy shock and excise changes, which are not independent of demand. Aggregate data cannot separate the demand curve without an instrument or controls for activity.

## 6. Robustness and limits
Diagnostics (`diagnostics.csv`): M2c R2 0.33 (petrol), 0.44 (diesel); Ljung-Box p at 6 lags 0.022 / 0.029 (some residual autocorrelation), at 12 lags 0.11 / 0.14; max Cook's D 0.96 petrol (one influential month, likely 2020), 0.53 diesel; max VIF of price terms 1.5 / 1.8. ADF/KPSS: differences are stationary; levels of petrol consumption and both prices are not clearly so (diesel log consumption is stationary by ADF p < 0.001 but this ignores trend breaks). No activity/traffic/HICP controls. No ECM/ARDL because levels are not supported as cointegrated (levels residuals are autocorrelated). Prices are the national self-service average, consumption is national deliveries including freight (diesel).

## 7. Literature (`literature_benchmarks.csv`; values from the study records)
Benchmarks, not replications: ST016 (BVAR, Italy 2002-2020, impact elasticities -0.22 diesel to -0.31, diesel interval includes zero under the alternative ordering) - our 2019-2025 estimates have wider uncertainty and cannot confirm the sign; ST007 (household pseudo-panel 1997-2019, short-run oil-price elasticity -0.073 petrol, -0.143 diesel) - an interval that includes these small values is compatible; ST050 (France 2021-2023, IV -0.31 (0.08)) - identified micro estimate; our aggregate Italian estimates are not comparable in identification.

## 8. Links
`outputs/*.csv`, `figures/A04.2_fig01..04`, `scripts/run_a042.py`, `scripts/a042_lib.py`, `outputs/run_manifest.json`. 2026 extension: `extensions/2026/RESULTS.md`.
