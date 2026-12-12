# A05.2 RESULTS - fuel prices vs BEV/PHEV share ([A])

## 1. Question
Is a rise in fuel prices associated with a higher BEV/PHEV share of new registrations, immediately or with a lag of up to 3 months, in Italy and in a comparative panel Italy/Germany/France/Spain?

## 2. Data and coverage
Ember shares (vintage 901e40e7) 2019-01..2025-12 for the four countries (336 country-months; Italy 84). Prices: EU Oil Bulletin weekly, with tax, EUR/l, 402 weeks from 2019-01-07 for IT/DE/FR/ES and both fuels, no missing values; monthly mean of weekly Mondays. Months with only 3 weeks (7 calendar months in the sample: weekly source gaps) are flagged `ob_flag_lt4_weeks`. Italy cross-check: Oil Bulletin vs MASE self-service monthly (with tax) differ by +0.0005 EUR/l on average (SD 0.008, range -0.018..+0.037); correlation of levels 0.999, of monthly changes 0.985 (the concepts differ, no equality forced). N = 80 in the joint-lag differenced models for Italy, 320 in the panel.

## 3. Method
METHODOLOGY.md.

## 4. Results (`outputs/coefficients.csv`, `lag_correlations.csv`, `robustness.csv`, `panel_identifying_variation.csv`)
Sum of lags 0-3, pp change in share per +0.10 EUR/l (95% CI).
- [A] Italy baseline (Oil Bulletin, with tax, HAC3, N = 80): BEV petrol +0.41 [-1.05, 1.87]; BEV diesel +0.14 [-1.17, 1.46]; PHEV petrol -0.20 [-0.61, 0.21]; PHEV diesel -0.05 [-0.39, 0.30]. All zero-compatible; the earlier MASE-price result is practically identical (BEV petrol +0.36, diesel +0.11).
- [A] Panel P1 (country FE + month-of-year, cluster by month, N = 320): BEV petrol +0.52 [-0.57, 1.60]; BEV diesel +0.11 [-0.92, 1.14]; PHEV petrol +0.02 [-0.67, 0.71]; PHEV diesel +0.05 [-0.52, 0.62]. Null.
- [A] Panel P2 (country FE + month-year FE, HC1, N = 320): BEV petrol +2.65 [-1.09, 6.38]; BEV diesel +1.15 [-2.72, 5.01]; PHEV petrol +1.67 [-1.07, 4.41]; PHEV diesel +1.52 [-1.37, 4.41]. Point estimates are positive but intervals are wide and include zero; P2 is identified only by differences in price changes between the four countries and is not stable (see LOO).
- [A] Leave-one-country-out: P1 BEV petrol stays +0.23..+0.78 (all CIs include 0); P2 BEV petrol ranges from -0.42 [-2.06, 1.22] (without Germany) to +5.13 [-0.29, 10.56] (without Spain): the positive P2 sign depends on the country set, not a robust finding. Excluding Mar-Dec 2020 changes nothing material (P1 BEV petrol +0.51 [-0.76, 1.78]).
- [A] Lag correlations (MoM changes, lag 0-3): Italy |r| <= 0.13 (all p > 0.23). In the pooled panel, month-demeaned across countries, |r| <= 0.20, with small positive correlations at lags 2-3 (e.g. petrol-BEV lag 3 r = 0.16, p = 0.005; petrol-PHEV lag 3 r = 0.19; 8 of 144 correlations have p < 0.05, two of them Germany lag 1 PHEV); countries are not independent and 144 correlations were examined, so these are indicative only.
- [A] Italy robustness (BEV, sum of lags 0-3): petrol: MASE +0.36 [-1.13, 1.86], MIMIT +0.45 [-1.03, 1.93], Oil Bulletin without tax +0.35 [-0.87, 1.58], excluding 2020 +0.27 [-0.58, 1.12], 2022 onward +0.82 [-0.25, 1.88] (N = 44), HAC12 [-0.44, 1.26]; diesel: +0.11 / +0.14 / +0.13 / +0.02 / +0.31 [-0.69, 1.30]. Always compatible with zero.
- [A] Levels regression (warning: spurious-prone) gives a negative contemporaneous association for Italy, BEV -0.31 pp per +0.10 EUR/l petrol [-0.66, 0.04], diesel -0.32 [-0.62, -0.03]: prices fell while shares rose in 2023-2025; read as trend, not as an effect.
- Petrol and diesel price changes are almost collinear in Italy (r = 0.91); the joint model cannot separate them.

## 5. Economic meaning
Monthly plug-in shares do not respond detectably to monthly fuel price changes in Italy, and the comparative panel adds no robust evidence of a positive association: the common-shock-robust P1 is centred near zero, the stricter P2 is positive but imprecise and unstable. Detectable effects would have to exceed about 1 pp per +0.10 EUR/l in Italy and about 1 pp (P1) in the panel. Trend, supply, vehicle prices and incentives are not measured in these models, so their role is not estimated.

## 6. Robustness and limits
Four countries only; no country-specific incentives or charging controls in the monthly panel; incentive and supply shocks are omitted common factors; countries have correlated prices; clustered inference with four units is unreliable (so HC1 and cluster-by-month are approximate); monthly shares are noisy (registration timing). Oil Bulletin is a weekly national average (gross) while MASE/MIMIT are national self-service/station data. No causal reading.

## 7. Literature
ST026 (EU-27, two-way FE around the March-April 2026 oil shock: petrol price +12.4%/+18.8%, BEV registrations +14.3%/+21.7% as log coefficients, BEV share +1.7 pp in April 2026, stronger where charging is denser/cheaper) uses a different design and shock window; our 2019-2025 panel on four countries with a two-way FE (P2) is an extension, not a replication. Our 2026 extension (`extensions/2026/`) covers Jan-Oct 2026.

## 8. Links
`outputs/`, `figures/A05.2_fig01..04`, `scripts/`, `outputs/run_manifest.json`; shared data/queries `../../colleague-common/queries/oil_bulletin_weekly.sql`, `../../colleague-common/scripts/{extract_oil_bulletin,build_oil_bulletin_panels}.py`, `qa_oil_bulletin.json`. 2026: `extensions/2026/RESULTS.md`.
