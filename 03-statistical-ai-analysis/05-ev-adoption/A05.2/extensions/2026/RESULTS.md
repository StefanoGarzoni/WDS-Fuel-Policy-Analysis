Status: RUN_PASS (not REVIEWED)

# A05.2 2026 extension - RESULTS ([A])
1. Question: does adding Jan-Oct 2026 (a period with a large diesel price rise) change the association between fuel prices and plug-in shares?
2. Data: Italy 94 months (N = 90 in the joint-lag model); panel 4 countries x 90 = 360 differenced observations; Oil Bulletin prices.
3. Method: METHODOLOGY.md.
4. Results (sum of lags 0-3, pp per +0.10 EUR/l; `outputs/main_vs_extended.csv`, `coefficients_panel_extended.csv`):
   - Italy BEV petrol: main +0.41 [-1.05, 1.87]; extended +0.34 [-0.95, 1.62]; extended excl. 2020 +0.03 [-0.72, 0.78]; 2022-2026 only +0.29 [-0.66, 1.24] (N = 54). BEV diesel: main +0.14 [-1.17, 1.46]; extended +0.02 [-1.03, 1.08]; 2022-2026 +0.03 [-0.57, 0.63].
   - Italy PHEV petrol: main -0.20 [-0.61, 0.21]; extended +0.08 [-0.35, 0.52]; PHEV diesel extended +0.08 [-0.21, 0.37].
   - Panel P1 (cluster by month), BEV petrol: 2019-2025 +0.52 [-0.57, 1.60]; extended +0.75 [-0.16, 1.66] (N = 360); 2022-2026 +1.00 [-0.13, 2.12]. BEV diesel: +0.11 -> +0.30 [-0.46, 1.05]. PHEV about 0 in all windows.
   - Panel P2 (month-year FE), BEV petrol: 2019-2025 +2.65 [-1.08, 6.38]; extended +2.17 [-0.64, 4.98]; BEV diesel +1.10 [-2.07, 4.28]; leave-one-out range for BEV petrol -0.25 [-1.75, 1.26] (no Germany) to +3.70 [-0.51, 7.90] (no Spain).
   - Italy levels BEV lag 0, extended: petrol -0.26 [-0.56, 0.04], diesel -0.15 [-0.38, 0.09].
5. Meaning: adding 2026 leaves Italy at zero; the panel P1 BEV-petrol point estimate rises a little (+0.75, lower bound -0.16), still not distinguishable from zero. No conclusion on causality.
6. Limits: ten extra months; the 2026 price shock is mostly diesel and strongly collinear with petrol; the four countries' shocks are common; panel inference is approximate.
7. Literature: ST026 studies the March-April 2026 oil shock on EU-27 with different design; our result is a descriptive extension, not a replication.
8. Links: `outputs/`, `figures/A05.2x26_fig01_main_vs_extended`, `scripts/run_a052_2026.py`, shared `../../../../colleague-common/queries/oil_bulletin_weekly.sql`.
