# Phase 05 — Agentic Analytics Platform

Expose research data, charts and forecasts through a governed dashboard and two tool-using agents.

## What belongs in this branch

| Workstream / artifact | What it contains |
| --- | --- |
| **Dashboard** | Fuel price history, tax split, oil/FX overlays, EV uptake, events, regional views and forecasts. |
| **Agent 1 — Dataset Curator** | Accepts a source URL, checks rights, collects data, profiles schema, maps to atomic tables and proposes human-reviewed publication. |
| **Agent 2 — Research Analyst** | Plans analytical tasks, delegates data retrieval/SQL/Python checks, generates plots and returns evidence-linked answers. |
| **Access and audit** | Read-only analytical queries, sandboxed data ingestion, versioned writes, review gates and rollback. |
| **Evaluation** | Verified test questions, ingestion correctness, numerical faithfulness, security and runtime. |

## Workflow

`Dashboard` → `Agent 1 — Dataset Curator` → `Agent 2 — Research Analyst` → `Access and audit` → `Evaluation`.

## Connection to the rest of the repository

Inputs: published atomic datasets and analytical views. Outputs: application code, tool interfaces, dashboards, agent evaluations and auditable interactions.

See [project navigation](../README.md) for the full six-phase hierarchy.
