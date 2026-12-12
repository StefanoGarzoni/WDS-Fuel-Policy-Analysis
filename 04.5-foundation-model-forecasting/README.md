# Phase 4.5 — Pretrained Time-Series Foundation Models

**Academic, non-commercial, non-production research.** Separate extension of the completed [Phase 4](../04-time-series-forecasting/SCIENTIFIC_OVERVIEW.md), whose predictions, selection and evidence remain immutable. Compare three specified local checkpoints: Google TimesFM 2.5, Google TimesFM 3.0 and Amazon Chronos-2. No fine-tuning in the primary experiment. No API inference.

Read in order: [scientific overview](SCIENTIFIC_OVERVIEW.md), [model sources and licenses](MODEL_REGISTRY.md), [protocol](RESEARCH_DESIGN.md), [execution](EXECUTION_PLAN.md), [setup](SETUP.md), [results](RESULTS.md), [decisions](DECISIONS.md). Individual experiments have methodology/results and artifact directories. Phase 4.5 is separate from Phase 5; no production deployment of TimesFM 3 weights. 

S01/S02 reviewed, all three models PASS. [Univariate findings](02-univariate-zero-shot/RESULTS.md). Six reviewed ZIPs/45 files; exact publication via `scripts/archive_univariate.py --downloads <Downloads>` followed by committed-byte gate `--verify-ref FETCH_HEAD`. No reinstallation. S03/S04 remain open.

P45-S03 implementation: [methodology](03-multivariate-ablation/METHODOLOGY.md). `scripts/run_multivariate.ps1` reuses existing local environments and frozen inputs. S04 remains planned.
