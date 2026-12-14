# A05.5 RESULTS - energy cost per 100 km ([D], scenarios)

## 1. Question
How does the energy cost of 100 km compare for petrol, diesel and BEV (home and public charging) in Italy?

## 2. Data and coverage
14 complete semesters 2019-S1..2025-S2 (fuel prices complete; Eurostat household electricity present for all 14); public tariffs 14 months (2024-11..2025-12).

## 3. Method
METHODOLOGY.md. Scenarios, not fleet averages, not TCO.

## 4. Results (`outputs/cost_scenarios.csv`, `break_even.csv`, `public_charging_monthly.csv`)
- 2025-S2: petrol 11.10 EUR/100 km (1.71 EUR/l), diesel 9.06 (1.65 EUR/l), BEV at home 5.34 (0.297 EUR/kWh). BEV minus petrol -5.76, minus diesel -3.72 EUR/100 km.
- Across 2019-2025 home-charging BEV was cheaper on energy cost in every semester: differential vs petrol from -4.80 (2022-S2) to -6.76 (2021-S2); vs diesel from -2.90 (2023-S1) to -4.41 (2022-S1). The 2022-23 electricity price rise narrowed the gap, the fuel price rise widened it.
- Break-even household electricity price 2025-S2: 0.617 EUR/kWh vs petrol, 0.503 vs diesel, against an actual 0.297 EUR/kWh (margin 0.32 and 0.21 EUR/kWh).
- Public charging (MIMIT mean pay-per-use, Dec 2025): AC 0.64, DC 0.77, HPC 0.85 EUR/kWh = 11.52, 13.86, 15.30 EUR/100 km, i.e. +0.49, +2.83, +4.27 EUR/100 km versus petrol (11.03) and +2.43, +4.77, +6.21 versus diesel (9.09). On public tariffs the BEV has no energy-cost advantage in 2025; only home charging does.
- Sensitivity (2025-S2 heat map): BEV (home) stays cheaper than petrol across the whole grid (5-8 L vs 15-23 kWh) (0 of 42 combinations favour petrol; `sensitivity_grid.csv`).

## 5. Economic meaning
The running-cost advantage of an EV depends on where it charges: large for domestic charging, absent for public AC/DC/HPC at 2025 tariffs. These are energy costs only: purchase price, maintenance, insurance, depreciation and real driving profiles are excluded.

## 6. Robustness and limits
Scenario parameters illustrative; electricity semester series step-wise (taxes included, one consumption band); MIMIT survey tariffs are manually transcribed labels (not transaction prices); public data only from Nov 2024; fuel prices are national averages.

## 7. Literature
ST026 stresses charging cost relevance for adoption; A05.5 supplies a descriptive cost comparison, no adoption link is estimated.

## 8. Links
`outputs/`, `figures/A05.5_fig01..04`, `scripts/`, `outputs/run_manifest.json`. 2026: `extensions/2026/RESULTS.md`.
