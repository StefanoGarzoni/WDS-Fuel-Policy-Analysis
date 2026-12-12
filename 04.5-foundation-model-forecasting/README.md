# Phase 4.5 — Pretrained Time-Series Foundation Models

**Academic, non-commercial, non-production research.** Separate extension of the completed [Phase 4](../04-time-series-forecasting/SCIENTIFIC_OVERVIEW.md), whose predictions, selection and evidence remain immutable. Compare three specified local checkpoints: Google TimesFM 2.5, Google TimesFM 3.0 and Amazon Chronos-2. No fine-tuning in the primary experiment. No API inference.

Read in order: [scientific overview](SCIENTIFIC_OVERVIEW.md), [model sources and licenses](MODEL_REGISTRY.md), [protocol](RESEARCH_DESIGN.md), [execution](EXECUTION_PLAN.md), [setup](SETUP.md), [results](RESULTS.md), [decisions](DECISIONS.md). Individual experiments have methodology/results and artifact directories. Phase 4.5 is separate from Phase 5; no production deployment of TimesFM 3 weights. 

S01/S02 reviewed, all three models PASS. [Univariate findings](02-univariate-zero-shot/RESULTS.md). Six reviewed ZIPs/45 files; exact publication via `scripts/archive_univariate.py --downloads <Downloads>` followed by committed-byte gate `--verify-ref FETCH_HEAD`. No reinstallation. S03 reviewed and published; S04 final gate PASS.

P45-S03 implementation: [methodology](03-multivariate-ablation/METHODOLOGY.md). `scripts/run_multivariate.ps1` reuses existing local environments and frozen inputs. S04 completed.

S01/S02 exact import, push and owner fetched-tree byte gate PASS (45 files) at `5858bf2a63b447210cf6dd0212fc40a94ef1be6b`; remote head independently confirmed.

S03 all three archives received and reviewed, 11,718 predictions, 1,128 metric rows independently recomputed. [Comparative conclusions](04-comparative-synthesis/RESULTS.md). Final S04 command `scripts/finalize_foundation.py --downloads <Downloads>` creates comparative artifacts and imports exact source evidence; final byte gate `--verify-ref FETCH_HEAD`. No models loaded or SQL. Main integration separate.

**COMPLETED — 2026-12-12.** P45_FINAL_HANDOFF_PASS at `5a95c4aabd5d0beda6a5d98e2903dce256a7991b` (2026-12-12), owner exit code 0. Remote branch head and synthesis summary independently confirmed. All 110 files verified against fetched Git tree by owner gate: 78 exact source archive files (9 archives, 69 manifest-listed artifacts), 32 synthesis files (31 manifest-listed artifacts), seven PNG/SVG/chart CSV triples. No model loads or SQL. Scientific scope and limitations unchanged. [Final receipt](evidence/foundation_handoff_receipt.json). Joint integration into main remains separate.
