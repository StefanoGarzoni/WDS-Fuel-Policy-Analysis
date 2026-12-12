# P45-S01/S02 — Reviewed results, 2026-12-12

All six requested archives received, CRC and SHA-256 verified against terminal log; 45 files including six manifests and 39 declared artifacts. Checkpoint inventory, revision and pip-freeze match between prepare and benchmark per model. Three CPU local environments (Python 3.11.9, torch 2.8.0+cpu, eight intraop threads), repeatable smoke forecasts (max difference zero), 238 inference contexts/model, zero failed calls. Weights remain in local cache; their hashes are verified by the local runner and matched across receipts, not independently rehashed from uploaded weights. 676 predictions/model: 417 validation, 247 test, 12 archived-origin. 664 observed target/horizon rows are not independent time observations. All keys identical across three models, all comparator rows independently reconciled against original P4-S01 CSVs, all actual values aligned. No nonfinite or crossing returned quantiles (2.5 uses native crossing correction). Independently recomputed 192 metric rows and 1,536 comparator rows, max absolute error 3.02e-14 in reported units.

## Test MAE, cent/L (common original dates)

| Series/horizon | Naive | P4 champion | TimesFM2.5 | TimesFM3.0 | Chronos2 |
|---|---:|---:|---:|---:|---:|
| Petrol week1 |1.947|1.478|1.353|1.294|1.430|
| Petrol week4 |4.438|3.896|3.941|4.313|3.532|
| Petrol week12 |8.102|10.762|9.720|10.101|9.361|
| Diesel week1 |2.134|2.033|1.899|2.101|2.099|
| Diesel week4 |6.276|6.089|6.754|6.952|6.860|
| Diesel week12 |12.558|14.823|14.712|14.945|13.955|
| Petrol month1 |4.818|4.818|5.402|5.362|5.734|
| Petrol month3 |8.484|8.484|9.576|10.112|10.031|
| Petrol month6 |13.795|15.223|13.622|13.915|14.023|
| Diesel month1 |5.453|5.453|5.389|5.731|5.593|
| Diesel month3 |12.272|12.272|13.659|14.486|13.628|
| Diesel month6 |18.825|18.825|21.160|20.891|20.426|

TimesFM2.5 beats the frozen P4 champion in 6/12, naive in 5/12. TimesFM3 beats champion 3/12, naive 3/12; Chronos2 5/12, 3/12. Among foundation models only, test MAE minima count 5/2/5 respectively. No overall winner selected from test; naive still better than all three at weekly 12-step horizons. Short weekly predictions can improve without local task training; model size/version alone does not determine accuracy. All comparisons against the original eligible P4 models retained; no retrospective replacement of P4 selection.

## Native uncertainty and resources

| Model | Native q10–q90 test coverage | Mean width EUR/L | Inference seconds (238 contexts) | Median seconds/call | Max sampled process RSS GB (decimal) | Snapshot GB (decimal) |
|---|---:|---:|---:|---:|---:|---:|
| TimesFM2.5 |193/247 (78.14%)|.20893|40.782|.1683|1.191|.925|
| TimesFM3.0 |180/247 (72.87%)|.20365|33.702|.1400|1.579|1.323|
| Chronos2 |180/247 (72.87%)|.17749|9.178|.0382|.829|.478|

P4 champion fixed nominal80 empirical coverage 184/247 (74.49%), width .21347 EUR/L. Native intervals not guaranteed; pooled coverage descriptive across overlapping horizons; Chronos2 narrower and undercovers. Process RSS sampled after inference, not absolute transient peak or entire system RAM. Inference time excludes loading and file processing; no GPU. Exact quantile pinball loss and year/post-release subsets in metrics.csv. Common post-2026-08-31 origin cohort only 12 observed keys/model; too small for strong conclusions about contamination. Public release does not establish training cutoff; frozen historical vintage, retrospective test already inspected. No new causal/operational or guaranteed generalization claims.

## Next step

S03 native joint and covariate ablation remains pending; do not conclude the full foundation experiment from univariate results. All three models merit retained comparison. Use identical dates within each nested context, past-only inputs, no reinstallation/redownload of successful snapshots. Exact six-archive publication pending checked import; code and review published now.
