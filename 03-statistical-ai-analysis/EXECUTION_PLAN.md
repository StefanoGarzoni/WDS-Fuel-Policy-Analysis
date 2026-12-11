# Four-day execution

11–15 Dec 2026; merge on 15 Dec (target colleague handoff 15:00, finish before agreed deadline). Market branch `phase3/market-policy`; colleague `phase3/colleague-demand-ev`. No merge to main until review. Shared global registers owned by Stefano.

| Date | Market | Colleague |
|---|---|---|
| 11–12 | A00/A01, start A02 | setup, panels, A04/A05.1 |
| 13 | A02/A03 | A05.2–5.5 |
| 14 | ML, robustness, P1 if feasible | ML and robustness |
| 15 | review, merge, A07 | handoff |

Prioritize a sound baseline for every P0 before extensions. Use local SQL read-only; extract once, reuse Parquet; keep raw caches outside Git. No additional DB build. Blocked coverage is an explicit result, not a reason to fabricate data.
