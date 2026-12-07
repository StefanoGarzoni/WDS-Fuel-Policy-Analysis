# Phase 03 — Statistical & AI-Assisted Analysis

**Status: planned.** This is the project's main original analytical contribution: investigate the integrated observations, test hypotheses and compare our results with the literature using transparent statistics and justified AI/ML techniques.

## What belongs in this phase

| Workstream / artifact | What it contains |
| --- | --- |
| **Data profiling** | Coverage, missingness, distributions, units and reporting biases. |
| **Market and mobility EDA** | Price decomposition, Brent/FX lags, EV sales, charging and fuel-demand relationships. |
| **Event analysis** | Fiscal/legislative dates, pre-post changes, European reference and alternative explanations. |
| **Statistical inference** | Descriptive statistics, tests, regression, uncertainty and robustness. |
| **Literature comparison** | Replications/extensions when feasible; compare our findings with Phase 02 studies, explain differences and limitations. |
| **Feature engineering** | Market lags, taxes, event flags, mobility and demand features with source timing. |
| **Benchmarks** | Linear/regularized baselines versus nonlinear models under chronological splits where appropriate. |
| **AI exploration** | LLM-assisted questions and interpretation grounded in SQL/Python computations. |
| **Model interpretation** | Feature contributions, interactions, ablations and sensitivity analyses. |
| **Evaluation and findings** | Metrics, experiment configurations, failure analysis, reproducible figures/tables and evidence-linked interpretations. |

## Workflow

`Data profiling → EDA → event analysis → statistical inference → literature comparison → justified AI/ML experiments → evaluation and findings`.

Keep association, identified policy effects and prediction distinct. Use chronological splits for time-dependent predictive experiments and avoid leakage; dedicated time-series forecasts and backtests belong in Phase 04.

## Connection to the rest of the repository

Inputs: validated facts and analytical views from [Phase 01](../01-data-collection/README.md), and published findings/methods/hypotheses from [Phase 02](../02-literature-review/README.md).

Outputs: original results, reproducible notebooks/scripts, figures, statistical summaries, hypothesis-to-evidence map and benchmark comparisons for Phases 04–06.

[Project navigation](../README.md).
