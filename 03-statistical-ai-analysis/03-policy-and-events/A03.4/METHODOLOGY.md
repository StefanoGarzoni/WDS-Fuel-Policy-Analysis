# A03.4 — Method

- **Question:** Comunicati NLP.
- **Data:** Official press.
- **Method:** Classi validate su campione; coverage dal 2022, no GDELT.
- **QA / limits:** Record actual grain, units, sample, exclusions, diagnostics and uncertainty; respect Analytical scope. No causal claim without identification.
- **Phase 2:** Estensione originale, nessuna replica diretta. [Synthesis](../../../02-literature-review/SYNTHESIS.md).
- **Deliverables:** CSV/Parquet, reproducible code, QA, manifest, figures and their source CSV.

Record deviations in local RESULTS or run manifest; update method before accepting results.

## P3-S05 planned implementation

Official-press S09 scope: unmodified items, adopted relevance_rules_v2 only, 1769 expected, 62 fuel/38 energy/1669 other. Rule-derived labels not human gold. Fixed TF-IDF word 1–2 grams plus balanced logistic, train before 2025 and test 2025–26, compare majority, macro/class F1 and confusion. Record source URLs, title, body hash, not full text. Stratified fixed-seed review sample, independent labels blank until reading. Monthly adopted-topic counts, boundary months flagged; no pre-source zero. No direct policy links or impact inferred from classifier.
