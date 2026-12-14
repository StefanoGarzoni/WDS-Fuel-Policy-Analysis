# P45-S03 — Multivariate and covariate ablation

**IMPLEMENTED; full local run pending.** Retrospective sensitivity after inspected S02 test; no fresh independent holdout. Same 676 evaluation keys/model (664 observed +12 archived origin) as S02, exact certified P4 and P3-S06 inputs. Fixed common window 30 monthly or 156 weekly points, so all nested groups and all three models use identical target history lengths. S02 longer-history univariate is separately retained, and S03 matched univariate isolates window shortening. Causal forward-filled target history is identical to P4. No future target or actual future covariate enters input; verify source identity and mutation of rows after each origin.

## Variants

Weekly: matched univariate, joint, market. Monthly: matched univariate, joint, market, full, full without each of market/fiscal/supply/demand/mobility. All variants have both petrol and diesel evaluations. Native joint targets for TimesFM 3.0 and Chronos-2, with past-only covariates. For TimesFM 2.5, "joint" is a separate external XReg regression per fuel using the other fuel as a covariate, not native joint attention. Market/full/drop-group variants add external XReg inputs. XReg uses ridge 1, normalized past-only covariates and explicitly persisted last available values for every unknown future step; adjusted quantiles are not calibrated for regressor-path uncertainty. No weight update. S02 model configuration preserved for matched univariate. Optional XReg JAX/scipy/sklearn deps installed under original dependency constraints, verify every original version preserved, record additions. No model re-download.

## Covariate groups and timing assumptions

| Group | Weekly | Monthly | Reference-period lag |
|---|---|---|---|
| Market | Brent EUR, EUR per USD (S01 previous completed week) | Brent EUR, EUR per USD | prior completed week / prior month |
| Fiscal | — | petrol and diesel excise | 1 month |
| Supply | — | emergency stocks, original Eurostat vintage | 3 months |
| Demand | — | petrol and diesel tonnes | 2 months |
| Mobility | — | BEV/PHEV shares, total registrations | 2 months |

S06 2019–Oct 2026 integrated values; stock original Jan2018–Aug2026; 2026 demand preliminary. Lags are assumed conservative reference-month availability, NOT verified publication-time availability. Stock lag uses complete calendar including later absent raw months, no future stock value. Native models get no future exogenous inputs. XReg sees only explicit persistence scenarios, not actual future values. Native vs XReg are distinct methods, not an identical experiment in architecture. Fixed windows chosen as a practical control and to avoid repeated JAX shape compilation; compare with full-history S02 rather than assume optimal window length.

## Outputs and interpretation

Per model: source context panels, smoke, exact receipt/lock, predictions, failures, metrics by split/year/post-release, matched gain relative to S02 longer history, matched control, joint, full and P4 champion. Negative/positive full-vs-without group gains interpreted only as predictive ablation, not causal contribution. Native intervals vs XReg-adjusted intervals clearly labeled. All expected variants and keys required for RUN_PASS; partial evidence retained. Final S04 will reconcile all models and produce plots, paired comparisons with all eligible P4 models, interval/cost analysis, scientific synthesis and exact committed-byte gate. No test-based replacement of P4 primary forecast.

## Source preflight (2026-12-12)

Independent local Python check against exact accepted P4-S01 and P3-S06 evidence plus S02 evaluation keys: all 57 monthly and 64 weekly origin windows complete and finite, MASE price identity and weekly market equality PASS. Monthly 313 keys × 9 configurations = 2,817 predictions; weekly 363 keys × 3 = 1,089; 3,906 predictions and 705 grouped jobs/model (11,718 predictions across three). Archived-origin keys included; these are not independent observations. This data-only preflight did not load foundation weights or validate the multivariate inference API. Full local run pending.
