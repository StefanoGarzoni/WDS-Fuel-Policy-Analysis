# A06.4 — Results

**REVIEWED — 2026-12-11.** P3-S04 ZIP SHA-256 `8af2584f206e2d5b3d0d657aafa381a647df657c3a7563b1d3667eded3086fdf`.

- [A] Oil USD largest mean absolute grouped Shapley contribution in 9/10 series; removal increases holdout MAE in all ten. Prior-event group zero in both Italian monthly selected models.
- Monthly IT absolute mean contributions (100× log units), petrol oil 3.6438, FX .6885, price lag 1.0962; diesel 3.1929/.8890/1.8343; events zero. Oil ablation MAE increase .7076/1.2770 (monthly petrol/diesel), .2697/.3920 (weekly). 32 groups, 2,528 local attributions, 32 refits and 160 circular shifts. Local additivity independently recomputed from CSV, max residual <1e-15, group mean absolute values reconcile. Some other ablations improve MAE; preserve signed differences, no re-selection on test. Interventional finite-background grouped attribution, not causal/conditional SHAP; cross-group dependencies broken. No conclusion that policy events are economically irrelevant. ST038/ST040 extension.

[QA](outputs/qa.json) · [Manifest](outputs/run_manifest.json) · [Outputs](outputs/) · [Figures](figures/). Exact artifact publication pending checked import.
