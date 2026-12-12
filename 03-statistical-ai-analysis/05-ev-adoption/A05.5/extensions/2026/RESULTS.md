Status: RUN_PASS (not REVIEWED)

# A05.5 2026 extension - RESULTS ([D], scenarios)
1. Question: how did the 2026 fuel price rise change the cost comparison?
2. Data: 2026-S1 semester; public tariffs 2025-01..2026-10 (22 months).
3. Method: as main.
4. Results (`outputs/cost_scenarios_extended.csv`, `public_charging_monthly_2025_2026.csv`):
   - 2026-S1: petrol 11.54 (1.775 EUR/l), diesel 10.49 (1.908 EUR/l), BEV home 5.66 (0.314 EUR/kWh) EUR/100 km; BEV minus petrol -5.88, minus diesel -4.84 (the largest diesel differential since 2022-S1).
   - Public charging vs fuel in Oct 2026 (petrol 13.12, diesel 12.36 EUR/100 km): AC 11.88 (-1.24 vs petrol, -0.48 vs diesel), DC 13.68 (+0.56, +1.32), HPC 14.94 (+1.82, +2.58). Public AC became cheaper than fuel in 2026 months as pump prices rose, while DC/HPC remain more expensive.
5. Meaning: fuel prices drive the change; electricity tariffs were nearly flat.
6. Limits: 2026 tariff labels from Sep 2026 are printed text (method flag in the CSV); fuel prices to Oct for public comparison, to Jun for the semester.
7. Literature: as main.
8. Links: `outputs/`, `figures/A05.5x26_fig01-02`, `scripts/run_a055_2026.py`.
