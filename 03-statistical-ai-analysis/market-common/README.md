# P3-S01 — Scientific foundation and market EDA

Run `python 03-statistical-ai-analysis/market-common/run_market.py --restore-work <accepted fixed-PC restore directory> --out <new external run directory>`. Install requirements in a separate Python 3.11 analysis environment. The runner creates a dedicated reader on first use (interactive secret, no logs) or uses the existing reader without reset. Source database is the previously certified fixed-PC restore; no data import or research-table mutation.

A00 caches national daily/weekly/monthly, native province monthly, region monthly, MASE, Oil Bulletin, Brent/ECB, events and provenance. Query SQL saved verbatim. Weekly brand peer comparison uses full study weeks only, known province and nonempty native labels, at least 30 eligible observations per screened brand-cell. Compare with remaining screened brands in same province/week/fuel/service; weight by own eligible count. Rank top 12 by eligible counts over screened cells, not sales. A01.1–5 export chart CSV, PNG/SVG, data and QA. Partial failures are recorded independently; output ZIP outside Git. Results remain unreviewed until actual run acceptance.

R2 recovery: R1 stopped before extraction after reader-password confirmation. Exact cause unknown because the previous wrapper masked it. Local password validation now retries; reader setup emits stage and SQLSTATE/native error numbers only, with cleanup status. No password reset of existing principals. Reuse existing analysis environment. Runtime retest required.

P3-S01 R2 completed in 85.955 s: A00 + five A01 runs PASS, 26 PNG/SVG/CSV triples, 150 files, manifest SHA and OPT07B moment reconciliation verified. [Review](evidence/p3_s01_r2_review.json). R2 password retries observed; reader successfully created. Import accepted archive with `archive_s01.py` before committing results. A02 uses the accepted ZIP directly; no SQL re-extraction.

P3-S02B: run `python run_extension_2026.py --s01 <accepted ZIP> --s02 <accepted ZIP> --restore-work <fixed PC restore> --out <new external folder>`. Uses existing analysis environment and permanent reader only. No package installation or core reruns; output separate. `archive_s02.py` imports reviewed baseline artifacts first.

P3-S02B R1 stopped before extraction on SQL authentication 28000/18456; baseline A02 artifacts already published. R2 allows up to three interactive login attempts; rerun extension only. If all fail, inspect login state separately; do not reset existing credentials automatically.

P3-S02B R3: pass `--recovery <R2 evidence ZIP>` in addition to original arguments. Reuses pinned daily/monthly extracts; only brand and lineage queries remain. R2 missing-calendar evidence documented, no re-extraction or credential reset.

P3-S02B R3 complete and reviewed. Import exact accepted artifact bytes with `archive_s02b.py --archive <R3 ZIP>` before publishing. A03 reuses S01 and R3 evidence without SQL extraction.

P3-S03: `python run_policy_events.py --s01 <accepted S01 ZIP> --s02b <accepted R3 ZIP> --out <new external directory>`. No SQL or dependency changes. A03.1 daily Italian responses; A03.2 weekly pairwise European contrasts; A03.3 monthly event-feature associations. Baseline only; scientific interpretation after runtime.

P3-S03 reviewed; import with `archive_s03.py --archive <S03 ZIP>`. No SQL required for ML on accepted panels.

P3-S04 uses accepted S02B and S03 archives, requires `requirements-ml.txt` only, no SQL. `python run_price_ml.py --s02b <ZIP> --s03 <ZIP> --out <new external directory>`. Models selected via expanding yearly validation, test isolated; exact grouped Shapley, ablation, circular shifts. Runtime pending.

P3-S04 runtime/review PASS; import exact 64 artifacts with `archive_s04.py --archive <S04 ZIP>`. A03 artifacts published in 360ff9f. All 13 priority analysis baselines reviewed; remaining original P1 and identification/robustness extensions not claimed complete.

P3-S05: `python run_market_extensions.py --s01 <ZIP> --s03 <ZIP> --s04 <ZIP> --restore-work <certified restore> --out <new external folder>`. Two offline policy sensitivities, then three targeted read-only extracts for refined quotes, OPEC decisions and certified press. Reuse ML dependencies and permanent reader; no SA or DB writes. Exact S04 artifact publication first. Runtime pending.

P3-S05 runtime/review PASS; import exact 85 files with `archive_s05.py --archive <S05 ZIP>`. S04 published in b190603. Market scoped results 15/15 reviewed; see `MARKET_HANDOFF.md` for freeze/merge limits.

Final mechanical gate: `verify_market_handoff.py --downloads <Downloads> --ref origin/phase3/market-policy` checks all six archives, local bytes and committed blob IDs. Run after S05 commit/push/fetch; no SQL or dependencies beyond Python standard library.

Market final mechanical gate PASS at 2e21704 (owner exit 0, remote head confirmed). All six archives published and verified. See `evidence/market_handoff_receipt.json`; no further market execution required for scoped handoff.

P3-S06: fetch colleague branch objects (no checkout/merge), then `python run_advanced_discovery.py --s01 <accepted ZIP> --s03 <accepted ZIP> --restore-work <certified restore> --out <new external directory>`. Existing environment only. Three offline analyses and one targeted SQL read. Runtime pending.

S06 review PASS. `archive_s06.py --archive <S06 evidence ZIP>` publishes exact 85 files; original six archives untouched. Phase 4 protocol separate from S06.
