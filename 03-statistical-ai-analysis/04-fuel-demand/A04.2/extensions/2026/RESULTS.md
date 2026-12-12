Status: RUN_PASS (not REVIEWED)

# A04.2 2026 extension - RESULTS ([A], preliminary 2026 consumption)

1. Question: does adding Jan-Oct 2026 change the elasticity estimates?
2. Data: 94 months (2019-01..2026-10); 2026 = preliminary series; N differenced = 89.
3. Method: METHODOLOGY.md.
4. Results (`outputs/main_vs_extended.csv`, `elasticities_extended.csv`), sum of price terms in M2c:
   - Main 2019-2025: petrol +0.66 [-1.73, 3.06], diesel +0.58 [-0.91, 2.06].
   - Extended to 2026-10: petrol +0.26 [-2.00, 2.52] (N = 89), diesel +0.44 [-0.88, 1.75]. Levels: +0.88 [0.14, 1.63] / +0.48 [0.08, 0.88].
   - Extended excluding 2020: petrol -0.16 [-0.69, 0.37] (N = 77), diesel -0.14 [-0.57, 0.29].
   - Exploratory 2022-01..2026-10 only (N = 53): petrol -0.60 [-1.05, -0.16], diesel -0.54 [-0.95, -0.14]; contemporaneous beta0 -0.34 [-0.63, -0.06] petrol, -0.24 [-0.53, 0.04] diesel. This is the only window with a negative interval; it matches the ST016/ST050 order of magnitude (-0.2 to -0.3 impact, larger cumulative) but is post-hoc and based on 53 months.
5. Meaning: with the pandemic removed or diluted, the response looks negative in the post-2022 period and about zero in 2021-2025/2020-excluded samples; the sign is not stable across windows.
6. Limits: preliminary 2026 data; cross-vintage level dummy; only 10 new months; sub-window selected after the main run.
7. Literature: as in the main RESULTS (benchmarks only).
8. Links: `outputs/`, `figures/A04.2x26_fig01_main_vs_extended`, `scripts/run_a042_2026.py`, `outputs/run_manifest.json`.
