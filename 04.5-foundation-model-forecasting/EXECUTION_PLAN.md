# Execution milestones

| Stage | Activity | Status |
|---|---|---|
| P45-S01 | Isolated Python environments, pinned package/checkpoint resolution, CPU synthetic smoke, offline loading | IMPLEMENTED; local run pending |
| P45-S02 | Univariate zero-shot all three on exact S01 origins and horizons, checkpoint cohorts, native quantiles and costs | IMPLEMENTED; local run pending |
| P45-S03 | Native joint and covariate/ablation plus TimesFM2.5 external XReg experiment | PLANNED after API smoke; no measured results |
| P45-S04 | Full matched-date comparison, plots, interpretation, exact artifacts and Git-byte gate | PLANNED |

First run S01/S02 model-by-model on fixed Windows desktop; use separate virtualenvs to avoid dependency conflicts and keep Phase 4 intact. Cache weights externally. No SQL or raw-data download. Preserve failed receipts, resume only failed model with fresh output directory. Review before S03. 
