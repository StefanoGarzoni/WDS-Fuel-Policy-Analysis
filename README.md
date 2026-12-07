# WDS Fuel Policy Analysis

**Fuel Prices, Energy Policies and Electric Vehicle Adoption — The Italian Case**

Web and Data Science research on the relationships between Italian petrol/diesel pump prices, global petroleum markets, taxes, environmental policy and electric-vehicle adoption.

## Research focus

- **Collection and processing horizon:** 1970-01-01 through the most recent source-published observation as of acquisition, **only when that source actually covers the period**. Preserve all original available years, with no fabricated pre-source values.
- **Italy:** primary scientific analysis (2019–2025), with all available older/newer observations retained for data engineering and forecasting.
- **European reference:** France, Germany and Spain for a small set of comparable indicators.
- **Main questions:** What drives pump prices? How do fiscal and EV policies relate to prices and demand? Which variables improve forecasts?
- **Evidence rule:** associations, identified policy effects and future predictions are reported as distinct claims.

## Integrated build checkpoint (2026-12-05)

**29/31 frozen primary datasets integrated on local SQL Server 2022; 13,748,528 physical rows, 64 tables, migrations 001–068.** [B03E2 evidence review](01-data-collection/database/b03e2_review_20261205.json) · [B03F0 capacity trial](01-data-collection/database/B03F0_CAPACITY_20261205.md) · [Build/restore contract](01-data-collection/database/BUILD_RESTORE.md). Later-category work is tracked independently; final backup and independent restore remain open.

## Dataset-level status (2026-11-30)

Phase 01 is in progress. **Category 1: 13/13 S09** for documented original-source scopes, including the historical recovery (10,147 additional cells; 14,022 total wholesale/margin cells). [Dataset inventory and certificates](01-data-collection/fuel-market/README.md) · [Recovery evidence](01-data-collection/fuel-market/gap-recovery/README.md).

Category 2 (Fiscal Policies & Incentives) is assigned to the other project contributor; Category 3 ([Electric Mobility](01-data-collection/electric-mobility/README.md)) has completed **10/10 S09 and selected P01–P07 dispositions (integrated database pending)** ([Eurostat household electricity prices](01-data-collection/electric-mobility/electricity-prices/CERTIFICATION.md), [Ember EV registrations and fleet-impact estimates](01-data-collection/electric-mobility/ev-registrations/CERTIFICATION.md), [UNRAE national registration tables](01-data-collection/electric-mobility/italy-registrations/README.md) (65,720 certified structured cells across domestic and European companion tables), [ACI fleet stock](01-data-collection/electric-mobility/aci-fleet/CERTIFICATION.md), [EAFO charging infrastructure](01-data-collection/electric-mobility/charging-infrastructure/CERTIFICATION.md), [Motus-E territorial charging](01-data-collection/electric-mobility/motus-e-charging/CERTIFICATION.md), [Eurostat national charging infrastructure](01-data-collection/electric-mobility/eurostat-charging/CERTIFICATION.md), [IEA Global EV Trends](01-data-collection/electric-mobility/global-ev-trends/CERTIFICATION.md), [MIMIT public charging costs](01-data-collection/electric-mobility/public-charging-costs/CERTIFICATION.md), [IEA Vehicle Affordability](01-data-collection/electric-mobility/vehicle-affordability/CERTIFICATION.md)). At least 23/43 datasets are certified across Phase 01; no completion status is inferred for other categories. S09 means real SQL verification of an immutable source scope, not complete historical coverage or permanent database deployment.

## Repository map

| Phase / directory | What you find inside | Why it exists |
| --- | --- | --- |
| **[01 · Data Collection & Integration](01-data-collection/README.md)** | Five dataset categories → source folders → raw/processed data, ingestion code and discrepancy records | Builds comparable, provenance-backed facts |
| **[02 · Literature Review & Related Work](02-literature-review/README.md)** | Relevant studies, data, methods, published findings and links to our research | Establishes the state of the art |
| **[03 · Statistical & AI-Assisted Analysis](03-statistical-ai-analysis/README.md)** | EDA, statistical inference, policy-event studies, figures, ML and benchmarking | Produces the project's original analytical results |
| **[04 · Time-Series Forecasting](04-time-series-forecasting/README.md)** | Historical backtests, temporal features and petrol/diesel forecasting models | Evaluates out-of-sample prediction |
| **[05 · Agentic Analytics Platform](05-agentic-dashboard/README.md)** | Analytics dashboard, ingestion agent and analytical research agent | Makes evidence queryable and extensible |
| **[06 · Reporting & Presentation](06-reporting-and-presentation/README.md)** | Technical report, results, bibliography, figures and presentation materials | Communicates reproducible conclusions |
| **[CONTRIBUTING.md](CONTRIBUTING.md)** | Dataset contracts, error-handling rules and collaboration conventions | Keeps all phases consistent |

## How to navigate

```text
README.md                         ← project goals and six phases
└── 01-data-collection/README.md ← dataset-category map and collection workflow
    └── <category>/README.md     ← datasets in the category, with links and purpose
        └── <dataset>/README.md  ← individual source, columns, files and processing
            ├── DISCREPANCIES.md ← data-quality issues, evidence and corrections
            ├── raw/             ← immutable source snapshots
            ├── processed/       ← normalized tables and validation reports
            └── *.py / *.sql     ← reproducible ingestion, QA and database code
```

Directories for files, scripts and outputs are source-specific: only artifacts relevant to a given dataset are stored there. Dataset README pages link the files present in their own folder.

## End-to-end data flow

**Research question → required variables → source discovery → raw snapshots → validation and verified corrections → atomic SQL tables → integrated views → related work → original statistical and AI-assisted analysis → forecasting → scientific report.**

[Explore the five dataset categories and full workflow](01-data-collection/README.md). Numeric results remain traceable to their source files, transformations and validation evidence.

**Artifact preservation:** the private GitHub repository is the authoritative project archive. All research inputs, outputs, code and evidence must be retrievable from dataset paths or immutable GitHub Release assets indexed there. Local copies are caches/backups; source rights exceptions must be explicit. [Phase storage contract](01-data-collection/README.md#large-immutable-source-archives).

Motus-E [post-S09 closure](01-data-collection/electric-mobility/motus-e-charging/gap-recovery/CERTIFICATION_POST_S09.md): 1,849 selected positions; category-wide closure remains open.

MIMIT public charging costs [post-S09 closure](01-data-collection/electric-mobility/public-charging-costs/gap-recovery/CERTIFICATION_POST_S09.md): 4,188 positions / 15 reports; category integration pending.

Eurostat electricity [post-S09 closure](01-data-collection/electric-mobility/electricity-prices/gap-recovery/CERTIFICATION_POST_S09.md): 927,768 source positions, 381,537 numeric; category integration pending.

ACI turnover [post-S09 closure](01-data-collection/electric-mobility/aci-fleet/gap-recovery/CERTIFICATION_POST_S09.md): 93,031 typed additions, 25 complete monthly series; integrated build pending.

Eurostat Charging [post-S09 closure](01-data-collection/electric-mobility/eurostat-charging/gap-recovery/CERTIFICATION_POST_S09.md): 596,808 regional additions, national scope unchanged; integrated build pending.

Current Category 3 recovery and integration checkpoint: [10/10 post-S09 dispositions](01-data-collection/electric-mobility/gap-recovery/CATEGORY_INTEGRATION_READINESS_20261203.md), 67 numbered migrations. Final B01–B06 pending; no Category 4 work yet.

Category 4 on integration branch: [current checkpoint](01-data-collection/socioeconomic-demand/CAT4_NUMBERED_INTEGRATION_20261207.md). MASE selected S09 preserved; remaining six certification gates open.
