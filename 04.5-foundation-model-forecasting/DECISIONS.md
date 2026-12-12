# Phase 4.5 decisions

| ID | Choice | Reason |
|---|---|---|
| P45-D01 | Separate Phase 4.5 extension, preserve closed Phase 4 | Comparability and provenance |
| P45-D02 | Three specified checkpoints, academic non-commercial non-production | Owner confirmation; TimesFM3 weight license |
| P45-D03 | Zero-shot primary, median, native deciles, exact common dates | Fair comparison without test tuning |
| P45-D04 | Separate environments and local weights, CPU, hashes and offline inference | Protect certified environment; reproducibility |
| P45-D05 | Distinguish native multivariate from external XReg; past-only covariates and explicit assumptions | No future information leakage |
| P45-D06 | Report retrospective and post-release subsets; no guaranteed pretraining independence | Public data may overlap pretraining |
| P45-D07 | Accept scoped CPU setup and univariate results; retain all three models for next comparison | No test-based model promotion; 2.5 and Chronos competitive, newer 3.0 not uniformly better. |
