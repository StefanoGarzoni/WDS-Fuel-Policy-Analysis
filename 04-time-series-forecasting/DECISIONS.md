# Phase 4 decisions

| ID | Choice | Reason |
|---|---|---|
| P4-D01 | Separate forecasting branch, gross prices, weekly/monthly target | Distinct from Phase 3 net-price explanatory models. |
| P4-D02 | Fixed baseline and ML model families, expanding validation, 2025–26 test | No future feature/target leakage; retrospective vintage limitation. |
| P4-D03 | Four-week weekly origin cadence; monthly all origins | Efficient first benchmark without model-family tuning. |
| P4-D04 | Empirical validation residual intervals, measure test coverage | No guaranteed distribution-free coverage with dependent series. |
| P4-D05 | Defer full exogenous SARIMAX until timing and scenario assumptions verified | Avoid using actual future regressors as if known. |
| P4-D06 | Retain S01 validation choices and report weak long-horizon test and interval coverage | No retrospective champion replacement or suppressing nonconvergent fits. |
| P4-D07 | Model industrial prices separately, use lagged Brent and emergency stocks, reconstruct gross with fixed origin fiscal components | Test incremental predictive content and separate assumed policy paths from actual forecasts. |
| P4-D08 | Compare fixed and volatility-scaled nominal intervals calibrated on validation only | Investigate long-horizon undercoverage without choosing interval method on test. |
| P4-D09 | Freeze unknown exogenous levels in backtests; scenario multipliers explicitly hypothetical | No actual future regressors or claims of verified historical release timing. |
| P4-D10 | Accept S02 scoped results; retain S01 choices, no test-based reselection | SARIMAX lacks validation gains; stock and adaptive intervals do not reliably improve forecasts. |
| P4-D11 | Treat lag-only oil scenarios as diagnostic, not endorsed economic response | Negative lagged oil coefficients warrant conditional contemporaneous/lagged dynamic sensitivity rather than imposed signs. |
| P4-D12 | Fixed equal champion/naive blend and settled-residual interval sensitivity, no retrospective champion replacement | Examine robustness under regime change without tuning weights on test. |
| P4-D13 | Dynamic log-change ARX includes contemporaneous and lagged oil, using assumed future path only | Address lag-only scenario sign issue without sign constraints; stock omitted after weak validation. |
| P4-D14 | Retain original validation-selected S01 primary forecasts and fixed nominal80 intervals; publish naive/blend and expanding intervals separately | Avoid test-based re-selection; empirical coverage below nominal. |
| P4-D15 | Keep dynamic ARX as conditional scenario sensitivity, not primary forecast | Plausible unconstrained sign but no validation gain against naive. |
| P4-D16 | Freeze Phase 4 scientific execution after reviewed S03, S04 exact artifact handoff only | No additional algorithms without justified new data; joint merge and final report separate. |
| P4-D17 | Accept final P4-S04 owner gate and freeze Phase 4 scoped delivery | All 124 evidence files verified against fetched remote commit e1de939; no additional fits needed. Joint integration remains open. |
| P4-D18 | Preserve certified Phase 4 and add explanatory scientific overview | Separate Phase 4.5 foundation model research; do not overwrite original selections or evidence. |
