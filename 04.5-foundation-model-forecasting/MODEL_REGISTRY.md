# Model registry and sources (2026-12-12)

| Model | Developer | Parameters | Local API | Native joint targets / past covariates | Weight license |
|---|---|---:|---|---|---|
| TimesFM 2.5 | Google Research | 200M | timesfm 2.0.2 / PyTorch | No; external XReg available | Apache-2.0 |
| TimesFM 3.0 | Google Research | ~300M (developer model family) | timesfm 3.0.2 / timesfm3 PyTorch | Yes | TimesFM Non-Commercial License v1.0; non-commercial/non-production |
| Chronos-2 | Amazon Science | 120M | chronos-forecasting 2.3.2 / PyTorch | Yes | Apache-2.0 |

Official sources: [TimesFM source and license notice](https://github.com/google-research/timesfm), [2.5 model card](https://huggingface.co/google/timesfm-2.5-200m-pytorch), [2.5 API](https://github.com/google-research/timesfm/blob/master/timesfm-forecasting/references/api_reference.md), [3.0 model card](https://huggingface.co/google/timesfm-3.0-pytorch), [3.0 license](https://huggingface.co/google/timesfm-3.0-pytorch/blob/main/LICENSE), [Chronos-2 model card](https://huggingface.co/amazon/chronos-2), [Chronos source](https://github.com/amazon-science/chronos-forecasting), [Chronos-2 report](https://arxiv.org/abs/2510.15821). Package release pages: [2.0.2](https://pypi.org/project/timesfm/2.0.2/), [3.0.2](https://pypi.org/project/timesfm/3.0.2/), [Chronos 2.3.2](https://pypi.org/project/chronos-forecasting/2.3.2/). These are selected reproducible versions, not a claim that all are latest. Chronos-3 exists as a newer family; outside explicitly agreed three-model primary comparison.

Weights remain outside Git; resolve specified immutable revision prefixes, record full Hub SHA and per-file hashes before inference, store package lock and hardware/runtime receipts. No remote executable code requested; safetensors only. Retain source license text/card locally; no redistribution of restricted weights. Academic non-commercial purpose confirmed by owner. No production service with TimesFM 3.0. Record actual parameter/config metadata during setup, not rely on approximate parameter counts.

Checkpoint-publication cohorts (conservative): 2.5 publicly refreshed Oct 2025; Chronos-2 checkpoint weights uploaded Oct 30 2025; TimesFM 3.0 first public release Aug 2026. Compare per-model post-release targets/origins and common post-Aug-2026 subset with small-n warning. Release dates are not verified training cutoffs; absence of overlap cannot be guaranteed.
