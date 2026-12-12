# Execution milestones

| Stage | Activity | Status |
|---|---|---|
| P45-S01 | Isolated Python environments, pinned package/checkpoint resolution, CPU synthetic smoke, offline loading | REVIEWED; publication and byte gate PASS |
| P45-S02 | Univariate zero-shot all three on exact S01 origins and horizons, checkpoint cohorts, native quantiles and costs | REVIEWED; publication and byte gate PASS |
| P45-S03 | Native joint and covariate/ablation plus TimesFM2.5 external XReg experiment | OWNER RUN_PASS; three ZIPs pending independent review |
| P45-S04 | Full matched-date comparison, plots, interpretation, exact artifacts and Git-byte gate | PLANNED |

First run S01/S02 model-by-model on fixed Windows desktop; use separate virtualenvs to avoid dependency conflicts and keep Phase 4 intact. Cache weights externally. No SQL or raw-data download. Preserve failed receipts, resume only failed model with fresh output directory. Review before S03. 

2026-12-12: all three setup/univariate runs passed. No need to reinstall or repeat. Next S03 native multivariate/ablation. S04 consolidation after S03.

S03 uses fixed matched 30-month/156-week windows and separate XReg persistence scenarios. Original S01/S02 environments preserved; optional XReg dependencies added under frozen constraints. Native models run first; failure of one does not prevent other models.

S01/S02 exact import, push and owner fetched-tree byte gate PASS (45 files) at `5858bf2a63b447210cf6dd0212fc40a94ef1be6b`; remote head independently confirmed.

S03 owner runtime PASS for all three models, 705/705 jobs each, zero reported failures, exit 0. Expected 11,718 prediction rows; actual row counts, metrics, quantile checks and archive hashes pending receipt of the three S03 ZIPs. No scientific conclusion or artifact publication claimed yet. See [runtime receipt](evidence/p45_s03_runtime_receipt.json).
