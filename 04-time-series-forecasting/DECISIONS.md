# Phase 4 decisions

| ID | Choice | Reason |
|---|---|---|
| P4-D01 | Separate forecasting branch, gross prices, weekly/monthly target | Distinct from Phase 3 net-price explanatory models. |
| P4-D02 | Fixed baseline and ML model families, expanding validation, 2025–26 test | No future feature/target leakage; retrospective vintage limitation. |
| P4-D03 | Four-week weekly origin cadence; monthly all origins | Efficient first benchmark without model-family tuning. |
| P4-D04 | Empirical validation residual intervals, measure test coverage | No guaranteed distribution-free coverage with dependent series. |
| P4-D05 | Defer full exogenous SARIMAX until timing and scenario assumptions verified | Avoid using actual future regressors as if known. |
| P4-D06 | Retain S01 validation choices and report weak long-horizon test and interval coverage | No retrospective champion replacement or suppressing nonconvergent fits. |
