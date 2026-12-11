Status: RUN_PASS (not REVIEWED)

# A06.1 2026 extension - RESULTS ([A], separate evaluation)
1. Question: do the frozen models and baselines behave the same in Jan-Oct 2026?
2. Data: BEV panel 40 rows; petrol/diesel 9 months each.
3. Method: METHODOLOGY.md.
4. Results (`outputs/metrics_2026.csv`), MAE (skill vs naive):
   - BEV share change (pp, n = 40): naive 1.788; seasonal naive 1.447 (+0.19); Ridge 1.707 (+0.05); HistGB 2.059 (-0.15).
   - Petrol (%, n = 9): naive 6.74; seasonal naive 3.44 (+0.49); Ridge 5.73 (+0.15); HistGB 8.10 (-0.20).
   - Diesel (%, n = 9): naive 5.81; seasonal naive 5.67 (+0.02); Ridge 5.70 (+0.02); HistGB 7.88 (-0.36).
5. Meaning: the 2024-2025 conclusion holds: the seasonal baseline is the best or tied-best, models do not add robust value; the BEV Ridge advantage of the test period (+11%) shrinks to +5% in 2026 and the seasonal naive is better (+19%).
6. Limits: 9-40 observations; preliminary demand data.
7. Literature: none.
8. Links: `outputs/`, `figures/A06.1x26_fig01_metrics_2026`, `scripts/run_a061_2026.py`.
