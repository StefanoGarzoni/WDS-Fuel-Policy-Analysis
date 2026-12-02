# MIMIT public charging price reports

**S09 · Analysis Ready (selected extraction scope).** [Certificate](CERTIFICATION.md).

[Category](../README.md) · [Official archive](https://osservaprezzi.mise.gov.it/garante-per-la-sorveglianza-dei-prezzi/monitoraggi-2/carburanti/approfondimenti-mensili-ricarica-elettrica-per-autovetture) · [Discrepancies](DISCREPANCIES.md)

## Scope

- 14/14 indexed monthly reports, August 2025–September 2026, 126 pages; observations November 2024–September 2026. Nine live PDFs; five Wayback captures of official URLs (identity against current server unverified). Original archive hashes and capture timestamps retained.
- 4,143 physical observations: 144 printed-text, 186 manually transcribed printed labels, 3,441 vector estimates, 372 raster estimates. Printed sample coverage may itself be approximate. No inferred first-publication dates, interpolation or source corrections.
- Pages 2 and 8: printed survey and headline values, all 14 reports. Pages 6 and 7: complete vector curves/bars, all 14 reports. Page 9: ten vector vintages. Pages 3–5: printed means and visually estimated min/max in August 2025 and September 2026 vintages (union covers 23 calendar months). Other raster vintages remain unextracted.

## Pipeline and data contract

`acquire_mimit_charging.py` → `recover_mimit_charging.py` → `normalize_mimit.py` → `run_mimit_sql_local.py`. PyMuPDF 1.26.7. [Manifest](processed/sql_candidate_manifest.json) · [QA](processed/qa_summary.json) · [Source inventory](processed/source_inventory.json) · [SQL evidence](processed/sql_integration_evidence.json) · [Independent review](processed/s09_review.json).

- Provenance: common `wds.source_snapshots`, `wds.mimit_charging_reports` (live/capture, original URL, archive, timestamps). Native `wds.mimit_charging_observations` stores physical locator, report and observation month, metric, class, operator group, tariff basis, unit, source token, decimal value, method, working digitization allowance and source coordinates. Italy only; survey groups overlap, not additive.
- [DDL 044](../../database/schema/044_mimit_charging.sql) provides exact-price (166), approximate-series (667), headline (70) and survey (74) views. Latest available edition per semantic key, printed text preferred to image label in same vintage. Exact-price and approximate views overlap; do not sum. PUN replicated in three chart series, not three independent observations.
- Approximate readings are not official exact values; allowances (EUR/kWh: vector price 0.003, vector stddev 0.001, raster extrema 0.02; EUR/100km: 0.05) are operational, not confidence intervals or empirically guaranteed error bounds. Cost per 100km divided by MASE self-service retail price yields a retrospective implied-consumption comparison, not an observed vehicle efficiency or proof of source equality.

## Replay

Keep both original archives locally (see manifest). From this directory, with the same Python environment:

```powershell
python normalize_mimit.py --inputs "$HOME\Downloads" --output "$HOME\Downloads\WDS_MIMIT_REPLAY"
python run_mimit_sql_local.py --data "$HOME\Downloads\WDS_MIMIT_REPLAY" --contract processed/sql_candidate_manifest.json --preflight-only
```

Real runner requires `--repo`, `--ddl`, `--evidence`; creates disposable SQL Server 2022 Developer, no persistent deployment. Full original/derived files stay local pending redistribution review. Post-S09 materiality review below explicitly defers repeated raster vintages without new target months; seek material new originals or structured sources.

**Archive and replay preservation:** [GitHub-first storage contract](../ARCHIVE.md) · [GitHub artifact manifest](processed/github_archive_manifest.json) · [Fresh retrieval evidence](../archive_retrieval_evidence.json). 9/9 additional pinned entries verified from a fresh GitHub clone or Release download on 2026-11-30. Local copies are caches/backup only. Original certified data scope unchanged; full normalization replay and integrated SQL audit remain separate gates.
Historical staging wrapper: [archived code](replay/history/run_handoff.ps1), retained for audit only; do not run on current main.

**Post-S09 P01–P05:** [audit and bounded final gate](gap-recovery/POST_S09_REVIEW_20261201.md). All 32 target monthly series cover 23 months; 36+4 repeated-vintage raster charts deferred with rationale. Fresh source refresh and conditional final SQL pending; baseline S09 unchanged.

**October 2026 candidate:** [P05 review](gap-recovery/OCTOBER_CANDIDATE_20261201.md). New official report verified; 45 selected positions, 32 series extend to 24 months, expected 4,188 facts / 15 snapshots. Two exact local replays PASS; real SQL and original archive publication pending. Baseline S09 unchanged.

**Current certified scope:** [post-S09 certificate](gap-recovery/CERTIFICATION_POST_S09.md): 4,188 facts, 15 report snapshots, 32 complete 24-month series. Frozen baseline preserved; additive October exports and proof linked in certificate.
