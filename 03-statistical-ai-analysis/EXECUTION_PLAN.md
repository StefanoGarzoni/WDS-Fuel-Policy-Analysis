# Four-day execution

11–15 Dec 2026; merge on 15 Dec (target colleague handoff 15:00, finish before agreed deadline). Market branch `phase3/market-policy`; colleague `phase3/colleague-demand-ev`. Common scaffold is published on main before branching; no unreviewed analysis results merged to main. Shared global registers owned by Stefano.

| Date | Market | Colleague |
|---|---|---|
| 11–12 | A00/A01, start A02 | setup, panels, A04/A05.1 |
| 13 | A02/A03 | A05.2–5.5 |
| 14 | ML, robustness, P1 if feasible | ML and robustness |
| 15 | review, merge, A07 | handoff |

Prioritize a sound baseline for every P0 before extensions. Use local SQL read-only; extract once, reuse Parquet; keep raw caches outside Git. No additional DB build. Blocked coverage is an explicit result, not a reason to fabricate data.

## Merge

Both branches start from the same structural commit. Colleague modifies only `colleague-common/`, `04-fuel-demand/`, `05-ev-adoption/`, `06-machine-learning/colleague/`; Stefano modifies market folders and global registers. Record local deviations in each analysis; global DECISIONS updated centrally. Before merge: check clean Git status, verify manifests and chart CSVs, review result claims, merge colleague branch, then A07 and final main review.

P3-S06 authorized after market handoff: A08.1–4 advanced discovery, review and publication before Phase 4 model development. Colleague audit and A07 remain separate.
