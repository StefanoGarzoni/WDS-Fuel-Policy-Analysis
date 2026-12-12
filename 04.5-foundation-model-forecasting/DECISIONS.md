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
| P45-D08 | Fix S03 matched windows 30 months / 156 weeks; retain S02 longer histories | Isolate covariate gains from context-length differences; stable XReg input shapes. |
| P45-D09 | Native past-only joint forecasts vs separate external XReg persistence paths | No actual future covariates; clearly label architectural and assumption differences. |
| P45-D10 | Add optional XReg dependencies with original freeze as constraints, verify installed versions | No checkpoint redownload or original package replacement. |
| P45-D11 | Accept S03 scoped evidence; retain all negative/positive ablations | Stock test contribution promising, demand removal helps; mobility shifts by split; XReg undercoverage severe. |
| P45-D12 | Retrospective validation-only foundation selection is sensitivity, not new champion | 3/12 test wins vs P4; prior test already inspected. |
| P45-D13 | End scientific execution after S03; S04 export and final byte verification only | No further fitting without untouched data. |
| P45-D14 | Accept final P45-S04 gate and freeze scoped Phase 4.5 delivery | All 110 files verified by owner against fetched remote commit; 3/12 retrospective validation-selected wins against P4, no general replacement. Main integration separate. |
