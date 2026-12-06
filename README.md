# WDS Fuel Policy Analysis

**Fuel Prices, Energy Policies and Electric Vehicle Adoption — The Italian Case**

Web and Data Science research on the relationships between Italian petrol/diesel pump prices, global petroleum markets, taxes, environmental policy and electric-vehicle adoption.

## Research focus

- **Collection and processing horizon:** 1970-01-01 through the most recent source-published observation as of acquisition, **only when that source actually covers the period**. Preserve all original available years, with no fabricated pre-source values.
- **Italy:** primary scientific analysis (2019–2025), with all available older/newer observations retained for data engineering and forecasting.
- **European reference:** France, Germany and Spain for a small set of comparable indicators.
- **Main questions:** What drives pump prices? How do fiscal and EV policies relate to prices and demand? Which variables improve forecasts?
- **Evidence rule:** associations, identified policy effects and future predictions are reported as distinct claims.

## Project status (2026-11-30)

Phase 01 is in progress. **Category 1: 13/13 S09** for documented original-source scopes, including the historical recovery (10,147 additional cells; 14,022 total wholesale/margin cells). [Dataset inventory and certificates](01-data-collection/fuel-market/README.md) · [Recovery evidence](01-data-collection/fuel-market/gap-recovery/README.md).

Category 2 (Fiscal Policies & Incentives) is assigned to the other project contributor; Category 3 ([Electric Mobility](01-data-collection/electric-mobility/README.md)) has completed **10/10 S09 and selected P01–P07 dispositions (integrated database pending)** ([Eurostat household electricity prices](01-data-collection/electric-mobility/electricity-prices/CERTIFICATION.md), [Ember EV registrations and fleet-impact estimates](01-data-collection/electric-mobility/ev-registrations/CERTIFICATION.md), [UNRAE national registration tables](01-data-collection/electric-mobility/italy-registrations/README.md) (65,720 certified structured cells across domestic and European companion tables), [ACI fleet stock](01-data-collection/electric-mobility/aci-fleet/CERTIFICATION.md), [EAFO charging infrastructure](01-data-collection/electric-mobility/charging-infrastructure/CERTIFICATION.md), [Motus-E territorial charging](01-data-collection/electric-mobility/motus-e-charging/CERTIFICATION.md), [Eurostat national charging infrastructure](01-data-collection/electric-mobility/eurostat-charging/CERTIFICATION.md), [IEA Global EV Trends](01-data-collection/electric-mobility/global-ev-trends/CERTIFICATION.md), [MIMIT public charging costs](01-data-collection/electric-mobility/public-charging-costs/CERTIFICATION.md), [IEA Vehicle Affordability](01-data-collection/electric-mobility/vehicle-affordability/CERTIFICATION.md)). At least 24/44 datasets are certified on this branch, including MASE Category 4; main separately records 8 Category 2 selected S09 certificates. Combined cross-branch status is 32/44, pending merge. S09 means real SQL verification of an immutable source scope, not complete historical coverage or permanent database deployment.

## Repository map

| Phase / directory | What you find inside | Why it exists |
| --- | --- | --- |
| **[01 · Data Collection & Integration](01-data-collection/README.md)** | Five dataset categories → source folders → raw/processed data, ingestion code and discrepancy records | Builds comparable, provenance-backed facts |
| **[02 · Exploratory & Statistical Analysis](02-exploratory-analysis/README.md)** | Data exploration, statistics, plots, policy-event studies and hypotheses | Explains patterns before prediction |
| **[03 · AI-Assisted Analysis & Benchmarking](03-ai-assisted-analysis/README.md)** | ML experiments, AI-supported investigation, baseline comparisons and model interpretation | Tests what AI adds to classical statistics |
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

**Research question → required variables → source discovery → raw snapshots → validation and verified corrections → atomic SQL tables → integrated views → analysis, AI and forecasting → scientific report.**

[Explore the five dataset categories and full workflow](01-data-collection/README.md). Numeric results remain traceable to their source files, transformations and validation evidence.

**Artifact preservation:** the private GitHub repository is the authoritative project archive. All research inputs, outputs, code and evidence must be retrievable from dataset paths or immutable GitHub Release assets indexed there. Local copies are caches/backups; source rights exceptions must be explicit. [Phase storage contract](01-data-collection/README.md#large-immutable-source-archives).

Motus-E [post-S09 closure](01-data-collection/electric-mobility/motus-e-charging/gap-recovery/CERTIFICATION_POST_S09.md): 1,849 selected positions; category-wide closure remains open.

MIMIT public charging costs [post-S09 closure](01-data-collection/electric-mobility/public-charging-costs/gap-recovery/CERTIFICATION_POST_S09.md): 4,188 positions / 15 reports; category integration pending.

Eurostat electricity [post-S09 closure](01-data-collection/electric-mobility/electricity-prices/gap-recovery/CERTIFICATION_POST_S09.md): 927,768 source positions, 381,537 numeric; category integration pending.

ACI turnover [post-S09 closure](01-data-collection/electric-mobility/aci-fleet/gap-recovery/CERTIFICATION_POST_S09.md): 93,031 typed additions, 25 complete monthly series; integrated build pending.

Eurostat Charging [post-S09 closure](01-data-collection/electric-mobility/eurostat-charging/gap-recovery/CERTIFICATION_POST_S09.md): 596,808 regional additions, national scope unchanged; integrated build pending.

Current Category 3 recovery and integration checkpoint: [10/10 post-S09 dispositions](01-data-collection/electric-mobility/gap-recovery/CATEGORY_INTEGRATION_READINESS_20261203.md), 67 numbered migrations. Final B01–B06 pending for that frozen scope. Category 4 on the isolated work branch: **1/7 S09**, [MASE fuel consumption](01-data-collection/socioeconomic-demand/fuel-consumption/CERTIFICATION.md). 069 verified, no category integration claim.

Category 4 next dataset: [ISTAT Economic Controls](01-data-collection/socioeconomic-demand/economic-controls/S02_ACQUISITION_20261204.md), source/ER assessment complete, acquisition staged. MASE S09 unchanged; no integrated build claim.

Category 4 checkpoint (2026-12-05): ISTAT Economic Controls S03 acquired; [Eurostat macro batch](01-data-collection/socioeconomic-demand/EUROSTAT_MACRO_BATCH_20261205.md) staged for Regional Income and HICP, existing oil source reused. MASE S09 unchanged; category integration not certified.

Category 4 Eurostat checkpoint (2026-12-05): [income/HICP S03 + structural S04](01-data-collection/socioeconomic-demand/EUROSTAT_MACRO_R3_20261205.md) verified; oil refresh comparison-only. No new S09 or integrated build claim.

Category 4 (2026-12-05): final selected [Traffic Activity/Tourism Seasonality acquisition batch](01-data-collection/socioeconomic-demand/TRAFFIC_TOURISM_BATCH_20261205.md) staged. 1/7 S09; acquired/structurally reviewed datasets still require semantic normalization and SQL certification. No integrated build claim.

Category 4 (2026-12-06): [Traffic/tourism statistical acquisition](01-data-collection/socioeconomic-demand/TRAFFIC_TOURISM_R3_20261206.md) complete for selected flows; document review, normalization, publication and SQL pending. 1/7 S09.

Category 4 S05 partial reconciliation (2026-12-06): [checkpoint](01-data-collection/socioeconomic-demand/S05_RECONCILIATION_20261206.md). Exact GDP overlap, oil revision and historical profiling gate staged. MASE only S09; no integrated build claim.

Category 4 S05 (2026-12-06): [owner gate verified and oil revision normalization](01-data-collection/socioeconomic-demand/S05_OWNER_REVIEW_20261206.md); no new S09 or integrated build claim.

Category 4 [S05 native normalization checkpoint](01-data-collection/socioeconomic-demand/S05_NATIVE_NORMALIZATION_20261206.md): selected historical GDP/labour and full non-oil Eurostat roundtrip verified locally, SQL pending. 1/7 S09.

Category 4 [ISTAT native normalization](01-data-collection/socioeconomic-demand/S05_ISTAT_NATIVE_20261206.md): selected 23 dataflows reconstructed with all physical lineage. No new S09.

Category 4 [bounded native storage benchmark](01-data-collection/socioeconomic-demand/S05_STORAGE_BENCHMARK_20261206.md) local PASS, real SQL benchmark and final scope certification pending.
