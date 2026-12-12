# Phase 03 — Statistical & AI-Assisted Analysis

**Status: started (2026-12-11); scientific results pending runtime review.** The default Analytical input has completed [final delivery acceptance](../02.5-database-engineering/analytical/DELIVERY_FINAL.md). This is the project's main original analytical contribution: investigate the integrated observations, test hypotheses and compare our results with the literature using transparent statistics and justified AI/ML techniques.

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

Inputs: certified sources from [Phase 01](../01-data-collection/README.md), the [Phase 2.5 Analytical database](../02.5-database-engineering/analytical/README.md) by default (Full profile or certified targeted extracts when station-level detail is required), and published findings/methods/hypotheses from [Phase 02](../02-literature-review/README.md). Use the accepted existing restored database with a dedicated reader; engineering smoke CSVs are regression fixtures, not scientific results. Full is not certified; use a separately certified targeted extract for designs requiring unavailable microdata. Consult the [replication matrix](../02-literature-review/SYNTHESIS.md#handoff-to-phase-03) before choosing a profile; preserve actual study designs and identify unavailable external variables.

Outputs: original results, reproducible notebooks/scripts, figures, statistical summaries, hypothesis-to-evidence map and benchmark comparisons for Phases 04–06.

[Project navigation](../README.md).

## Working registers

[Research design](RESEARCH_DESIGN.md) · [Global results](RESULTS.md) · [Execution plan](EXECUTION_PLAN.md) · [Output contract](OUTPUT_CONTRACT.md) · [Decision log](DECISIONS.md). Market branch owns A00/A01–03/A06.3–4/A07; colleague owns A04–05/A06.1–2. Both workstreams use the same structure from main. [Colleague common](colleague-common/) · [Market common](market-common/).

**Scaffold complete:** 26 numbered scientific analyses, two A00 preparation folders and A07 synthesis. Each has the standard directory layout; no scientific results claimed.

## Advanced discovery
[A08.1–4 — P3-S06](08-advanced-discovery/README.md): integrated cross-domain discovery, supply controls and synthetic fiscal benchmarks. Separate extension of the reviewed market handoff; runtime pending.
