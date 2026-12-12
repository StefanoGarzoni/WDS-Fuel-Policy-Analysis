# Phase 05 — Research website and planned agents

[Website](https://stefanogarzoni.it/WDS) · [Static files](site/) · [Project overview](../README.md)

## Available in the static package

Stefano Garzoni and Mattia D’Onghia introduce the Italian case in Italian and English. The responsive guide follows the research questions through five source groups, 22 studies, the analytical database, price and policy analysis, preliminary EV findings and forecasting.

- Switch between self-service and attended prices and inspect 84 months of Italian petrol and diesel prices (2019–2025).
- Compare Phase 4 and 4.5 mean absolute errors on common test dates across two fuels and six horizons. Pretrained models won 3 of 12 comparisons. This retrospective result does not replace the original Phase 4 selections.
- Follow contextual links to pinned GitHub evidence. The repository requires access. The website loads aggregates locally.
- **Explore the data** opens a separate maintenance page in the selected language. No agent, SQL connection or live inference runs in the browser.

## Deployment and updates

Upload the eight files **inside** [site/](site/) directly to AlterVista under `/WDS/`. The entry point is `/WDS/index.html`. No build step or external dependencies. The URL above is the deployment target. Check language switching, navigation, both charts and the maintenance page after upload.

The monthly chart uses A01.1 chart CSV at 24fd239 and the benchmark uses the comparative synthesis at df3e098. See the page links for exact paths. Update data.js and both language pages together when evidence changes. Treat the EV workstream at c65618b as preliminary.

## Next iteration

Replace the maintenance page with a conversational interface. The Research Analyst will answer questions using read-only queries, calculations, charts and source references. The Dataset Curator will check source rights and data quality and propose additions for human review. Keep credentials server-side, isolate ingestion, log actions and test numerical accuracy before enabling access.

### Planned platform scope

| Workstream / artifact | What it contains |
| --- | --- |
| **Dashboard** | Fuel price history, tax split, oil/FX overlays, EV uptake, events, regional views and forecasts. |
| **Agent 1 — Dataset Curator** | Accepts a source URL, checks rights, collects data, profiles schema, maps to atomic tables and proposes human-reviewed publication. |
| **Agent 2 — Research Analyst** | Plans analytical tasks, delegates data retrieval/SQL/Python checks, generates plots and returns evidence-linked answers. |
| **Access and audit** | Read-only analytical queries, sandboxed data ingestion, versioned writes, review gates and rollback. |
| **Evaluation** | Verified test questions, ingestion correctness, numerical faithfulness, security and runtime. |

