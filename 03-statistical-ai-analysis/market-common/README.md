# P3-S01 — Scientific foundation and market EDA

Run `python 03-statistical-ai-analysis/market-common/run_market.py --restore-work <accepted analytical restore directory> --out <new external run directory>`. Install requirements in a separate Python 3.11 analysis environment. The runner creates a dedicated reader on first use (interactive secret, no logs) or uses the existing reader without reset. Source database is the previously certified analytical restore; no data import or research-table mutation.

A00 caches national daily/weekly/monthly, native province monthly, region monthly, MASE, Oil Bulletin, Brent/ECB, events and provenance. Query SQL saved verbatim. Weekly brand peer comparison uses full study weeks only, known province and nonempty native labels, at least 30 eligible observations per screened brand-cell. Compare with remaining screened brands in same province/week/fuel/service; weight by own eligible count. Rank top 12 by eligible counts over screened cells, not sales. A01.1–5 export chart CSV, PNG/SVG, data and QA. Partial failures are recorded independently; output ZIP outside Git.

P3-S02B: run `python run_extension_2026.py --s01 <accepted ZIP> --s02 <accepted ZIP> --restore-work <analytical restore> --out <new external folder>`. Uses existing analysis environment and permanent reader only. No package installation or core reruns; output separate. `archive_s02.py` imports reviewed baseline artifacts first.

P3-S02B R3: pass `--recovery <R2 evidence ZIP>` in addition to original arguments. Reuses pinned daily/monthly extracts; only brand and lineage queries remain. R2 missing-calendar evidence documented, no re-extraction or credential reset.

P3-S03: `python run_policy_events.py --s01 <accepted S01 ZIP> --s02b <accepted R3 ZIP> --out <new external directory>`. No SQL or dependency changes. A03.1 daily Italian responses; A03.2 weekly pairwise European contrasts; A03.3 monthly event-feature associations. Baseline only; scientific interpretation after runtime.

P3-S04 uses accepted S02B and S03 archives, requires `requirements-ml.txt` only, no SQL. `python run_price_ml.py --s02b <ZIP> --s03 <ZIP> --out <new external directory>`. Models selected via expanding yearly validation, test isolated; exact grouped Shapley, ablation, circular shifts.

P3-S05: `python run_market_extensions.py --s01 <ZIP> --s03 <ZIP> --s04 <ZIP> --restore-work <certified restore> --out <new external folder>`. Two offline policy sensitivities, then three targeted read-only extracts for refined quotes, OPEC decisions and certified press. Reuse ML dependencies and permanent reader; no SA or DB writes.

P3-S06: ensure the pinned mobility panel commit is available locally, then `python run_advanced_discovery.py --s01 <accepted ZIP> --s03 <accepted ZIP> --restore-work <certified restore> --out <new external directory>`. Existing environment only. Three offline analyses and one targeted SQL read.

[Results and review status](../RESULTS.md) · [Verification](../MARKET_HANDOFF.md)
