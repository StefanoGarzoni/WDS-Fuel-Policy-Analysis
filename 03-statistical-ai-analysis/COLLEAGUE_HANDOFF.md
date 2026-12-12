# Phase 3 colleague workstream - handoff (A04 fuel demand, A05 EV adoption, A06 interpretive ML)

Branch `phase3/colleague-demand-ev`, base commit `5ce2bd944d48591949607bb766cabeb0714247a3`, certified backup SHA-256 `c99e4b9c40880527672db86fe2a6bcccbca91ccbc955f7f2717287a3505993d1` (independent restore PASS, `colleague-common/setup_receipt.json`). Nothing is committed yet. Main period Italy 2019-2025 (DE/FR/ES only where data exist); 2026 only as separate extensions in `extensions/2026/` of each analysis. All estimates are associative [A] or descriptive [D]; none is causal. Null and uncertain results are reported as such.

## 1. Status per ID
Vocabulary of `OUTPUT_CONTRACT.md`: PLANNED -> IMPLEMENTED -> RUN_PASS -> REVIEWED, or BLOCKED / PARTIAL. A successful run is not scientific acceptance: nothing is REVIEWED (only the project owner sets that).

| ID | Status (main 2019-2025) | 2026 extension (Jan-Oct, equal months) |
|---|---|---|
| Common panels + QA | RUN_PASS (`colleague-common/`; now includes EU Oil Bulletin prices for ITA/DEU/FRA/ESP) | RUN_PASS (`*_2026.parquet`, `coverage_2026.csv`) |
| A04.1 consumption evolution | RUN_PASS | RUN_PASS (preliminary 2026 demand) |
| A04.2 price elasticity | RUN_PASS (result: not distinguishable from zero) | RUN_PASS |
| A04.3 excise vs market (P1) | RUN_PASS (associative; market and excise components not distinguishable from zero or from each other; excise identified from 6 months) | RUN_PASS (89 obs; more excise changes in 2026; same conclusion) |
| A05.1 BEV/PHEV IT vs DE/FR/ES | RUN_PASS | RUN_PASS |
| A05.2 fuel price vs EV share | RUN_PASS: Italy baseline plus 4-country panel (EU Oil Bulletin prices, country FE, month-year FE, leave-one-country-out); result null/uncertain | RUN_PASS (Italy and panel, Jan-Oct 2026) |
| A05.3 Ecobonus event study | PARTIAL (3 events, descriptive; booking opening dates added from external sources; 2020 and 2022 exhaustion dates still missing) | PARTIAL (ECO2024 persistence to Oct 2026; no new M1 event in 2026) |
| A05.4 charging vs adoption | RUN_PASS (quarterly 2020Q1-2025Q4) | BLOCKED (EAFO 2026 flagged partial/unverified) |
| A05.5 cost per 100 km | RUN_PASS | RUN_PASS (2026-S1 + public tariffs to Oct 2026; 2026-S2 has no electricity value) |
| A05.6 regional (P1) | BLOCKED (coverage audit only: no regional BEV stock/registrations and no regional income in the DB; see `A05.6/outputs/coverage.csv`) | BLOCKED (same) |
| A06.1 baseline vs Ridge vs HistGB | RUN_PASS (re-run with Oil Bulletin features for all four countries; frozen test 2024-2025 scored once) | RUN_PASS (separate evaluation of frozen models) |
| A06.2 ablation/interpretation | RUN_PASS (ablation, permutation importance, Ridge coefficients, PD and SHAP run on the re-run features) | PLANNED (not run: no 2026 interpretation re-run) |
| mobility_region_annual (P1 panel) | PLANNED (not run: time; no file created) | - |

## 2. Main numeric findings (see each RESULTS.md)

1. [D] Consumption 2019 -> 2025: diesel 23.80 -> 23.26 Mt (-2.3%), petrol 7.34 -> 8.94 Mt (+21.8%); 2020 fell -16.2% (diesel) and -21.2% (petrol); petrol share of petrol+diesel tonnes 23.6% -> 27.8%. July peak / April trough in both fuels (A04.1).
2. [A] Price elasticity of consumption, differenced model with HAC 3: sum of price terms +0.66 (95% CI -1.73 to 3.06) petrol and +0.58 (-0.91 to 2.06) diesel, 2019-2025; about zero when Mar-Dec 2020 is excluded (-0.09 [-0.64, 0.46]; -0.00 [-0.46, 0.46]). No negative response can be claimed; ST016/ST050 values (-0.2 to -0.3) are inside the intervals but so are zero and positive values (A04.2). Exploratory 2022-01..2026-10 window: -0.60 [-1.05, -0.16] petrol, -0.54 [-0.95, -0.14] diesel (post-hoc, N = 53).
3. [D] Italy BEV share of new registrations 0.55% (2019) -> 6.17% (2025), PHEV 0.36% -> 6.46%, BEV+PHEV 12.63%; Germany 29.97%, France 26.49%, Spain 19.30% in 2025. Italy BEV gap vs DEU -12.9 pp, vs FRA -13.7 pp, vs ESP -2.6 pp in 2025 (A05.1). Ember Italy counts are identical to UNRAE in every month (not independent).
4. [D] 2026 Jan-Oct: Italy BEV 7.80%, PHEV 10.08% (BEV +2.61 pp vs Jan-Oct 2025) but gap vs Germany widened to -20.4 pp and vs France to -24.5 pp (A05.1 ext).
5. [D] 2026 Jan-Oct consumption (preliminary): diesel -5.2% and petrol +4.8% vs Jan-Oct 2025 (A04.1 ext).
6. [A] Fuel price changes (EU Oil Bulletin, with tax) vs BEV share changes, sum of lags 0-3, pp per +0.10 EUR/l: Italy +0.41 (CI -1.05 to 1.87) petrol, +0.14 (-1.17 to 1.46) diesel (N = 80); 4-country panel with country FE + month-of-year +0.52 (-0.57 to 1.60) petrol, +0.11 (-0.92 to 1.14) diesel (N = 320); with month-year FE +2.65 (-1.09 to 6.38) and +1.15 (-2.72 to 5.01), unstable in leave-one-country-out (-0.42 to +5.13 pp petrol). Italy lag correlations |r| <= 0.13. Null/uncertain, not evidence of absence (A05.2).
7. [D] Ecobonus events: no clear jump in the first six months after ECO2020/2022/2024 changes (BEV share YoY change post-pre: -0.96, -2.64, +0.47 pp); after ECO2024 the plug-in share rises later (+1.7 pp at +7..+12 months, +3.5 pp at +19..+24), not attributable (A05.3).
8. [A] Charging: public points ITA +809% (7.7k -> 70.0k, 2020Q1-2025Q4), DC share 1% -> 21%; quarterly growth of points is not associated with BEV share changes (panel -0.17 pp per +10% points, CI [-0.45, 0.10]) (A05.4).
9. [D] Energy cost 2025-S2: petrol 11.10, diesel 9.06, BEV at home 5.34 EUR/100 km; break-even household price 0.62 EUR/kWh (petrol) vs actual 0.30; public charging DC/HPC more expensive than petrol in 2025 (+2.8, +4.3 EUR/100 km), AC about equal (+0.5); in Oct 2026 public AC is cheaper than fuel (-1.2) (A05.5).
10. [A] ML: Ridge improves BEV-share-change MAE by 11% over the naive baseline on the frozen test (1.33 vs 1.49 pp; with four-country Oil Bulletin price features); HistGB is worse (-16%); for consumption the seasonal naive beats all models; ablation shows no robust gain from price/charging/policy features except diesel prices in a tree model (A06).

## 3. Best figures
`04-fuel-demand/A04.1/figures/A04.1_fig01_monthly_trends`, `A04.1_fig03_yoy_heatmap`; `A04.2/figures/A04.2_fig01_coefficient_plot`, `A04.2_fig02_dynamic_response`; `A05.1/figures/A05.1_fig01_bev_phev_share`, `A05.1_fig03_annual_shares`; `A05.2/figures/A05.2_fig01_prices_and_shares`; `A05.3/figures/A05.3_fig02_event_plot_yoy_pp`; `A05.4/figures/A05.4_fig01_points_and_bev_share`; `A05.5/figures/A05.5_fig01_cost_per_100km`, `A05.5_fig04_sensitivity_heatmap`; `A06.1/figures/A06.1_fig01_test_metrics`; `A06.2/figures/A06.2_fig01_ablation`; `colleague-common/figures/coverage_heatmap`. 55 figures in total (PNG 250 dpi + SVG, plotted data in `outputs/chart_data/`).

## 4. Literature comparison (from the study records)
- ST016 (BVAR Italy 2002-2020, impact -0.22 to -0.31): benchmark; our monthly 2019-2025 aggregate estimates are imprecise and not negative.
- ST007 (household pseudo-panel 1997-2019, oil-price elasticity -0.073 / -0.143, excise -0.826 / -0.601) and ST050 (France bank data, IV -0.31): benchmarks, different data and identification; A04.3 (tax vs market) was run and is also inconclusive.
- ST026 (EU-27, March-April 2026 oil shock, BEV registrations +14-22%): different design/window; our Italy and four-country extensions (Jan-Oct 2026, Oil Bulletin prices) find no robust price-share association; Italy's gap widens in 2026 (A05.1/A05.2).
- ST036/ST030/ST044 (incentives): benchmarks only; our event windows do not detect an immediate jump; no causal replication.
- ST048 (Germany, charging abundance in kW) and ST030 (charging coefficients near zero): consistent with our null on point counts; kW not used.
- ST011 (PCA/k-means regional BEV adoption): A05.6 blocked by missing regional data.

## 5. Limits
- Fuel prices: the EU Oil Bulletin gives harmonised weekly ITA/DEU/FRA/ESP prices (28 country-months have only 3 weekly observations); the four-country panel has few independent units (common price shocks, country-specific incentives omitted) so intervals are approximate. MASE exists for Italy only and is a sensitivity.
- No Cat4 activity/traffic/HICP controls were selected (packed series): A04.2/A05.2 omit activity as a control.
- 2026 consumption is the preliminary workbook (revisable; compared across vintages); 2026 EAFO excluded; electricity 2026-S1 only; Ember Italy has November 2026 but DE/FR/ES stop in October, so every extension uses Jan-Oct.
- Ecobonus booking dates are not in the DB: openings and the 2024 exhaustion come from external sources (`A05.3/inputs/`), 2020 and 2022 exhaustion are missing; the 2019 event was dropped (only two pre-months); events overlap other determinants.
- EAFO stock declines in the source (ITA 2022Q1, ESP three, DEU 2024Q3) are kept and flagged.
- ML: two validation folds, 59 training rows per fuel; observed-lag protocol, not a forecast.
- A05.6 is BLOCKED by missing regional data (not time); the regional panel is PLANNED (not built); SHAP now run (shap 0.51.0 installed afterwards).

## 5b. Deviations
- An earlier delivery wrongly stated that the DB has no harmonised DE/FR/ES fuel prices; corrected: A05.2 (main and 2026) and A06 (BEV features) were re-run with the Oil Bulletin series. A04.2 uses Italian MASE/MIMIT prices (demand is Italy only) and is unchanged.
- Figures regenerated at 250 dpi + SVG per the output contract.
- A06.2 lacks a 2026 extension; SHAP is done for the main period only.

## 6. Reproduction
Python venv `%LOCALAPPDATA%\WDS-phase3\venv` (3.11; `colleague-common/requirements-lock.txt`). Modelling reads Parquet only; extraction scripts need the read-only DB login (password in the Windows Credential Manager, never in the repo; env `WDS_SQL_SERVER`, `WDS_SQL_DATABASE`, `WDS_SQL_USER=wds_research_reader`).

    # extraction (once, DB needed): see colleague-common/README.md for the order
    python 04-fuel-demand/A04.1/scripts/run_a041.py ; python 04-fuel-demand/A04.2/scripts/run_a042.py
    python 05-ev-adoption/A05.1/scripts/run_a051.py ; ... A05.2/scripts/run_a052.py ; A05.3/scripts/run_a053.py ; A05.4/scripts/run_a054.py ; A05.5/scripts/run_a055.py
    python 06-machine-learning/colleague/A06.1/scripts/run_a061.py ; python 06-machine-learning/colleague/A06.2/scripts/run_a062.py
    # 2026 extensions: <task>/extensions/2026/scripts/run_*_2026.py

Reproducibility check: all P0 main scripts were re-run from the Parquet panels and the SHA-256 of every output file compared with the previous `run_manifest.json` (`colleague-common/outputs/reproducibility_check.json`).

## 7. Notes for the merge
`02.5-database-engineering/analytical/delivery.py` has an uncommitted local patch (`IMAGE_LOCAL`) and must not be staged. No file outside `03-statistical-ai-analysis/{colleague-common,04-fuel-demand,05-ev-adoption,06-machine-learning/colleague,COLLEAGUE_HANDOFF.md}` was changed. Large files: none above 50 MB (the biggest are small Parquet panels).
