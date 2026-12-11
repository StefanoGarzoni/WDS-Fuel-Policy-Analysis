# Output contract

Each analysis: `README.md` (command), `METHODOLOGY.md` (short question/data/method/assumptions), `queries/`, `scripts/`, optional `notebooks/`, `outputs/` (CSV/Parquet, `qa.json`, `run_manifest.json`, `chart_data/`), `figures/`, `RESULTS.md` (2–5 measured findings, meaning, limits, literature, links). Shared queries/scripts may be linked rather than copied. Empty standard directories contain `.gitkeep`; remove it when real artifacts are added. Each workstream owns its local result files; global registers are updated centrally at review/merge. Global design/results are concise indexes, not duplicate reports.

Each figure has a same-ID CSV of plotted values and units/source; PNG 250 dpi plus SVG. CSV UTF-8, ISO dates, decimal point, missing blank. Parquet for reusable panels. Manifest: code commit, backup hash, grain/keys/filters, source vintage, sample/exclusions, packages, time, seed if relevant, SHA-256. No credentials, backups or large caches in Git; >50 MB private asset by agreement. Claims require QA and provenance; do not overwrite raw sources.

Coefficient CSV: analysis_id, model_id, target, term, estimate, std_error, ci_low, ci_high, p_value, n_obs, unit, window, method, status. Keep non-identified causal claims out. Record each significant decision in `DECISIONS.md` and each run in the manifests; only accepted findings enter global RESULTS.

## Status and merge

`PLANNED → IMPLEMENTED → RUN_PASS → REVIEWED` or `BLOCKED` / `PARTIAL`. A successful script run is not automatic scientific acceptance. Record failed runs and reason; preserve accepted evidence. `outputs/chart_data/<figure_id>.csv` matches the plotted values (including filter, grain, source and units). Keep each plot ID unique across analyses. `run_manifest.json` lists relative artifact paths with hashes (exclude itself). Shared utilities may live in the workstream common folder.
