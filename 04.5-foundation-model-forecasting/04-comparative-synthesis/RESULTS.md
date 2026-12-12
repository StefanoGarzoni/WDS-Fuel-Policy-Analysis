# P45-S04 — Comparative synthesis and conclusions

COMPLETED — scientific review, synthesis/export and committed-byte gate PASS. [S02](../02-univariate-zero-shot/RESULTS.md), [S03](../03-multivariate-ablation/RESULTS.md), [Phase 4 overview](../../04-time-series-forecasting/SCIENTIFIC_OVERVIEW.md).

Phase4 task-fitted statistical/ML models vs pretrained neural zero-shot transfer; S03 native multivariate vs external XReg. All use identical observed target keys for the primary S01 comparison. S02 longer history vs matched S03 window; no test-based champion replacement.

| Task | Validation-selected foundation | Test MAE | Frozen P4 test MAE |
|---|---|---:|---:|
| Petrol week1 | TimesFM3 market |1.228|1.478|
| Petrol week4 | TimesFM3 matched univariate |4.709|3.896|
| Petrol week12 | TimesFM3 matched univariate |11.120|10.762|
| Diesel week1 | TimesFM2.5 S02 |1.899|2.033|
| Diesel week4 | Chronos2 market |6.095|6.089|
| Diesel week12 | TimesFM3 S02 |14.945|14.823|
| Petrol month1 | Chronos2 S02 |5.734|4.818|
| Petrol month3 | TimesFM2.5 XReg joint |9.188|8.484|
| Petrol month6 | TimesFM2.5 XReg joint |13.177|15.223|
| Diesel month1 | Chronos2 S02 |5.593|5.453|
| Diesel month3 | TimesFM2.5 S02 |13.659|12.272|
| Diesel month6 | TimesFM2.5 XReg without demand |19.764|18.825|

Cent/L, exact common S01 dates. Validation-only selection across fixed candidates is a retrospective sensitivity, not new independent prospective validation. Wins 3/12 vs P4 champion, 4/12 vs naive. Individual best test configurations are descriptive, not selected. No general superiority of foundation models. Short-horizon gains and useful conditional/context sensitivity; longer history matters. Stocks show promising predictive contribution in full multivariate on test, not consistent across all validation/model comparisons. Demand and EV features do not reliably improve price prediction. Native probabilistic uncertainty often undercovers, XReg intervals severely undercovered. Chronos2 is fastest locally and has smallest checkpoint; TimesFM3 not uniformly better than 2.5. No weight fine-tuning, no new data or future covariate actuals, reference-period assumptions not authenticated publication dates. Potential pretraining overlap unresolved. Keep Phase4 reference and foundation alternatives separate. Scope academic only, respect TimesFM3 license. No new algorithms justified without new untouched data.

S04 generates exact common-date metrics (including year and post-release cohorts), pairwise comparisons against every eligible S01 comparator plus Phase4 S02 SARIMAX/ARIMA and S03 blend/ARX on their matched intersections, same-variant comparisons across foundation models, ablations, validation-only choices and archived forecast alternatives, resource costs and seven PNG/SVG/chart CSV triples. No model loads or SQL access. Verify all nine accepted archive bytes (78 files) plus synthesis manifest against fetched Git tree; final owner gate completed.

P45_FINAL_HANDOFF_PASS at `5a95c4aabd5d0beda6a5d98e2903dce256a7991b` (2026-12-12), owner exit code 0. Remote branch head and synthesis summary independently confirmed. All 110 files verified against fetched Git tree by owner gate: 78 exact source archive files (9 archives, 69 manifest-listed artifacts), 32 synthesis files (31 manifest-listed artifacts), seven PNG/SVG/chart CSV triples. No model loads or SQL. Scientific scope and limitations unchanged.
