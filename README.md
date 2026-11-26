# WDS Fuel Policy Analysis

**Fuel Prices, Energy Policies and Electric Vehicle Adoption — The Italian Case**

Web and Data Science research on the relationships between Italian petrol/diesel pump prices, global petroleum markets, taxes, environmental policy and electric-vehicle adoption.

## Research focus

- **Collection and processing horizon:** 1970-01-01 through the most recent source-published observation as of acquisition, **only when that source actually covers the period**. Preserve all original available years, with no fabricated pre-source values.
- **Italy:** primary scientific analysis (2019–2025), with all available older/newer observations retained for data engineering and forecasting.
- **European reference:** France, Germany and Spain for a small set of comparable indicators.
- **Main questions:** What drives pump prices? How do fiscal and EV policies relate to prices and demand? Which variables improve forecasts?
- **Evidence rule:** associations, identified policy effects and future predictions are reported as distinct claims.

## Verified Phase 01 — Fuel Market status (2026-11-23)

**13/13 datasets S09** in [Category 1 · Fuel Market & Petroleum Prices](01-data-collection/fuel-market/README.md): MASE monthly, MASE weekly, ECB EUR/USD, **[Eurostat oil imports & stocks full history](01-data-collection/fuel-market/oil-imports-stocks/CERTIFICATION.md)**, **[EU Weekly Oil Bulletin full history](01-data-collection/fuel-market/eu-oil-bulletin/CERTIFICATION.md)**, **[MIMIT current daily, single 2026-11-22 snapshot](01-data-collection/fuel-market/mimit-daily-prices/CERTIFICATION.md)**, **[EIA OPEC/global production 1973–2026](01-data-collection/fuel-market/opec-production/CERTIFICATION.md)**, **[UNSD national refinery capacity 1990–2024](01-data-collection/fuel-market/refinery-capacity/CERTIFICATION.md)** **[primary EIA Brent daily](01-data-collection/fuel-market/brent-crude/CERTIFICATION.md)** and **[MIMIT historical station registry, 2015–2026 Q3](01-data-collection/fuel-market/mimit-station-registry/CERTIFICATION.md)** plus **[MIMIT historical station prices, 2015–2026 Q3](01-data-collection/fuel-market/mimit-station-prices/CERTIFICATION.md)**, **[CIF MED published refined-product quotations](01-data-collection/fuel-market/refined-wholesale/CERTIFICATION.md)** and **[published gross distribution margins](01-data-collection/fuel-market/retail-margins/CERTIFICATION.md)**. Brent was certified on the **complete original 1987–2026 source history**: 9,132 genuine quotations, 475 monthly aggregates, 6,642 exact-date ECB matches and 740 MASE monthly joins ([real-data SQL Server CI](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45061330178)).

All source snapshots follow the **1970 → latest published date** project acquisition horizon **only where each source has historical observations**. S09 is source-vintage-specific and means reproducible data engineering plus real SQL integration evidence, **not** that a permanent project SQL instance has already been populated. The [historical MIMIT station-price dataset](01-data-collection/fuel-market/mimit-station-prices/CERTIFICATION.md) is independently S09: 385,935,154 canonical original price facts in 47 source quarters (2015 Q1–2026 Q3); 42 historical successful GitHub SQL jobs and five owner-executed local SQL Server 2022 Developer tests, 196 source-anchored quarantined observations and three identical original duplicates. No permanent WDS database deployment or full-history SQL join is claimed. The separate historical **station registry is S09** for 2015-Q1–2026-Q3 after full original-source QA and real SQL Server 2022 verification of 47 quarters (**94,609,790 unique station-day facts**). [Certified source evidence](01-data-collection/fuel-market/mimit-station-registry/CERTIFICATION.md).

The European Commission's weekly source has additionally reached **S09** with **288,711** genuine taxed/untaxed prices and **30,754** source FX references on **1,093** observed weeks (2005–2026), 30 geographies, and **2,122** real MASE weekly SQL matches ([EC SQL proof](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45064897959)). All original missingness and 43 suspect tax inversions are preserved/flagged. The source's additional VAT, excise and consumption worksheets remain raw for separate fiscal/demand work.

Eurostat monthly oil imports and stocks now also reached **S09**: two official full-source 2026-11-22 snapshots, genuinely available **2008–2026 (imports)** and **2013–2026 (stocks)**, contain **32,320,255** original numeric values, including **29,381,646 source-reported zeros**, fully losslessly encoded. **2,938,609** individual nonzero SQL observations and **832,628** genuine zero runs were verified in [real-data SQL Server CI #45068798448](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45068798448), with **448** original Italy-MASE import-month joins and **328** stock-month joins, second import 0 inserts and a successful corruption/rollback test. Original missingness and negative/provisional source facts are preserved. See [full S09 certification](01-data-collection/fuel-market/oil-imports-stocks/CERTIFICATION.md).

MIMIT daily price and current station registry originals manually uploaded by the repository owner (both source extraction date **2026-11-22**) were also certified **S09 for this one snapshot**, with **92,833 source prices**, **23,977 current active stations**, **115** repaired but source-byte-preserved registry delimiter anomalies, **0 unmatched same-day price-to-station joins**, source hash FK and real SQL Server validation ([CI #45141029110](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45141029110)). The MIMIT HTTPS source was unreachable from GitHub Actions so an independent government-server checksum comparison was **not** performed; first-party origin is based on the repository owner's manual download. Both separate historical datasets are S09 for their certified original source vintages; the current feed remains a distinct one-day snapshot.

EIA International Statistics also reached **S09 for the full original crude-oil *including lease condensate* source**: **522** monthly/annual original series, **117,527** source cells (109,066 numeric including 35,718 genuine zeros, 8,461 retained `--` missing), with the EIA-defined OPEC and World geography aggregates on **696** matching original months/years. Entire original public EIA bulk source was frozen under SHA-256 and all facts verified in [real SQL Server CI #45144469223](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45144469223) including repeat import 0 new records and rollback. **Producer is EIA; not official OPEC crude-only production, quotas or announced targets.** The 1970 project floor is limited by source availability beginning 1973. [Source-specific certification](01-data-collection/fuel-market/opec-production/CERTIFICATION.md).

The first-party **UNSD / UNdata national annual crude petroleum refinery-capacity** series also reached **S09** over its full original **1990–2024** publication years: **4,045** source country/area-year facts, **146** published area names, **685** observations marked `Estimate`, **10** published zeros and only **27** 2024 area records (partial). Source ZIP/member SHA and complete original row/footnote provenance are frozen and verified in [real SQL Server CI #45148800831](https://github.com/StefanoGarzoni/WDS-Fuel-Policy-Analysis/actions/runs/45148800831), with second load 0 new facts and source corruption rollback. **Not certified** by this UNdata series: original Concawe individual refinery map/counts, site coordinates or biorefinery counts; old unrelated EV charging workbook excluded. [Full S09 evidence](01-data-collection/fuel-market/refinery-capacity/CERTIFICATION.md).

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

**CIF MED / distribution margin (2026-11-25): both S09.** [Wholesale certificate](01-data-collection/fuel-market/refined-wholesale/CERTIFICATION.md) and [margin certificate](01-data-collection/fuel-market/retail-margins/CERTIFICATION.md) cover 2,718 + 1,157 structured printed source observations from the frozen MIMIT/FIGISC corpus, retained in a SHA-256 verified private GitHub Release. Real owner-executed SQL Server 2022 verified all 3,875 rows, 2,080 groups, 1,042 same-report joins, zero second-load inserts and rollback. Historical/source vintage gaps and semantic limitations remain explicit in the source READMEs; no raw commercial quote feed, full 1970–2026 coverage or persistent DB is claimed. **Category 1: 13/13 certified for their defined original-source scopes.**

**Category 1 historical recovery completed — 2026-11-26.** [Gap Recovery](01-data-collection/fuel-market/gap-recovery/README.md) documents 145 recovered PDFs, 10,147 additional certified original cells and 14,022 total wholesale/margin cells. The two existing datasets retain their source IDs and 13/13 category S09 status. No permanent database or complete 1970–latest coverage claimed. See the [combined real SQL evidence](01-data-collection/fuel-market/gap-recovery/recovery_20261125/sql_integration_evidence.json).
