# A05.4 RESULTS - charging infrastructure vs adoption ([D] / [A])

## 1. Question
Do public charging points and BEV adoption move together, and does quality (DC share) matter beyond quantity?

## 2. Data and coverage
EAFO quarterly 2020Q1-2025Q4: ITA/DEU/ESP 24 quarters, FRA 18 (from 2021Q2); N = 86 changes in the panel (92 minus first quarters and France's missing). 5 quarterly stock declines in the source (flagged).

## 3. Method
METHODOLOGY.md.

## 4. Results (`outputs/charging_country_comparison.csv`, `coefficients.csv`)
- [D] Italy: public points 7,702 (2020Q1) -> 70,039 (2025Q4), +809%; DC share 1.0% -> 20.8% (+19.8 pp); BEV share of quarterly registrations 1.5% -> 9.3%. Germany 33,394 -> 200,830 points (+501%), DC 8.0% -> 25.1%, BEV 3.7% -> 21.8%. Spain 2,345 -> 46,902 (+1,900%), DC 13.9% -> 25.5%, BEV 1.7% -> 10.1%. France 50,914 (2021Q2) -> 186,717 (+267%), DC 6.5% -> 21.4%, BEV 10.1% -> 24.3%.
- [D] Stock levels and BEV shares rose together in all four countries, but growth rankings differ (Spain largest relative growth of points, Italy and Spain similar BEV gap vs DEU/FRA).
- [A] Quarterly changes, panel with country FE: BEV share change per +10% growth of points = -0.17 pp (95% CI [-0.45, 0.10], cluster by quarter, N = 86; log-point coefficient -1.73 [-4.47, 1.01]); lag 1: +0.05 pp per +10% [-0.30, 0.40]. Country + quarter FE: -0.10 pp [-0.65, 0.46]; excluding anomaly quarters -0.21 pp [-0.57, 0.14]; adding the DC-share change: -0.29 pp [-0.60, 0.02] with DC-share coefficient -0.17 pp per pp [-0.37, 0.03]. Leave-one-country-out range -0.27 to +0.15 pp per +10% (ESP removal +0.15 with a very wide interval). PHEV: -0.15 pp [-0.53, 0.22]. Raw correlation of the two changes: 0.03.
- [A] Italy only (N = 23): +0.07 pp per +10% [-0.50, 0.63]; lag 1 +0.25 pp [-0.44, 0.95].
- No evidence that quarterly infrastructure growth predicts BEV share changes; all intervals include zero.

## 5. Economic meaning
Levels trend together (common growth, bidirectional causality), but quarter-to-quarter growth of public points does not explain quarter-to-quarter changes in BEV share. Registration timing (incentive windows, model launches) dominates short-run share changes. DC share is a technology proxy only.

## 6. Robustness and limits
Four countries; few quarters (23 for Italy); EAFO stock declines suggest revisions or definition changes between vintages, not physical removals; France starts later; no power (kW) and no fleet-size denominator; clustering is by quarter and approximate. Results are not causal.

## 7. Literature
ST048 (Germany, CS-ARDL on monthly registrations vs visibility/capacity/average kW per station: abundance matters, registrations adjust to infrastructure and not the reverse) uses kW, which we exclude, and a long-run design; our count-based quarterly changes are a short-run benchmark and detect nothing. ST030 (31 countries) also finds charging-point coefficients close to zero for BEVs, consistent with our null. ST026 finds the April 2026 BEV-share effect stronger above median charging density (different design).

## 8. Links
`outputs/`, `figures/A05.4_fig01..05`, `scripts/run_a054.py`, `outputs/run_manifest.json`.
