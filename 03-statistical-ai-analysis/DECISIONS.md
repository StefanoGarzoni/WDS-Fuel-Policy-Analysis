# Decision log

| Date / ID | Choice | Reason / consequence |
|---|---|---|
| 2026-12-11 P3-D01 | Separate market/colleague branches and per-analysis standard | Parallel work; merge after review. |
| P3-D02 | 2019–2025 primary; historical/2026 extensions labelled | Comparable study period; partial 2026 excluded from annual comparisons. |
| P3-D03 | Exact eligible MIMIT moments; native brand, region V1; service modes separate | No volume weights, historical province boundaries not harmonized; no pooled unknown fuels. |
| P3-D04 | MASE and Oil Bulletin stay separate; same-month joins explanatory | Different source methods; no real-time availability assumption. |
| P3-D05 | Brand comparison top 12 by observations; within matched province/week/fuel/mode peer groups | Descriptive comparison, not market shares or causal brand effects. Minimum 30 observations per cell; peer group at least two brands. |
| P3-D06 | Store plotted values + QA + hashes; concise Markdown | Reproducible dashboard and report, no repeated prose. |
| P3-D07 | Shared scaffold on main before separate implementations | Both branches have identical paths and standards; no duplicate global edits. |
| P3-D08 | A00 extracts shared market series once, with exact daily/monthly reconciliation and explicit partial-week flags | Reuse for A02/A03 without rebuilding DB. |
| P3-D09 | Brand peer comparison excludes own brand and uses screened same-cell peers | Descriptive within-cell contrasts; selection and coverage reported. |
| P3-D10 | Annual MIMIT means observation-weighted, MASE/Oil Bulletin equal reported months/weeks | Source estimands differ; compare only with clear denominator. |
| P3-D11 | Reader setup R2: stage-specific redacted SQL diagnostics and local password retries | Avoid needless repeated setup; never log secrets or reset existing reader. |
| P3-D12 | Accept A01 descriptive outputs; retain nine missing Oil Bulletin Mondays and native label limitations | No imputation, no volume weighting, no causal inference. |
| P3-D13 | A02 baseline distributed-lag log differences with HAC, weekly oil/FX from preceding completed calendar week | No artificial bridging of missing weeks, no long-run interpretation without cointegration. |
| P3-D14 | Archive import verifies all file hashes and never overwrites different artifacts | Exact owner outputs preserved; no duplicated ZIP in Git. |
| P3-D15 | A02 baseline reviewed; residual dependence and finite slope limits retained | Dynamic robustness required before stronger inference. |
| P3-D16 | Include 2026 as explicit source-specific extension, matched YTD comparisons | Preserve core figures and avoid partial-year bias; no new DB build. |
| P3-D17 | 2026 extension uses matched common months/weeks, pooled brand ranking and exact moment reconciliation | Compare like periods; report unmatched keys and source-specific coverage. |
| P3-D18 | Calendar-slot HAC plus ADL(1) on same complete cases; exploratory stationarity/cointegration diagnostics | Address baseline weekly residual dependence and gaps; conditional slopes are not causal or long-run elasticities. |
| P3-D19 | Separate immutable extension manifests under each analysis; use permanent reader without SA | No overwritten core evidence, no DB writes, no redundant imports. |
| P3-D20 | Retain separate Brent USD/FX and Brent EUR robust specifications | Extend all baseline determinant specifications, not just crude in euros; synthetic HAC and week checks pass. |
| P3-D21 | Retry existing reader credentials at most three times on 28000/18456 | Preserve least privilege; no reset or SA access. R1 stopped before extraction, baseline artifact push passed. |
| P3-D22 | R2 reader PASS; MIMIT lacks 11 Jan 2025 and 5 Sep 2026 in comparable national extracts | Preserve observed-month estimates and explicit 271 common month-day sensitivity; no imputation. |
| P3-D23 | Brand comparison restricts to 36 common complete ISO weeks (2–39 excluding 2 and 36) | Avoid incomplete-week comparisons; keep pooled top-12 rule. |
| P3-D24 | Reuse pinned R2 extracts; validate exact 8 moments by month/fuel/mode and live lineage | No repeated daily/monthly SQL scans; retain original inputs, QA and query bytes. |
| P3-D25 | Accept R3 extension descriptive and associative findings | Matched calendar sensitivity supports price result; ADL improves lag-one residual diagnostic; nominal asymmetry exploratory, no causal or long-run claim. |
| P3-D26 | Use certified Italian cut dates and explicitly sourced Phase 2 reference amounts; separate daily raw response from identification | No causal claim from pre/post, no exact legal-rate reconstruction. |
| P3-D27 | Compare published gross/net weekly prices with strict post Monday, overlap flags and pretrend slopes | Controls not certified untreated; no mechanical Spanish subsidy adjustment, no synthetic claim. |
| P3-D28 | Sanctions/OPEC baseline monthly first-publication features, same/prior month, calendar HAC | Respect knowledge timing; no causal or daily event-level claim. |
| P3-D29 | A03 baseline accepted only as descriptive/associative; preserve control overlap and null event effects | No causal identification or replication claim. |
| P3-D30 | ML fixed chronological split, training/validation-only tuning, identical complete cases per series | Fair holdout comparison; explanatory nowcast not Phase 4 forecast. |
| P3-D31 | Exact finite-background grouped Shapley + same-config ablation + circular group shifts | Interpret held-out model dependence; no individual conditional/causal attribution, no extra SHAP dependency. |
| P3-D32 | Accept S04 retrospective holdout benchmark and grouped XAI, without reselecting models on test | Oil importance robust across model-specific ablations; event-count result limited to measured features. No operational forecasting or causal claim. |
| P3-D33 | Refined quotes modeled separately, margins descriptive, native dimensions and conflicts retained | Avoid circular margin predictor and incompatible unit conversions; no supply regression in targeted block. |
| P3-D34 | Daily/weekly policy alternative windows, accounting and pretrend sensitivity | Quantify design dependence, not causal pass-through. |
| P3-D35 | OPEC next-day availability and nonoverlapping quote windows | No inferred trading date or surprise; preserve mixed/overlap exclusions. |
| P3-D36 | Press NLP benchmark against certified adopted rule labels with held-out period and explicit review sample | Rule agreement is not human semantic ground truth; no raw body duplication. |
| P3-D37 | Accept S05 scoped results, including unsuccessful identification/rare-class outcomes | Retain source conflicts, sensitivity, OPEC outlier and rule-label limits; no causal claims. |
| P3-D38 | Market baseline and targeted P1 complete; freeze after artifact import, independent press review remains explicit | Prioritize joint synthesis and selected evidence over multiplying specifications. No merge before colleague review. |
| P3-D39 | Accept final market artifact handoff and freeze scoped execution | Owner gate PASS, remote head confirmed; 610 evidence files verified. Joint synthesis remains open; no new model required. |
| P3-D40 | Reopen market work only for four high-value cross-domain extensions; preserve reviewed 15-analysis handoff | No destructive rewrite or merge. Pin colleague inputs, verify source and price overlap. |
| P3-D41 | Core-fit clustering, anomaly detection and fixed lagged-model comparisons | Modest monthly sample; exploratory and retrospective, no deep learning or causal inference. |
| P3-D42 | Supply original source vintage and matched-sample incremental models; convex donor sensitivity | No stock/import aggregation, no untreated donor assumption or fiscal causal claim. |
| P3-D43 | Check cluster sensitivity to COVID exclusion and equal block weighting | Avoid overstating regimes driven by one unusual year or duplicated feature families. |
| P3-D44 | Accept all four advanced discovery scoped results, including null stable-link gate | Keep 2026 preliminary demand flag, no causal or forecast claims; preserve donor sensitivity and stock endogeneity limits. |
| P3-D45 | Integrate demand, mobility and market evidence in [A07](07-scientific-synthesis/RESULTS.md) at the source review level. | Execution checks establish file integrity only. Keep the partial Ecobonus design, missing regional sample and uneven 2026 coverage explicit. |
| P3-D46 | Accept the [reviewed findings](07-scientific-synthesis/REVIEW.md) for A04.1–3, A05.1–6 and A06.1–2. Supersedes the coverage limits recorded in D45. | All 20 regions observed through 2025. Interpret the 2020 balance at the documented cutoff. Q2 2026 charging sensitivity is provisional. No individual or policy effect is identified. |
