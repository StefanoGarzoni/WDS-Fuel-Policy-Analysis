# Phase 4.5 — Pretrained time-series models

We evaluated TimesFM 2.5, TimesFM 3.0 and Chronos-2 without local weight updates. The [Phase 4 benchmark](../04-time-series-forecasting/README.md) stays fixed. Use is limited to academic research under the [model licences](MODEL_REGISTRY.md).

[Overview](SCIENTIFIC_OVERVIEW.md) · [Setup](SETUP.md) · [Design](RESEARCH_DESIGN.md) · [Results](RESULTS.md)

1. [Model checks](01-local-model-setup/) establish the local runtime and checkpoint identities.
2. [Univariate tests](02-univariate-zero-shot/) use price history alone.
3. [Multivariate tests](03-multivariate-ablation/) compare matched historical windows with and without additional variables.
4. [Matched results](04-comparative-synthesis/RESULTS.md) compare validation-selected candidates on common dates.

Pretrained variants reduced absolute error in 3 of 12 tasks against Phase 4 and 4 of 12 against persistence. Estimates are retrospective. Interval undercoverage, unverified publication timing and possible pretraining overlap limit generalisation.

[Experiment scripts](scripts/) · [Verification record for 110 files](evidence/foundation_handoff_receipt.json) · [Decisions](DECISIONS.md)
