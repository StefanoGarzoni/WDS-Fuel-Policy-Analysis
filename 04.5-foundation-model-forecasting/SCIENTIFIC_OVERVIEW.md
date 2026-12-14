# Why Phase 4.5?

Phase 3 discovered associations, policy-event benchmarks and cross-domain patterns. Phase 4 trained statistical/ML forecasting models on task-specific histories and established chronological baselines. Phase 4.5 asks whether pretrained neural forecasting transfers useful knowledge to this task without task-specific neural weight training.

| Dimension | Phase 4 | Phase 4.5 |
|---|---|---|
| Learning | Task-specific fitting at each origin | Frozen pretrained weights; zero-shot context at each origin |
| Architecture | ETS, ARIMA/SARIMAX, ARX, Ridge, boosting | Patch-based neural foundation models, native probabilistic outputs |
| Multivariate | Engineered lag features, regression and conditional paths | Native joint target/covariate context for TimesFM 3 and Chronos-2; separate XReg for TimesFM 2.5 |
| Uncertainty | Empirical residual intervals | Native quantiles plus matched empirical interval comparison |
| Evaluation | Frozen validation/test, MAE/RMSE/bias | Same exact target dates, error measures, calibration and resource costs |

Phase 4 found short-horizon gains, weak long-horizon improvements, and no consistent stock-covariate value. Hypotheses: pretrained models may capture temporal structure from broader pretraining; native joint context may exploit cross-fuel relationships; more covariates may help or hurt. None of these is an assumed result. Report negative findings and avoid ranking by published generic benchmarks alone. Results are retrospective and cannot rule out pretraining overlap. A comparison is not causal inference or a live deployment certification.
