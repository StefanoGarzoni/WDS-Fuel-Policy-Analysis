# Phase 04 — Time-Series Forecasting

Predict Italian petrol and diesel prices using explicitly defined forecast horizons and chronological evaluation.

## What belongs in this branch

| Workstream / artifact | What it contains |
| --- | --- |
| **Forecast datasets** | Weekly and monthly series with known-at-prediction-time covariates. |
| **Baselines** | Last-value and seasonal-naïve forecasts. |
| **Models** | ARIMA/SARIMAX, lagged regression, boosting and temporal neural approaches where justified. |
| **Backtesting** | Rolling/expanding windows, MAE/RMSE, horizon-specific errors and intervals. |
| **Scenario analysis** | Conditional oil-price or fiscal assumptions kept separate from unconditional forecasts. |

## Workflow

`Forecast datasets` → `Baselines` → `Models` → `Backtesting` → `Scenario analysis`.

## Connection to the rest of the repository

Inputs: time-aligned validated price and market series plus supported policy/EV features. Outputs: backtest tables, reproducible models, forecast plots and model comparisons in EUR/L.

See [project navigation](../README.md) for the full six-phase hierarchy.

## P4-S01 — Implemented retrospective forecasting benchmark

Separate `phase4/forecasting` branch from reviewed S06 checkpoint; no Phase 3 merge required. [Design](RESEARCH_DESIGN.md) · [Results](RESULTS.md) · [Decisions](DECISIONS.md). Run `scripts/run_forecast_benchmark.py --s01 <accepted S01 ZIP> --out <new external directory>`. Runtime pending. No new SQL or dependency installation.
