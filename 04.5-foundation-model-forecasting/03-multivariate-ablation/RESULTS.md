# P45-S03 — REVIEWED, 2026-12-12

All three accepted archives (11 files each, 30 manifest artifacts total) match terminal SHA-256, CRC and internal manifests. 11,718 predictions (11,502 observed, 216 archived-origin), 2,115 grouped jobs, zero failures, no returned quantile crossings. All variants match S02 keys and actuals; identical context panels across models; 363 model/frequency/origin window checks complete. All 1,128 metric rows independently reconstructed (max absolute difference 8.88e-14). Matched comparison rows independently rebuilt from S02 and S03 predictions and original S01 champion comparators. No direct independent rehash of model weights; local runner checked them against setup receipts. Exact S03 publication and committed-byte gate PASS at 5a95c4a.

## Matched-window comparison

| Model | Monthly control MAE | Full MAE | Full gain % | Longer S02 history MAE | Full nominal80 coverage |
|---|---:|---:|---:|---:|---:|
| TimesFM2.5 XReg |12.8054|10.3323|19.31|10.9839|37/111 (33.33%)|
| TimesFM3 |11.8861|11.5308|2.99|11.2747|75/111 (67.57%)|
| Chronos2 |11.9727|11.0853|7.41|11.1078|76/111 (68.47%)|

MAE cent/L, pooled descriptively across six monthly tasks (111 test rows per configuration). All three full variants improve on shortened univariate context on average; TimesFM3 full loses to longer S02 history. XReg full test mean interval width .0758 EUR/L, compared with control .1942; substantial undercoverage means gains in point accuracy do not imply reliable uncertainty. XReg future covariates persisted, distinct from native past-only attention.

## Ablation

Mean of six task-specific full minus removed MAE, cent/L; positive = removal improves accuracy.

| Group | TimesFM2.5 val / test | TimesFM3 val / test | Chronos2 val / test |
|---|---:|---:|---:|
| Market |+.003 / −.194|−.017 / +.183|+.006 / +.076|
| Fiscal |−.131 / −.148|+.032 / +.122|+.399 / −.388|
| Supply |+.029 / −.306|−.034 / −.131|−.162 / −.228|
| Demand |+.094 / +.092|+.372 / +.114|+.086 / +.118|
| Mobility |−.063 / +.254|−.231 / +.027|−.029 / +.223|

Stocks improve all three full variants on average in test, two of three in validation. Contrast with weak SARIMAX incremental stock result in Phase4; not evidence of causal effect or stable universal improvement. Removing demand improves mean in both splits for all three; mobility direction reverses between splits. Do not equate ablation with causal variable importance. Weekly market variant does not uniformly improve control: mean task gains .909/−.411/−.126 for 2.5/3/Chronos. No wholesale promotion of full multivariate.

## Resource costs

705 grouped calls/model (two separate XReg fits per non-control job for 2.5; native models joint). Total inference seconds 261.687 (2.5), 128.487 (3.0), 35.274 (Chronos2), sampled process RSS 1.476/1.600/.850 GB decimal. Wall times 273.212/138.814/48.952 s. Chronos2 most efficient on this CPU. XReg extra dependencies installed under original lock; no original package drift reported. Different computations per grouped job, not a pure neural throughput comparison.

## Retrospective validation-only sensitivity

Considering S02 long history and all fixed S03 variants, select minimum validation MAE per task, without test tuning. Test gains against frozen P4 champion 3/12, against naive 4/12. Not a new independent holdout: S01/S02 test previously examined, S03 design fixed before S03 run. Original P4 selections unchanged. Full selection in S04; retain all variants and do not claim a new certified champion. Common post-all-release observed cohort only 12 keys/model per full-history univariate, insufficient for robust pretraining independence claims.
