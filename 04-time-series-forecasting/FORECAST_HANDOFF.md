# Phase 4 — Forecast handoff (P4-S04)

**COMPLETED — scientific review, exact archive publication and final Git-byte gate PASS.** No additional model fitting needed. The primary forecast remains the validation-selected S01 model for each fuel/frequency/horizon. S02/S03 are retrospective follow-ups on already inspected test data, not a new independent model-selection exercise.

## Primary archived-vintage forecast

Gross EUR/L, Italy. Monthly reference origin October 2026 (MASE); weekly reference origin 16 November 2026 (EU Oil Bulletin). Target month labels indicate the entire month, not a daily prediction. Figures rounded to three decimals here; exact source values in S03 `03-forecast-robustness/outputs/archived_vintage_options.csv` (model=s01_champion, method=validation_fixed80). Some target dates already elapsed on handoff date: this is **not a live forecast**.

| Fuel | Target | Horizon | Model | Forecast | Nominal 80% interval |
|---|---|---|---|---:|---|
| Petrol | Nov 2026 | 1 month | Naive | 2.019 | 1.932–2.106 |
| Petrol | Jan 2027 | 3 months | Naive | 2.019 | 1.864–2.174 |
| Petrol | Apr 2027 | 6 months | Seasonal naive | 1.764 | 1.596–1.932 |
| Diesel | Nov 2026 | 1 month | Naive | 2.247 | 2.158–2.335 |
| Diesel | Jan 2027 | 3 months | Naive | 2.247 | 2.088–2.405 |
| Diesel | Apr 2027 | 6 months | Naive | 2.247 | 2.083–2.411 |
| Petrol | 23 Nov 2026 | 1 week | Ridge Market | 1.954 | 1.936–1.973 |
| Petrol | 14 Dec 2026 | 4 weeks | ARIMA | 1.958 | 1.884–2.032 |
| Petrol | 8 Feb 2027 | 12 weeks | Boost Market | 1.934 | 1.777–2.091 |
| Diesel | 23 Nov 2026 | 1 week | Boost Market | 2.179 | 2.153–2.205 |
| Diesel | 14 Dec 2026 | 4 weeks | ETS | 2.198 | 2.108–2.289 |
| Diesel | 8 Feb 2027 | 12 weeks | Boost | 2.094 | 1.935–2.253 |

## Interpretation and reporting

- Short weekly horizon: ML improves versus last price on the retrospective test. Long horizons: naive often wins, no universal superiority. Keep naive benchmark and equal blend in exported options. Do not label all champions best on test.
- S01 champion nominal 80% interval actual pooled coverage 74.49%; expanding 90% sensitivity 81.38% coverage, also below nominal. Long-horizon uncertainty especially high. Use exact interval alternatives in the archive; no calibrated probability guarantee.
- S02 SARIMAX/stock models do not improve validation against naive. Dynamic ARX provides economically interpretable conditional scenarios but no validation gain. Report separately from forecasts. Tax arithmetic is mechanical at fixed net/VAT, not identified pass-through.
- No authenticated historical release-time/vintage dataset, actual future regressor input, or prospective validation. Do not market these as live forecasts or claim causal effects. 2025–26 previously explored, follow-up choices informed by that exploration.
- Full artifacts: 3 archives, 124 files, 4 manifests, 117 manifest-listed artifacts, 28 PNG/SVG/chart CSV triples. 5,622 S01 + 1,540 S02 + 308 new S03 ARX prediction rows (S02 includes reused S01 comparators; S03 blend options reuse prior predictions; not independent forecast count). 648 metric rows reconciled (384+120+144). No new SQL access.

## Final gate and integration

Import reviewed S03 using `scripts/archive_forecast_s03.py --archive <S03 ZIP>`; commit and push Phase 4 paths only; fetch and run `scripts/verify_forecast_handoff.py --downloads <Downloads> --ref FETCH_HEAD`. Expected P4_FORECAST_HANDOFF_PASS, 124 files. Final owner gate completed successfully; see closure receipt below. Preserve S01/S02/S03 raw bytes and individual manifests. Phase 4 branch was created before final market S06 artifact publication, so it is not itself a consolidated Phase 3 branch. Later integration must merge both Phase 3 branches, review colleague, reconcile global documents, complete A07, and integrate Phase 4; do not overwrite Phase 3 final evidence. No main merge in this step.

## Closure receipt — 2026-12-12

P4_FORECAST_HANDOFF_PASS at e1de939d6dc11c1e214484bc1843af003b807d04; owner exit code 0; remote branch head independently confirmed. All 124 archive files verified against fetched Git tree, including 4 manifests, 117 manifest artifacts and 28 figure triples. No SQL access or model refits.

[Machine-readable receipt](evidence/forecast_handoff_receipt.json). Scoped Phase 4 delivery complete. Limitations and joint integration requirements above unchanged.
