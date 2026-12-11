Status: RUN_PASS (not REVIEWED); preliminary 2026 demand

# A04.1 2026 extension - RESULTS ([D], preliminary data)

1. Question: how do Jan-Oct 2026 consumption levels compare with the same months of previous years?
2. Data: preliminary monthly workbook Jan-Oct 2026 (10 months x 2 fuels) vs definitive Jan-Oct 2019-2025.
3. Method: equal-period totals, YoY and index (2019 = 100, same months); see METHODOLOGY.md.
4. Results (`outputs/equal_period_comparison.csv`, `monthly_yoy_2026.csv`):
   - Petrol Jan-Oct 2026: 7.86 Mt, +4.8% vs Jan-Oct 2025 (7.50 Mt), index 127.3 (2019 = 100); 2025 was +3.9%.
   - Diesel Jan-Oct 2026: 18.46 Mt, -5.2% vs Jan-Oct 2025 (19.46 Mt), index 92.4: the largest diesel decline outside 2020. Monthly YoY ranges from -0.3% (Aug) to -11.2% (Oct); May, Jul, Sep and Oct are the weakest (-7.5% to -11.2%).
   - Consumption-weighted MASE retail price Jan-Oct 2026: diesel 2.01 EUR/l (+0.36 vs 2025), petrol 1.87 EUR/l (+0.14). Diesel fell as its price rose strongly; petrol kept growing despite +0.14 EUR/l: no stable price-quantity relation visible in levels.
5. Meaning: 2026 continues the petrol/diesel divergence of 2021-2025 and adds a diesel price shock; association only.
6. Limits: preliminary series can be revised; the 2025 comparison crosses vintages (definitive vs preliminary); scale consistency was checked (no unit break: ratios 1.048 petrol, 0.948 diesel).
7. Literature: no study comparison for 2026 (ST016 sample ends 2020).
8. Links: `outputs/`, `figures/A04.1x26_fig01..02`, `scripts/run_a041_2026.py`, `outputs/run_manifest.json`.
