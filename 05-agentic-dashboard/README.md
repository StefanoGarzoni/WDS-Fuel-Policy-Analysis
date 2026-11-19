# Phase 05 — Agentic Analytics Platform (Optional Expansion)

**Objective:** expose validated data through a dashboard and two bounded, auditable agent workflows. This phase is optional and not required for the core university report.

### Dashboard
Fuel-price timeline, tax components, Brent/FX overlays, policy events, EV registrations, charging infrastructure, EU benchmark, forecasting backtests and source provenance.

### Agent 1 — Dataset Discovery & Curated Ingestion
The user submits a URL or dataset reference. The agent:
1. Identifies original institution, license, file/API format, coverage and metadata.
2. Retrieves permitted data in a sandbox (or flags legal/access limits); never executes untrusted downloaded code.
3. Profiles fields and values; proposes source-to-canonical schema mappings and source-specific unique keys.
4. Validates units, quality, overlaps, duplicates, time frequency and atomicity.
5. Presents a preview, quality report, source citations and an **approval gate**.
6. On approval, atomically publishes a versioned normalized dataset with rollback and audit trail.

**Key invariant:** agent-created data never silently replaces validated facts.

### Agent 2 — Analytical Research Assistant
A natural-language research question is decomposed by a planner into data retrieval, SQL/statistical computation and verification. Specialized tools or logical subagents retrieve source-backed observations, run read-only SQL/Python, validate results, build graphics and report assumptions/uncertainty with citations. Start with one tool-using agent; split into multiple processes only if benchmarks justify it.

### Evaluation
Agent 1: schema mapping accuracy, ingestion acceptance/rollback, duplicate detection, data rights and human correction rate. Agent 2: gold-question numerical accuracy, faithfulness, reproducibility, unsupported causal assertions, latency and cost. Compare with simpler non-agent workflows.

### Deliverables
Optional working UI, service architecture, permission model, controlled data publication, evaluation set and user documentation.

### Completion criteria
No silent data corruption, source-less claims or unrestricted execution. All new data and derived results can be traced and reviewed.
