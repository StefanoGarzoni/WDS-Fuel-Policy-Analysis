# Phase 04 — Time-Series Forecasting

**Objective:** forecast national Italian petrol and diesel pump prices, with an empirically tested advantage over naïve methods.

### Tasks
1. Primary horizon: weekly 1–4 weeks; secondary: monthly 1–3 months. Retain 2005+/1996+ histories where compatible.
2. Establish last-value and seasonal-naïve baselines, then SARIMA/SARIMAX, regularized lag regression and gradient-boosted approaches; consider deep temporal models only if warranted.
3. Backtest with rolling/expanding origin and fixed prediction horizons. Calculate MAE and RMSE (EUR/litre) for petrol and diesel separately, with intervals if supported.
4. Evaluate feature blocks: past prices only → market variables → verified fiscal changes → EV/demand/news features.
5. Enforce **as-of** availability: actual price releases, EV registrations and policies cannot appear before the publication date. Future Brent values cannot be used as known explanatory inputs to an unconditional forecast.
6. Differentiate forecasts from conditional policy or oil-price scenarios.

### Deliverables
Forecast dataset snapshots, evaluation scripts, baseline comparison, plots, interval/error analysis, documented release-lag and scenario assumptions.

### Completion criteria
Strict chronological evaluation, reproducible results and explicit identification of whether extra features improve the baselines.
