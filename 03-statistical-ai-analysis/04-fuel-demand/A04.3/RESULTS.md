# A04.3 RESULTS - tax vs market (associative [A])

Status: RUN_PASS

## 1. Question
Is consumption more or less sensitive to the excise part of the price than to the market part?

## 2. Data and coverage
84 months per fuel, 2019-01..2025-12; differenced models use 81 (petrol/diesel). Excise changes in 6 months per fuel (`outputs/excise_change_months.csv`).

## 3. Results (`outputs/coefficients.csv`; cumulative lags 0-2, 95% CI with HAC(3))
| Fuel | Market (net price) | Excise | Market - excise | p (difference) |
|---|---|---|---|---|
| Petrol | +0.76 [-1.49, 3.00] | +1.15 [-0.99, 3.29] | -0.39 [-1.42, 0.64] | 0.46 |
| Diesel | +0.62 [-0.79, 2.03] | +1.10 [-1.04, 3.25] | -0.48 [-1.42, 0.46] | 0.32 |

Units: % change in consumption per 1% of the retail price coming from that component. Signs are positive (wrong for a demand curve) and intervals are wide: the data cannot separate the two components from zero or from each other. The excise-lead term (T2) is also indistinguishable from zero in both fuels.

## 4. Robustness
- Excluding Mar-Dec 2020 and the 2 following months (N=69): all estimates collapse towards zero with narrow intervals (petrol market -0.01 [-0.48, 0.46], excise -0.20 [-0.97, 0.57]; diesel -0.06 and -0.23). The positive point estimates above are driven by the COVID period.
- HAC(6) and a COVID dummy leave the picture unchanged.
- Excluding the energy-shock window 2022-02..2023-03 (N=67) leaves 2 excise-change months: the excise coefficient is not identified (petrol +35, CI [-3.9, 74.4]; diesel -18, CI [-41, 5]). Treat as non-informative.

## 5. Interpretation and limits
No evidence that consumers respond differently to taxes and to market prices; also no evidence of a response to either. This is consistent with A04.2 (elasticity not distinguishable from zero). Excise varies in six months per fuel (four in the 2022–2023 shock window and two in 2025), there are only 81 observations, and monthly national consumption is a coarse measure. Literature benchmarks (ST007 excise -0.83/-0.60, ST050 IV -0.31) use different data and identification and are not comparable point by point. 2026 extension: `extensions/2026/RESULTS.md`.
