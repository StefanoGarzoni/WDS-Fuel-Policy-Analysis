# Phase 4 — Time-series forecasts

Can we predict Italian pump prices more accurately than repeating the latest observation? The benchmark covers petrol and diesel at 1, 4 and 12 weeks and 1, 3 and 6 months. Selection uses 2022–2024 validation errors. The test uses 2025–2026 forecast origins with observed targets.

[Scientific overview](SCIENTIFIC_OVERVIEW.md) · [Design](RESEARCH_DESIGN.md) · [Results](RESULTS.md) · [Archived forecasts](FORECAST_HANDOFF.md)

## Experiments

1. [Benchmark](01-forecast-benchmark/) compares persistence, seasonal rules, statistical models, Ridge and boosting.
2. [Conditional SARIMAX](02-conditional-sarimax/) models net prices and reconstructs gross prices using fiscal assumptions.
3. [Robustness](03-forecast-robustness/) tests combinations and interval coverage. [Dynamic scenarios](04-dynamic-scenarios/) examine hypothetical oil and excise changes.

At one week, selected models reduce mean absolute error against persistence by 24.1% for petrol and 4.8% for diesel. At twelve weeks both selected models lose to persistence. Scenario responses depend on assumptions and carry no causal interpretation.

## Reproduction

The [scripts](scripts/) include the benchmark, conditional and robustness runners and archive checks. Retain the original selection before comparing [pretrained models](../04.5-foundation-model-forecasting/README.md). [Verification record for 124 files](evidence/forecast_handoff_receipt.json) · [Decisions](DECISIONS.md)
