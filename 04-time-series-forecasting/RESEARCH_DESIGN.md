# Phase 4 forecast design

Targets: Italian **gross retail EUR/L** petrol/diesel, MASE monthly and Oil Bulletin weekly, separate sources. Use 2015+ historical data; core research remains 2019–2025. Source cutoffs Oct 2026 monthly, 16 Nov 2026 weekly. Horizons monthly 1/3/6, weekly 1/4/12. Forecast origins are observed reference periods, not verified historical public-release timestamps; frozen revised source data make this retrospective, not a fully point-in-time backtest.

## P4-S01

- Baselines last observed value and seasonal naive (12 months/52 weeks).
- ETS damped additive trend, monthly additive season; ARIMA(1,1,0)(1,0,0,12) monthly, ARIMA(1,1,1) weekly. Fixed parsimonious configurations; convergence failures logged, never silently replaced.
- Direct multi-horizon Ridge and shallow gradient boosting on observed historical price lags, differences and target calendar season; pair each with market-lag features (Brent EUR and FX changes). Target change from origin, training labels must be dated on/before origin. Prior completed oil week or prior reference month; no future exogenous inputs. ML pairs use identical training rows. No use of colleague EV/supply/policy features until release timing is reviewed. Future-mutation self-test.
- Forward-fill price history only causally for training inputs; never impute evaluation targets; skip unobserved origins. Expanding fits; monthly origins every month, weekly every four weeks from 2022. Validation targets/origins 2022–24; test origins 2025–available 2026; crossing validation targets excluded. Choose model for each series/horizon by validation MAE only, ≥85% naive coverage candidates and ≥65% shared dates. Common test dates and all available scores both reported. Test period already explored in Phase 3; no prospective claim.
- Report MAE/RMSE/bias in cent/L; nominal 80% symmetric empirical residual intervals calibrated on validation (not guaranteed coverage; model selection and temporal dependence); test empirical coverage. Final refit at latest archived origin, forecast dates relative to that origin, not live as-of today.

## Follow-up

P4-S02: release-lag audit for additional exogenous variables, SARIMAX conditional scenarios (future oil/tax assumptions explicit), finer rolling origins or robust intervals if justified by baseline. No model selection based on final test; distinguish conditional scenarios and future projections. Preserve P4-S01 evidence.

## P4-S02 implemented follow-up

[Conditional SARIMAX methodology](02-conditional-sarimax/METHODOLOGY.md): monthly net-price model, assumed lagged oil/stock availability, fiscal accounting, fixed and volatility-scaled empirical intervals and conditional scenario paths. S01 selection and evidence frozen. No prospective validation claim.

## P4-S03 retrospective robustness

[Frozen combination and settled-residual intervals](03-forecast-robustness/METHODOLOGY.md) and [dynamic oil scenarios](04-dynamic-scenarios/METHODOLOGY.md). Preserve original champion; no independent prospective validation claim. Final artifact delivery after review.
