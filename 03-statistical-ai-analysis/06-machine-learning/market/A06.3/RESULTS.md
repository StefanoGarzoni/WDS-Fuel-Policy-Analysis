# A06.3 — Results

**REVIEWED — 2026-12-11.** P3-S04 ZIP SHA-256 `8af2584f206e2d5b3d0d657aafa381a647df657c3a7563b1d3667eded3086fdf`.

- [P] Chronological explanatory holdout: validation selects Gradient Boosting for all four IT series; MAE reduction vs zero-change 22.2–26.8%.
- IT monthly petrol/diesel MAE 3.7575/5.9235, R² .253/.361; weekly 1.6379/1.9322, R² .307/.467 (100× log error). Direction 72.7/68.2/75.5/74.5%. Selected model beats both naive baselines in all 10 series; 5 gradient boosting, 1 random forest, 2 linear, 2 ridge. Selection by validation only, not the best observed holdout model. 71 train/22 test monthly, 288/98 weekly per series; 4,968 predictions. Metrics and validation config choice independently recomputed from CSV. Prior scientific analysis inspected 2025–26, so retrospective temporal holdout, not globally blind prospectively registered test. Monthly contemporaneous oil and source vintages not real-time certified; no operational forecast. ST038/ST040 protocol.

[QA](outputs/qa.json) · [Manifest](outputs/run_manifest.json) · [Outputs](outputs/) · [Figures](figures/). Exact artifact publication pending checked import.
