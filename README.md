# Fuel prices, energy policies and electric vehicle adoption

**Stefano Garzoni and Mattia D’Onghia · Web and Data Science · Politecnico di Milano**

## Research focus

How closely do pump prices track crude oil? Do fuel taxes and prices help explain electric car adoption? Can a forecast beat today’s price? We study Italy over 2019–2025, using France, Germany and Spain as comparators. Later observations are reported separately where coverage permits.

[Explore the website](https://stefanogarzoni.altervista.org/WDS/index.html) · [Read the evidence](03-statistical-ai-analysis/07-scientific-synthesis/RESULTS.md) · [Restore the database](02.5-database-engineering/SETUP_DATABASE.md)

## Main findings

- In 2025 Italian petrol cost 23.78 cents per litre more than Spanish petrol. The tax difference was +29.92 cents and the pre-tax difference was −6.14 cents. [Price decomposition](03-statistical-ai-analysis/01-market-eda/A01.4/RESULTS.md)
- Battery electric cars accounted for 6.17% of new Italian registrations in 2025. The estimated relationship between petrol price changes and BEV share is imprecise. [Registrations](03-statistical-ai-analysis/05-ev-adoption/A05.1/RESULTS.md) · [Price models](03-statistical-ai-analysis/05-ev-adoption/A05.2/RESULTS.md)
- Pretrained models reduced test error in 3 of 12 comparisons against the frozen Phase 4 selections. Both fuels improved at one week, only petrol at six months. [Matched comparisons](04.5-foundation-model-forecasting/04-comparative-synthesis/RESULTS.md)

## Research guide

| Phase | Deliverable |
| --- | --- |
| [1 · Data](01-data-collection/README.md) | 42 certified source scopes in five categories. GDELT excluded. |
| [2 · Literature](02-literature-review/README.md) | 22 studies, with methods, results and limits. |
| [2.5 · Database](02.5-database-engineering/README.md) | Restored SQL Server analytical profile, 107 tables and 43,069,215 rows. |
| [3 · Analysis](03-statistical-ai-analysis/README.md) | Market, policy, demand, mobility and machine learning results. [Coverage and qualifications](03-statistical-ai-analysis/RESULTS.md) |
| [4 · Forecasts](04-time-series-forecasting/README.md) | Time-ordered benchmarks, uncertainty and conditional scenarios. |
| [4.5 · Pretrained models](04.5-foundation-model-forecasting/README.md) | TimesFM 2.5, TimesFM 3.0 and Chronos-2 on the same evaluation dates. |
| [5 · Research website](05-agentic-dashboard/README.md) | Bilingual static guide and interactive charts. |
| [6 · Reporting](06-reporting-and-presentation/README.md) | Technical reports and five-minute presentations in Italian and English, speaker notes, chart selection guide and [AI-use documentation (PDF)](06-reporting-and-presentation/AI-use_document.pdf). |

## Reproduce the study

Open the [Italian](https://stefanogarzoni.altervista.org/WDS/index.html) or [English](https://stefanogarzoni.altervista.org/WDS/en.html) website for the interactive charts. For calculations, follow the [SQL setup](02.5-database-engineering/SETUP_DATABASE.md), then use the scripts and input conventions linked from each analysis. Some inputs require access to private release assets. [Source preservation](01-data-collection/README.md#large-immutable-source-archives) · [Repository conventions](CONTRIBUTING.md)

The analytical database supports aggregate research. Station-level histories require the original archives. The [full profile](02.5-database-engineering/full/README.md) remains a design. The [forecast limitations](04-time-series-forecasting/SCIENTIFIC_OVERVIEW.md) and [coverage gaps](03-statistical-ai-analysis/COLLEAGUE_HANDOFF.md) apply throughout.
