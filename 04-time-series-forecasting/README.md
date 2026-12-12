# Phase 04 — Time-Series Forecasting

Predict Italian petrol and diesel prices using explicitly defined forecast horizons and chronological evaluation.

## Scientific reading guide

Start with [what, how, why and conclusions](SCIENTIFIC_OVERVIEW.md), then [research design](RESEARCH_DESIGN.md), [results](RESULTS.md), [handoff](FORECAST_HANDOFF.md) and [decisions](DECISIONS.md). Phase 4 remains closed. The separate Phase 4.5 extension compares pretrained foundation models on the same frozen evaluation protocol.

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

Separate `phase4/forecasting` branch from reviewed S06 checkpoint; no Phase 3 merge required. [Design](RESEARCH_DESIGN.md) · [Results](RESULTS.md) · [Decisions](DECISIONS.md). Run `scripts/run_forecast_benchmark.py --s01 <accepted S01 ZIP> --out <new external directory>`. Runtime/review PASS in R2. No new SQL or dependency installation.

## Existing Phase 3 sparse clone

If `run_forecast_benchmark.py` is absent locally after checking out the forecast commit, first inspect `git config --bool core.sparseCheckout`. For a cone-mode sparse checkout use `git sparse-checkout add 04-time-series-forecasting` (retain existing Phase 3 paths). For a non-cone checkout append `/04-time-series-forecasting/` through `git sparse-checkout add --stdin`. Then `git sparse-checkout reapply`; verify runner path and Git blob hash before execution. Do not disable sparse checkout and materialize the full raw-data repository. If sparse checkout is disabled, restore only the runner from HEAD after checking a clean tree. Incident 2026-12-12: owner log confirms S06 import/push PASS and forecast checkout ff117c5, then local file missing before Python started; remote runner blob edd010bffb25c604949bbeed8ac7986e826ad41b verified. Local sparse checkout confirmed true and recovery PASS in R2. No forecast results produced in that attempt.

P4-S01 R2 reviewed: 5,622 observed predictions, 36 verified files, 384 metric rows independently reconciled; publication with `scripts/archive_forecast_s01.py --archive <S01 R2 ZIP>`. See RESULTS.md for measured findings and limits.

P4-S02 implemented: `scripts/run_conditional_sarimax.py --p4-s01 <R2 ZIP> --p3-s06 <accepted S06 ZIP> --out <new external directory>`. See [methodology](02-conditional-sarimax/METHODOLOGY.md). No SQL or new dependencies. Publish S01 artifacts first.

P4-S02 review complete; publish exact archive via `scripts/archive_forecast_s02.py --archive <S02 ZIP>`. Negative lag-only oil scenario response is retained as diagnostic, not endorsed economic interpretation. S01 artifacts published at 4429d77.

P4-S03: `scripts/run_forecast_robustness.py --p4-s01 <S01 ZIP> --p4-s02 <S02 ZIP> --out <new external directory>`. Existing environment, no SQL. Publish reviewed S02 artifacts first. Two blocks, no original model selection changes.

P4-S03 reviewed. S02 artifacts published at f7d051a. [Final handoff](FORECAST_HANDOFF.md) consolidates original primary predictions, alternatives, scenarios and limitations. P4-S04 is exact archive import and committed-byte verification only; no further model runs. Scientific execution and final publication gate complete.

**Phase 4 COMPLETED (2026-12-12).** P4_FORECAST_HANDOFF_PASS at e1de939d6dc11c1e214484bc1843af003b807d04; owner exit code 0; remote branch head independently confirmed. All 124 archive files verified against fetched Git tree, including 4 manifests, 117 manifest artifacts and 28 figure triples. No SQL access or model refits. See [handoff](FORECAST_HANDOFF.md). Main integration remains separate.
