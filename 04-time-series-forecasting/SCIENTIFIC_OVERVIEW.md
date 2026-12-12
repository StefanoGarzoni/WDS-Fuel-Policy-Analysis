# Phase 4 — What, how, why and what we learned

**Completed 2026-12-12.** Research question: can Italian petrol and diesel pump prices be forecast out of sample, and do market variables or more complex models improve on persistence? This phase studies prediction, not causal identification.

## Connection to Phase 3

| Dimension | Phase 3: statistical and AI analysis | Phase 4: time-series forecasting |
|---|---|---|
| Question | What patterns and associations explain past prices, demand, mobility and policy? | What could be predicted using earlier observations? |
| Outcome | Descriptive/statistical estimates, event benchmarks, ML explanatory comparisons | Future gross retail EUR/L at fixed horizons |
| Time | Historical reconstruction, associations and exploratory sensitivities | Expanding chronological training; no future targets/regressors supplied |
| Evidence | Coefficients, uncertainty, feature contributions, regime structure | Out-of-sample MAE/RMSE/bias, forecast intervals, benchmark comparisons |
| Interpretation | Association is not necessarily a causal effect | Predictive accuracy is not a causal explanation |

Phase 3 found a stock-price association and limited stable cross-domain predictive links. Phase 4 explicitly tested whether lagged market/supply data add predictive information; a statistically significant covariate need not improve a forecast. The EV/demand features were not automatically included, because their publication timing and incremental predictive value were not established.

## What we did and why

| Stage | Method | Scientific purpose |
|---|---|---|
| S01 | Naive and seasonal naive, ETS, ARIMA/SARIMA, direct Ridge and gradient boosting with/without lagged Brent/FX | Establish a fair benchmark rather than assume complexity wins |
| S02 | Net-price ARIMA and SARIMAX with lagged Brent and emergency stocks; reconstruct gross using origin excise and 22% VAT | Separate market dynamics from fiscal arithmetic; test supply information |
| S03 | Fixed 50/50 forecast combination, year stress test, fixed/settled-residual intervals, dynamic ARX with contemporaneous and lagged assumed Brent changes | Investigate robustness and conditional scenarios without replacing the original champion on the observed test |
| S04 | Exact evidence import and fetched Git-byte verification | Preserve reproducibility, results and failure logs |

Targets: national Italian gross retail EUR/L. Separate monthly MASE and weekly EU Oil Bulletin source series (not interchangeable averages). Context from 2015 where available, expanding validation 2022–24 and test origins 2025–26. Monthly horizons 1/3/6; weekly 1/4/12. Weekly origins every four weeks. Observed evaluation targets only; past missing prices forward-filled causally for model context. Original selection on common validation MAE, with explicit fit failure and coverage rules. More details in [research design](RESEARCH_DESIGN.md).

## What we can deduce

- Weekly one-step selected models improve MAE vs naive: petrol 24.1%, diesel 4.8%. Four-week gains are smaller; both 12-week champions lose to naive on the test. Five of six monthly S01 choices are naive, one seasonal naive. A complex model is not intrinsically better.
- S02: naive selected in all six monthly configurations; stock covariates do not consistently help. This is a useful negative finding, not evidence that stocks have no economic role.
- S03: equal blend helps diesel one-week retrospectively (2.03 to 1.79 cent/L), but is not a new selected champion. Fixed nominal80 interval pooled coverage 74.49%; expanding nominal90 coverage 81.38%. Neither is a calibrated guarantee.
- Dynamic ARX is useful for conditional oil/fiscal sensitivity: hypothetical +20% Brent yields +12.15/+15.63 cent/L at six months; a simultaneous hypothetical excise cut of 10 cent/L gives −.05/+3.43. These are model scenarios, not identified causal effects or predictions of policy. The earlier lag-only SARIMAX oil sign is retained as a diagnostic, not endorsed structural response.
- Twelve primary archived-origin forecasts and alternative intervals are in [handoff](FORECAST_HANDOFF.md). All 124 artifacts verified; 28 figure triples; 648 metric rows independently reconciled.

## Limits and next research question

Frozen revised source vintages, reference-period rather than verified publication-time availability, already explored test period, four nonconvergent ARIMA fits, poor long-horizon coverage and no live operational forecasting claim. No implication of causal pass-through or superior future accuracy.

Phase 4.5 asks whether pretrained time-series foundation models can beat these frozen baselines without local task training, and whether multivariate context improves predictions. The Phase 4 evidence and model selection remain immutable. See [Phase 4.5](../04.5-foundation-model-forecasting/README.md) once the extension is integrated.
